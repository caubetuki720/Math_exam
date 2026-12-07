from fastapi import APIRouter, Depends, HTTPException

from app.core.permissions import (
    admin_required,
    teacher_required,
    get_current_user
)

from app.schemas.class_member import ClassMemberCreate
from app.services.class_member_service import class_member_service


router = APIRouter(
    prefix="/class-members",
    tags=["Class Members"]
)


@router.get("/")
async def get_all_members(
    class_id: str = None,
    current_user: dict = Depends(get_current_user)
):
    members = await class_member_service.get_all_members(class_id)
    users = await class_member_service.get_users()

    if current_user["role"] == "student":
        my_classes = {
            item["class_id"]
            for item in members
            if item["user_id"] == current_user["id"]
        }

        members = [
            item for item in members
            if item["class_id"] in my_classes
        ]

        if class_id and class_id not in my_classes:
            raise HTTPException(
                status_code=403,
                detail="Bạn không thuộc lớp học này!"
            )

    user_map = {
        str(item.get("_id") or item.get("id")): item
        for item in users
    }
    enriched_members = []
    for member in members:
        user = user_map.get(str(member["user_id"]), {})
        enriched_members.append({
            **member,
            "student_name": (
                user.get("full_name")
                or user.get("name")
                or user.get("username")
                or member["user_id"]
            ),
            "email": (
                user.get("email")
                if current_user["role"] != "student"
                else None
            ),
        })

    return {
        "message": "Lấy danh sách thành viên thành công!",
        "data": enriched_members
    }


@router.get("/{member_id}")
async def get_member_by_id(
    member_id: str,
    current_user: dict = Depends(get_current_user)
):
    member = await class_member_service.get_member_by_id(member_id)

    if not member:
        raise HTTPException(
            status_code=404,
            detail="Không tìm thấy thành viên lớp!"
        )

    if (
        current_user["role"] == "student"
        and member["user_id"] != current_user["id"]
    ):
        raise HTTPException(
            status_code=403,
            detail="Bạn không có quyền xem thông tin này!"
        )

    return {
        "message": "Lấy thông tin thành viên thành công!",
        "data": member
    }


@router.post("/")
async def add_member(
    payload: ClassMemberCreate,
    current_user: dict = Depends(teacher_required)
):
    try:
        result = await class_member_service.add_member(
            payload.class_id,
            payload.user_id
        )

        return {
            "message": "Thêm học sinh vào lớp thành công!",
            "data": result
        }

    except ValueError as e:
        message = str(e)

        if message in [
            "Không tìm thấy lớp học!",
            "Không tìm thấy học sinh!"
        ]:
            raise HTTPException(status_code=404, detail=message)

        raise HTTPException(status_code=400, detail=message)


@router.delete("/{member_id}")
async def delete_member(
    member_id: str,
    current_user: dict = Depends(teacher_required)
):
    try:
        return await class_member_service.delete_member(member_id)

    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))