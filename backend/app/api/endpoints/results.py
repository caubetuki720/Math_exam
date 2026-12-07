from fastapi import APIRouter, Depends, HTTPException

from app.core.permissions import get_current_user
from app.repositories.resource_repository import resource_repository
from app.services.exam_service import exam_service
from app.services.question_answer_key_service import question_answer_key_service
from app.services.cheating_event_service import cheating_event_service


router = APIRouter(prefix="/api/results", tags=["Results"])


def _records(result):
    if isinstance(result, list):
        return result
    if not isinstance(result, dict):
        return []
    data = result.get("data", result)
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ("data", "items", "results"):
            value = data.get(key)
            if isinstance(value, list):
                return value
        if data.get("_id") or data.get("id"):
            return [data]
    return []


def _id(item):
    return str(item.get("_id") or item.get("id") or "")


async def _all(resource):
    return _records(await resource_repository.get_all(resource))


def _user_label(user):
    return (
        user.get("full_name")
        or user.get("name")
        or user.get("username")
        or user.get("email")
        or _id(user)
    )


async def _authorize_assignment(assignment_id, user):
    assignment = next(
        (item for item in await _all("assignments")
         if _id(item) == str(assignment_id)),
        None
    )
    if not assignment:
        raise HTTPException(status_code=404, detail="Không tìm thấy bài tập!")
    if user["role"] != "admin" and str(assignment.get("assigned_by")) != str(user["id"]):
        raise HTTPException(status_code=403, detail="Bạn không có quyền xem kết quả bài tập này!")
    return assignment


@router.get("/")
async def list_results(
    assignment_id: str | None = None,
    current_user: dict = Depends(get_current_user)
):
    if current_user["role"] not in ("admin", "teacher", "student"):
        raise HTTPException(status_code=403, detail="Không có quyền truy cập!")

    assignments = await _all("assignments")
    if current_user["role"] == "admin":
        visible_assignments = assignments
    elif current_user["role"] == "teacher":
        visible_assignments = [
            item for item in assignments
            if str(item.get("assigned_by")) == str(current_user["id"])
        ]
    else:
        memberships = await _all("class_members")
        student_classes = {
            str(item.get("class_id")) for item in memberships
            if str(item.get("user_id")) == str(current_user["id"])
        }
        links = await _all("assignment_classes")
        visible_ids = {
            str(link.get("assignment_id")) for link in links
            if str(link.get("class_id")) in student_classes
        }
        visible_assignments = [
            item for item in assignments if _id(item) in visible_ids
        ]

    if assignment_id:
        visible_assignments = [
            item for item in visible_assignments
            if _id(item) == str(assignment_id)
        ]
        if not visible_assignments:
            raise HTTPException(status_code=403, detail="Bài tập không thuộc phạm vi xem kết quả!")

    assignment_map = {_id(item): item for item in visible_assignments}
    results = await _all("results")
    users = await _all("users")
    exams = await _all("exams")
    classes = await _all("classes")
    memberships = await _all("class_members")
    assignment_links = await _all("assignment_classes")
    attempts = await _all("attempts")

    user_map = {_id(item): item for item in users}
    exam_map = {_id(item): item for item in exams}
    class_map = {_id(item): item for item in classes}

    result_rows = []
    for result in results:
        aid = str(result.get("assignment_id"))
        if aid not in assignment_map:
            continue
        if current_user["role"] == "student" and str(result.get("student_id")) != str(current_user["id"]):
            continue

        student_id = str(result.get("student_id"))
        student = user_map.get(student_id, {})
        assignment = assignment_map[aid]
        exam = exam_map.get(str(result.get("exam_id")), {})
        class_ids = [
            str(link.get("class_id"))
            for link in assignment_links
            if str(link.get("assignment_id")) == aid
        ]
        student_class_ids = {
            str(member.get("class_id"))
            for member in memberships
            if str(member.get("user_id")) == student_id
        }
        matched_classes = [
            class_map[cid].get("name", cid)
            for cid in class_ids
            if cid in student_class_ids and cid in class_map
        ]

        result_rows.append({
            "id": _id(result),
            "attempt_id": result.get("attempt_id"),
            "assignment_id": aid,
            "assignment_title": assignment.get("title"),
            "exam_title": exam.get("title"),
            "student_id": student_id,
            "student_name": _user_label(student) if student else student_id,
            "class_names": matched_classes,
            "total_score": result.get("total_score"),
            "max_score": exam.get("total_score", 10),
            "status": result.get("status"),
            "submitted_at": result.get("submitted_at"),
        })

    # Bổ sung học sinh chưa nộp hoặc đang làm để giáo viên theo dõi tiến độ.
    submitted_pairs = {
        (str(item.get("assignment_id")), str(item.get("student_id")))
        for item in results
    }
    for assignment in visible_assignments:
        aid = _id(assignment)
        class_ids = [
            str(link.get("class_id"))
            for link in assignment_links
            if str(link.get("assignment_id")) == aid
        ]
        for member in memberships:
            sid = str(member.get("user_id"))
            cid = str(member.get("class_id"))
            if cid not in class_ids or (aid, sid) in submitted_pairs:
                continue
            if current_user["role"] == "student" and sid != str(current_user["id"]):
                continue
            student = user_map.get(sid, {})
            active_attempt = next(
                (
                    item for item in attempts
                    if str(item.get("assignment_id")) == aid
                    and str(item.get("student_id")) == sid
                ),
                None
            )
            exam = exam_map.get(str(assignment.get("exam_id")), {})
            matched_classes = [
                class_map[class_id].get("name", class_id)
                for class_id in class_ids
                if class_id == cid and class_id in class_map
            ]
            result_rows.append({
                "id": f"pending-{aid}-{sid}",
                "attempt_id": _id(active_attempt) if active_attempt else None,
                "assignment_id": aid,
                "assignment_title": assignment.get("title"),
                "exam_title": exam.get("title"),
                "student_id": sid,
                "student_name": _user_label(student) if student else sid,
                "class_names": matched_classes,
                "total_score": None,
                "max_score": exam.get("total_score", 10),
                "status": active_attempt.get("status") if active_attempt else "not_started",
                "submitted_at": None,
            })

    result_rows.sort(
        key=lambda item: item.get("submitted_at") or "",
        reverse=True
    )
    return {"message": "Lấy kết quả thành công!", "data": result_rows}


@router.get("/attempts/{attempt_id}")
async def get_attempt_review(
    attempt_id: str,
    current_user: dict = Depends(get_current_user)
):
    if current_user["role"] not in ("admin", "teacher"):
        raise HTTPException(status_code=403, detail="Chỉ giáo viên mới được xem bài đã nộp!")

    attempt = next(
        (item for item in await _all("attempts") if _id(item) == str(attempt_id)),
        None
    )
    if not attempt:
        raise HTTPException(status_code=404, detail="Không tìm thấy lượt làm bài!")
    if attempt.get("status") not in {"submitted", "expired"}:
        raise HTTPException(
            status_code=409,
            detail="Chỉ có thể xem chi tiết sau khi học sinh nộp bài hoặc hết giờ!"
        )

    assignment = await _authorize_assignment(
        attempt.get("assignment_id"),
        current_user
    )
    exam_rows = await exam_service.get_exam_question_rows(
        str(attempt.get("exam_id"))
    )
    questions = await _all("questions")
    question_map = {_id(item): item for item in questions}
    answers = [
        item for item in await _all("answers")
        if str(item.get("attempt_id")) == str(attempt_id)
    ]
    answer_map = {str(item.get("question_id")): item for item in answers}

    reviewed = []
    for exam_row in exam_rows:
        qid = str(exam_row.get("question_id"))
        question = question_map.get(qid)
        if not question:
            continue
        answer = answer_map.get(qid)
        key = await question_answer_key_service.get_key_by_question(qid)
        reviewed.append({
            "question_id": qid,
            "order_index": exam_row.get("order_index"),
            "score": exam_row.get("score"),
            "question": {
                k: v for k, v in question.items()
                if k not in {"_id", "id", "created_by"}
            },
            "student_answer": answer.get("student_answer") if answer else None,
            "earned_score": answer.get("score") if answer else 0,
            "is_correct": answer.get("is_correct") if answer else False,
            "answer_key": key or {},
        })

    student = next(
        (item for item in await _all("users")
         if _id(item) == str(attempt.get("student_id"))),
        {}
    )
    return {
        "message": "Lấy bài làm thành công!",
        "data": {
            "attempt": {
                "id": _id(attempt),
                "assignment_id": attempt.get("assignment_id"),
                "exam_id": attempt.get("exam_id"),
                "student_id": attempt.get("student_id"),
                "student_name": _user_label(student) if student else attempt.get("student_id"),
                "status": attempt.get("status"),
                "total_score": attempt.get("total_score"),
                "submitted_at": attempt.get("submitted_at"),
            },
            "assignment": {
                "id": _id(assignment),
                "title": assignment.get("title"),
            },
            "questions": reviewed,
            "monitoring": {
                "events": [
                    {
                        "id": _id(event),
                        "event_id": event.get("event_id"),
                        "event_type": event.get("event_type"),
                        "client_timestamp": event.get("client_timestamp"),
                        "occurred_at": event.get("occurred_at"),
                        "details": event.get("details") or {},
                        "reviewed": bool(event.get("reviewed")),
                        "reviewed_at": event.get("reviewed_at"),
                    }
                    for event in await cheating_event_service.get_for_attempt(attempt_id)
                ],
            },
        },
    }


@router.post("/attempts/{attempt_id}/monitoring/review")
async def mark_monitoring_report_reviewed(
    attempt_id: str,
    current_user: dict = Depends(get_current_user)
):
    if current_user["role"] not in ("admin", "teacher"):
        raise HTTPException(status_code=403, detail="Chỉ giáo viên mới được xác nhận báo cáo!")

    attempt = next(
        (item for item in await _all("attempts") if _id(item) == str(attempt_id)),
        None
    )
    if not attempt:
        raise HTTPException(status_code=404, detail="Không tìm thấy lượt làm bài!")

    await _authorize_assignment(attempt.get("assignment_id"), current_user)
    result = await cheating_event_service.mark_reviewed(attempt_id, current_user["id"])
    return {"message": "Đã đánh dấu báo cáo giám sát đã xem!", "data": result}
