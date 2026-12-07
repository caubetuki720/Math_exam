from fastapi import APIRouter, Depends, HTTPException

from app.core.permissions import admin_required
from app.services.user_service import user_service
from app.schemas.user import UserUpdate


router = APIRouter(
    prefix="/users",
    tags=["Users"]
)


@router.get("/")
async def get_all_users(
    current_user: dict = Depends(admin_required)
):
    return {
        "message": "Lấy danh sách người dùng thành công!",
        "data": await user_service.get_all_users()
    }

@router.get("/{user_id}")
async def get_user_by_id(
    user_id: str,
    current_user: dict = Depends(admin_required)
):
    user = await user_service.get_user_by_id(user_id)

    if not user:
        from fastapi import HTTPException

        raise HTTPException(
            status_code=404,
            detail="Không tìm thấy người dùng!"
        )

    return {
        "message": "Lấy thông tin người dùng thành công!",
        "data": user
    }

@router.put("/{user_id}")
async def update_user(
    user_id: str,
    payload: UserUpdate,
    current_user: dict = Depends(admin_required)
):
    try:
        update_data = payload.model_dump(exclude_unset=True)

        if not update_data:
            raise HTTPException(
                status_code=400,
                detail="Không có dữ liệu cần cập nhật!"
            )

        user = await user_service.update_user(
            user_id,
            update_data
        )

        return {
            "message": "Cập nhật người dùng thành công!",
            "data": user
        }

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

@router.delete("/{user_id}")
async def delete_user(
    user_id: str,
    current_user: dict = Depends(admin_required)
):
    try:
        return await user_service.delete_user(user_id)

    except ValueError as e:
        if str(e) == "Không tìm thấy người dùng!":
            raise HTTPException(status_code=404, detail=str(e))

        raise HTTPException(status_code=400, detail=str(e))