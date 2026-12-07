from datetime import datetime, timezone
from fastapi import HTTPException

from app.repositories.resource_repository import resource_repository


class CheatingEventService:
    ALLOWED_TYPES = {
        "tab_hidden", "window_blur", "fullscreen_exit",
        "marker_missing", "copy_attempt",
    }

    def __init__(self):
        self.repository = resource_repository

    def _records(self, result):
        if isinstance(result, list):
            return result
        if not isinstance(result, dict):
            return []
        data = result.get("data", result)
        if isinstance(data, list):
            return data
        if isinstance(data, dict):
            nested = data.get("data", data.get("items"))
            if isinstance(nested, list):
                return nested
            if isinstance(nested, dict):
                return [nested]
        return []

    def _record(self, result):
        if not isinstance(result, dict):
            return None
        data = result.get("data", result)
        if isinstance(data, dict):
            nested = data.get("data", data)
            return nested if isinstance(nested, dict) else None
        return None

    def _id(self, item):
        return str(item.get("_id") or item.get("id") or "")

    async def _all(self):
        return self._records(await self.repository.get_all("cheating_events"))

    async def record_batch(self, attempt, events):
        attempt_id = self._id(attempt)
        existing = await self._all()
        attempt_events = [
            item for item in existing
            if str(item.get("attempt_id")) == attempt_id
        ]
        existing_ids = {str(item.get("event_id")) for item in attempt_events}
        created = 0
        duplicates = 0
        now = datetime.now(timezone.utc).isoformat()

        for event in events:
            event_id = str(event.event_id)
            if event_id in existing_ids:
                duplicates += 1
                continue
            if event.event_type not in self.ALLOWED_TYPES:
                raise HTTPException(status_code=422, detail="Loại sự kiện không hợp lệ!")

            details = event.details if isinstance(event.details, dict) else {}
            # Chỉ nhận metadata ngắn, không nhận nội dung câu trả lời hay dữ liệu cá nhân.
            safe_details = {}
            for key in ("marker", "source", "device_type"):
                value = details.get(key)
                if isinstance(value, (str, int, float, bool)):
                    safe_details[key] = str(value)[:80]

            payload = {
                "event_id": event_id,
                "attempt_id": attempt_id,
                "assignment_id": str(attempt.get("assignment_id")),
                "exam_id": str(attempt.get("exam_id")),
                "student_id": str(attempt.get("student_id")),
                "event_type": event.event_type,
                "client_timestamp": event.client_timestamp,
                "occurred_at": now,
                "details": safe_details,
                "reviewed": False,
                "reviewed_at": None,
                "reviewed_by": None,
            }
            result = await self.repository.create("cheating_events", payload)
            record = self._record(result)
            if not record or not self._id(record):
                raise HTTPException(status_code=500, detail="Không thể lưu báo cáo giám sát!")
            existing_ids.add(event_id)
            created += 1

        return {"created": created, "duplicates": duplicates}

    async def get_for_attempt(self, attempt_id):
        events = [
            item for item in await self._all()
            if str(item.get("attempt_id")) == str(attempt_id)
        ]
        events.sort(key=lambda item: str(item.get("occurred_at") or ""))
        return events

    async def mark_reviewed(self, attempt_id, reviewer_id):
        events = await self.get_for_attempt(attempt_id)
        now = datetime.now(timezone.utc).isoformat()
        updated = 0
        for event in events:
            if event.get("reviewed"):
                continue
            event_id = self._id(event)
            if not event_id:
                continue
            await self.repository.update("cheating_events", event_id, {
                **{k: v for k, v in event.items() if k not in {"_id", "id"}},
                "reviewed": True,
                "reviewed_at": now,
                "reviewed_by": str(reviewer_id),
            })
            updated += 1
        return {"reviewed": updated, "reviewed_at": now}


cheating_event_service = CheatingEventService()
