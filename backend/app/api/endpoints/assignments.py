from fastapi import APIRouter, Depends, HTTPException

from app.core.permissions import get_current_user
from app.schemas.assignment import (
    AssignmentCreate,
    AssignmentUpdate
)
from app.services.assignment_service import assignment_service


router = APIRouter(
    prefix="/api/assignments",
    tags=["Assignments"]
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
            detail="Chỉ Admin và Teacher được quản lý bài tập!"
        )


# -------------------------
# Create assignment
# -------------------------

@router.post("/")
async def create_assignment(
    payload: AssignmentCreate,
    current_user=Depends(get_current_user)
):
    user_id, role = get_user_info(current_user)
    check_management_permission(role)

    data = await assignment_service.create_assignment(
        payload,
        user_id,
        role=role
    )

    return {
        "message": "Tạo bài tập thành công!",
        "data": data
    }


# -------------------------
# List assignments
# -------------------------

@router.get("/")
async def get_assignments(
    current_user=Depends(get_current_user)
):
    user_id, role = get_user_info(current_user)

    data = await assignment_service.get_assignments(
        user_id,
        role
    )

    return {
        "message": "Lấy danh sách bài tập thành công!",
        "data": data
    }


# -------------------------
# Assignment detail
# -------------------------

@router.get("/{assignment_id}")
async def get_assignment_detail(
    assignment_id: str,
    current_user=Depends(get_current_user)
):
    user_id, role = get_user_info(current_user)

    data = await assignment_service.get_assignment_detail(
        assignment_id,
        user_id,
        role
    )

    return {
        "message": "Lấy chi tiết bài tập thành công!",
        "data": data
    }


# -------------------------
# Update assignment
# -------------------------

@router.put("/{assignment_id}")
async def update_assignment(
    assignment_id: str,
    payload: AssignmentUpdate,
    current_user=Depends(get_current_user)
):
    user_id, role = get_user_info(current_user)
    check_management_permission(role)

    data = await assignment_service.update_assignment(
        assignment_id,
        payload,
        user_id,
        role
    )

    return {
        "message": "Cập nhật bài tập thành công!",
        "data": data
    }


# -------------------------
# Delete assignment
# -------------------------

@router.delete("/{assignment_id}")
async def delete_assignment(
    assignment_id: str,
    current_user=Depends(get_current_user)
):
    user_id, role = get_user_info(current_user)
    check_management_permission(role)

    return await assignment_service.delete_assignment(
        assignment_id,
        user_id,
        role
    )


# -------------------------
# Get assignment classes
# -------------------------

@router.get("/{assignment_id}/classes")
async def get_assignment_classes(
    assignment_id: str,
    current_user=Depends(get_current_user)
):
    user_id, role = get_user_info(current_user)
    check_management_permission(role)

    data = await assignment_service.get_assignment_classes(
        assignment_id,
        user_id,
        role
    )

    return {
        "message": "Lấy danh sách lớp được giao thành công!",
        "data": data
    }