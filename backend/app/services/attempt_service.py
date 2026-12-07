
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException

from app.repositories.resource_repository import resource_repository
from app.services.assignment_service import assignment_service
from app.services.answer_service import answer_service
from app.services.exam_service import exam_service


class AttemptService:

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

            if isinstance(nested, dict):
                return nested

        return None

    def _id(self, item):
        return str(item.get("_id") or item.get("id") or "")

    async def _all(self, resource):
        result = await self.repository.get_all(resource)
        return self._records(result)

    async def _create(self, resource, data):
        result = await self.repository.create(resource, data)
        record = self._record(result)

        if record and self._id(record):
            return record

        raise HTTPException(
            status_code=500,
            detail="Không thể tạo dữ liệu!"
        )

    async def _update(self, resource, record_id, data):
        return await self.repository.update(
            resource,
            record_id,
            data
        )

    def _datetime(self, value):
        if isinstance(value, datetime):
            result = value
        else:
            result = datetime.fromisoformat(
                str(value).replace("Z", "+00:00")
            )

        if result.tzinfo is None:
            result = result.replace(tzinfo=timezone.utc)

        return result

    def _now(self):
        return datetime.now(timezone.utc)

    def _deadline(self, attempt):
        return self._datetime(attempt["expires_at"])

    async def _get_attempt(self, attempt_id):
        attempts = await self._all("attempts")

        attempt = next(
            (
                item for item in attempts
                if self._id(item) == str(attempt_id)
            ),
            None
        )

        if not attempt:
            raise HTTPException(
                status_code=404,
                detail="Không tìm thấy lượt làm bài!"
            )

        return attempt

    async def _check_student(self, attempt, student_id):
        if str(attempt.get("student_id")) != str(student_id):
            raise HTTPException(
                status_code=403,
                detail="Bạn không có quyền truy cập lượt làm bài này!"
            )

    async def _save_result(self, attempt, score, status, submitted_at):
        """
        Lưu kết quả theo attempt_id.
        Nếu đã có kết quả thì cập nhật, không tạo bản ghi thứ hai.
        """
        attempt_id = self._id(attempt)

        result_data = {
            "attempt_id": attempt_id,
            "assignment_id": str(attempt.get("assignment_id")),
            "exam_id": str(attempt.get("exam_id")),
            "student_id": str(attempt.get("student_id")),
            "total_score": float(score),
            "submitted_at": submitted_at,
            "status": status,
        }

        results = await self._all("results")

        existing = next(
            (
                item for item in results
                if str(item.get("attempt_id")) == attempt_id
            ),
            None
        )

        if existing:
            result_id = self._id(existing)
            if not result_id:
                raise HTTPException(
                    status_code=500,
                    detail="Bản ghi kết quả hiện có không có ID hợp lệ!"
                )

            await self._update("results", result_id, result_data)
            return {"id": result_id, **result_data}

        created = await self._create("results", result_data)
        return {"id": self._id(created), **result_data}

    async def _finish_attempt(self, attempt, expired=False):
        if attempt.get("status") != "in_progress":
            return attempt

        score = await answer_service.grade_attempt(attempt)

        now = self._now().isoformat()

        status = "expired" if expired else "submitted"

        # Lưu kết quả trước để có thể thử lại an toàn nếu cập nhật attempt lỗi.
        await self._save_result(
            attempt=attempt,
            score=score,
            status=status,
            submitted_at=now
        )

        await self._update(
            "attempts",
            self._id(attempt),
            {
                "status": status,
                "submitted_at": now,
                "total_score": score
            }
        )

        attempt.update({
            "status": status,
            "submitted_at": now,
            "total_score": score
        })

        return attempt

    async def _check_expiration(self, attempt):
        if attempt.get("status") != "in_progress":
            return attempt

        if self._now() >= self._deadline(attempt):
            return await self._finish_attempt(
                attempt,
                expired=True
            )

        return attempt

    async def start_attempt(self, assignment_id, student_id):
        assignment = await assignment_service._find(
            "assignments",
            assignment_id
        )

        if not assignment:
            raise HTTPException(
                status_code=404,
                detail="Không tìm thấy bài tập!"
            )

        await assignment_service._check_student_access(
            assignment_id,
            student_id
        )

        status = assignment_service._get_status(assignment)

        if status != "active":
            raise HTTPException(
                status_code=400,
                detail="Bài tập hiện không trong thời gian làm bài!"
            )

        exam = await assignment_service._get_exam(
            assignment.get("exam_id")
        )

        existing_attempts = await self._all("attempts")

        existing = next(
            (
                item for item in existing_attempts
                if str(item.get("assignment_id")) == str(assignment_id)
                and str(item.get("student_id")) == str(student_id)
            ),
            None
        )

        if existing:
            if existing.get("status") == "in_progress":
                return await self.get_attempt(
                    self._id(existing),
                    student_id
                )
            raise HTTPException(
                status_code=400,
                detail="Bạn đã hoàn thành lượt làm bài duy nhất của bài tập này!"
            )

        started_at = self._now()

        exam_duration = int(exam.get("duration", 0))

        if exam_duration <= 0:
            raise HTTPException(
                status_code=400,
                detail="Thời lượng đề thi không hợp lệ!"
            )

        duration_deadline = started_at + timedelta(
            minutes=exam_duration
        )

        assignment_deadline = self._datetime(
            assignment.get("due_at")
        )

        expires_at = min(
            duration_deadline,
            assignment_deadline
        )

        exam_questions = await exam_service.get_exam_question_rows(
            self._id(exam)
        )

        if not exam_questions:
            raise HTTPException(
                status_code=400,
                detail="Đề thi chưa có câu hỏi!"
            )

        attempt = await self._create(
            "attempts",
            {
                "assignment_id": str(assignment_id),
                "exam_id": self._id(exam),
                "student_id": str(student_id),
                "started_at": started_at.isoformat(),
                "expires_at": expires_at.isoformat(),
                "submitted_at": None,
                "status": "in_progress",
                "total_score": None
            }
        )

        return await self.get_attempt(
            self._id(attempt),
            student_id
        )

    async def get_attempt(self, attempt_id, student_id):
        attempt = await self._get_attempt(attempt_id)

        await self._check_student(
            attempt,
            student_id
        )

        attempt = await self._check_expiration(attempt)

        exam_questions = await exam_service.get_exam_question_rows(
            str(attempt.get("exam_id"))
        )

        questions = await self._all("questions")

        question_map = {
            self._id(item): item
            for item in questions
        }

        saved_answers = [
            item for item in await self._all("answers")
            if str(item.get("attempt_id")) == str(attempt_id)
        ]

        answer_map = {
            str(item.get("question_id")): item
            for item in saved_answers
        }

        result_questions = []

        for item in exam_questions:
            question_id = str(item.get("question_id"))
            question = question_map.get(question_id)

            if not question:
                continue

            public_question = {
                key: value
                for key, value in question.items()
                if key not in {
                    "_id",
                    "id",
                    "created_by",
                    "correct_answer",
                    "accepted_answers",
                    "answer",
                    "answer_a",
                    "answer_b",
                    "answer_c",
                    "answer_d",
                    "explanation"
                }
            }

            saved = answer_map.get(question_id)

            result_questions.append({
                "question_id": question_id,
                "order_index": item.get("order_index"),
                "score": item.get("score"),
                "question": public_question,
                "student_answer": (
                    saved.get("student_answer")
                    if saved else None
                )
            })

        return {
            "attempt": {
                "id": self._id(attempt),
                **{
                    key: value
                    for key, value in attempt.items()
                    if key not in {"_id", "id"}
                },
            },
            "questions": result_questions
        }

    async def save_answer(
        self,
        attempt_id,
        student_id,
        question_id,
        student_answer
    ):
        attempt = await self._get_attempt(attempt_id)

        await self._check_student(
            attempt,
            student_id
        )

        attempt = await self._check_expiration(attempt)

        if attempt.get("status") != "in_progress":
            raise HTTPException(
                status_code=400,
                detail="Đã hết thời gian hoặc lượt làm bài đã kết thúc!"
            )

        return await answer_service.save_answer(
            attempt_id,
            question_id,
            student_answer
        )

    async def submit_attempt(self, attempt_id, student_id):
        attempt = await self._get_attempt(attempt_id)

        await self._check_student(
            attempt,
            student_id
        )

        attempt = await self._check_expiration(attempt)

        if attempt.get("status") != "in_progress":
            return {
                "message": "Lượt làm bài đã được kết thúc!",
                "attempt": attempt
            }

        attempt = await self._finish_attempt(
            attempt,
            expired=False
        )

        return {
            "message": "Nộp bài thành công!",
            "attempt": attempt
        }


attempt_service = AttemptService()
