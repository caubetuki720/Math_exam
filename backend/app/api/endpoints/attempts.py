
from fastapi import APIRouter, Depends, HTTPException

from app.core.permissions import get_current_user
from app.schemas.answer import AnswerCreate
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
