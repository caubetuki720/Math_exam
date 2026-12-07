
from fastapi import APIRouter, Depends, HTTPException

from app.core.permissions import get_current_user
from app.schemas.exam import (
    ExamCreate,
    ExamUpdate,
    ExamQuestionAdd,
    ExamQuestionReorder
)
from app.services.exam_service import exam_service


router = APIRouter(
    prefix="/api/exams",
    tags=["Exams"]
)


def get_user_info(user):
    user_id = user.get("id") or user.get("_id")
    role = user.get("role")

    if not user_id or not role:
        raise HTTPException(
            status_code=401,
            detail="Thông tin tài khoản không hợp lệ!"
        )

    if role not in ("admin", "teacher", "student"):
        raise HTTPException(
            status_code=403,
            detail="Vai trò không được phép truy cập!"
        )

    return str(user_id), role


def check_management_permission(role):
    if role not in ("admin", "teacher"):
        raise HTTPException(
            status_code=403,
            detail="Chỉ Admin và Teacher được quản lý đề thi!"
        )


@router.post("/")
async def create_exam(
    payload: ExamCreate,
    current_user=Depends(get_current_user)
):
    user_id, role = get_user_info(current_user)
    check_management_permission(role)

    return await exam_service.create_exam(payload, user_id)


@router.get("/")
async def get_exams(
    current_user=Depends(get_current_user)
):
    user_id, role = get_user_info(current_user)

    exams = await exam_service.get_exams(user_id, role)

    return {
        "message": "Lấy danh sách đề thi thành công!",
        "data": exams
    }


@router.get("/{exam_id}")
async def get_exam_detail(
    exam_id: str,
    current_user=Depends(get_current_user)
):
    user_id, role = get_user_info(current_user)

    return await exam_service.get_exam_detail(
        exam_id,
        user_id,
        role=role,
        is_admin=(role == "admin")
    )


@router.put("/{exam_id}")
async def update_exam(
    exam_id: str,
    payload: ExamUpdate,
    current_user=Depends(get_current_user)
):
    user_id, role = get_user_info(current_user)
    check_management_permission(role)

    return await exam_service.update_exam(
        exam_id,
        payload,
        user_id,
        is_admin=(role == "admin")
    )


@router.post("/{exam_id}/questions")
async def add_question(
    exam_id: str,
    payload: ExamQuestionAdd,
    current_user=Depends(get_current_user)
):
    user_id, role = get_user_info(current_user)
    check_management_permission(role)

    return await exam_service.add_question(
        exam_id,
        payload.question_id,
        user_id,
        is_admin=(role == "admin")
    )


@router.delete("/{exam_id}/questions/{question_id}")
async def remove_question(
    exam_id: str,
    question_id: str,
    current_user=Depends(get_current_user)
):
    user_id, role = get_user_info(current_user)
    check_management_permission(role)

    return await exam_service.remove_question(
        exam_id,
        question_id,
        user_id,
        is_admin=(role == "admin")
    )


@router.put("/{exam_id}/questions/reorder")
async def reorder_questions(
    exam_id: str,
    payload: ExamQuestionReorder,
    current_user=Depends(get_current_user)
):
    user_id, role = get_user_info(current_user)
    check_management_permission(role)

    return await exam_service.reorder_questions(
        exam_id,
        payload.question_ids,
        user_id,
        is_admin=(role == "admin")
    )


@router.get("/{exam_id}/preview")
async def preview_exam(
    exam_id: str,
    current_user=Depends(get_current_user)
):
    user_id, role = get_user_info(current_user)
    check_management_permission(role)

    return await exam_service.get_exam_detail(
        exam_id,
        user_id,
        role=role,
        is_admin=(role == "admin")
    )


@router.post("/{exam_id}/publish")
async def publish_exam(
    exam_id: str,
    current_user=Depends(get_current_user)
):
    user_id, role = get_user_info(current_user)
    check_management_permission(role)

    return await exam_service.publish_exam(
        exam_id,
        user_id,
        is_admin=(role == "admin")
    )


@router.delete("/{exam_id}")
async def delete_exam(
    exam_id: str,
    current_user=Depends(get_current_user)
):
    user_id, role = get_user_info(current_user)
    check_management_permission(role)

    return await exam_service.delete_exam(
        exam_id,
        user_id,
        is_admin=(role == "admin")
    )
