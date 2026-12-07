
from fastapi import APIRouter, Depends, HTTPException

from app.core.permissions import get_current_user
from app.schemas.answer import AnswerCreate
from app.schemas.cheating_event import CheatingEventBatch
from app.services.cheating_event_service import cheating_event_service
from app.services.attempt_service import attempt_service


router = APIRouter(
    prefix="/api/attempts",
    tags=["Attempts & Answers"]
)


def get_student_id(user):
    if user.get("role") != "student":
        raise HTTPException(
            status_code=403,
            detail="Chỉ học sinh mới được thực hiện thao tác này!"
        )

    student_id = user.get("id") or user.get("_id")

    if not student_id:
        raise HTTPException(
            status_code=401,
            detail="Thông tin tài khoản không hợp lệ!"
        )

    return str(student_id)


@router.post("/assignments/{assignment_id}/start")
async def start_attempt(
    assignment_id: str,
    current_user=Depends(get_current_user)
):
    student_id = get_student_id(current_user)

    data = await attempt_service.start_attempt(
        assignment_id,
        student_id
    )

    return {
        "message": "Bắt đầu làm bài thành công!",
        "data": data
    }


@router.get("/{attempt_id}")
async def get_attempt(
    attempt_id: str,
    current_user=Depends(get_current_user)
):
    student_id = get_student_id(current_user)

    data = await attempt_service.get_attempt(
        attempt_id,
        student_id
    )

    return {
        "message": "Lấy thông tin lượt làm bài thành công!",
        "data": data
    }


@router.put("/{attempt_id}/answers")
async def save_answer(
    attempt_id: str,
    payload: AnswerCreate,
    current_user=Depends(get_current_user)
):
    student_id = get_student_id(current_user)

    data = await attempt_service.save_answer(
        attempt_id,
        student_id,
        payload.question_id,
        payload.student_answer
    )

    return {
        "message": "Lưu câu trả lời thành công!",
        "data": data
    }


@router.post("/{attempt_id}/submit")
async def submit_attempt(
    attempt_id: str,
    current_user=Depends(get_current_user)
):
    student_id = get_student_id(current_user)

    return await attempt_service.submit_attempt(
        attempt_id,
        student_id
    )


@router.post("/{attempt_id}/events")
async def record_monitoring_events(
    attempt_id: str,
    payload: CheatingEventBatch,
    current_user=Depends(get_current_user)
):
    student_id = get_student_id(current_user)
    attempt = await attempt_service._get_attempt(attempt_id)
    await attempt_service._check_student(attempt, student_id)

    # Cho phép đồng bộ hàng đợi trong thời gian ngắn sau khi nộp/hết giờ.
    from datetime import datetime, timedelta, timezone
    submitted_at = attempt.get("submitted_at")
    if attempt.get("status") != "in_progress" and submitted_at:
        try:
            submitted = datetime.fromisoformat(str(submitted_at).replace("Z", "+00:00"))
            if submitted.tzinfo is None:
                submitted = submitted.replace(tzinfo=timezone.utc)
            if datetime.now(timezone.utc) - submitted > timedelta(minutes=10):
                raise HTTPException(status_code=409, detail="Thời gian đồng bộ báo cáo đã kết thúc!")
        except ValueError:
            raise HTTPException(status_code=409, detail="Không xác định được thời điểm nộp bài!")
    elif attempt.get("status") != "in_progress":
        raise HTTPException(status_code=409, detail="Lượt làm bài đã kết thúc!")

    result = await cheating_event_service.record_batch(attempt, payload.events)
    return {"message": "Đã tiếp nhận báo cáo giám sát!", "data": result}
