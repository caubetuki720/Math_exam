from fastapi import APIRouter, Depends, HTTPException

from app.core.permissions import teacher_required
from app.services.class_service import class_service
from app.schemas.class_schema import ClassCreate, ClassUpdate

router = APIRouter(prefix="/classes", tags=["Classes"])


@router.get("/")
async def get_all_classes(
    current_user: dict = Depends(teacher_required)
):
    return {
        "message": "Lấy danh sách lớp học thành công!",
        "data": await class_service.get_all_classes()
    }

@router.post("/")
async def create_class(
    payload: ClassCreate,
    current_user: dict = Depends(teacher_required)
):
    try:
        created_class = await class_service.create_class(
            payload.model_dump(exclude_unset=True)
        )

        return {
            "message": "Tạo lớp học thành công!",
            "data": created_class
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/{class_id}")
async def get_class_by_id(
    class_id: str,
    current_user: dict = Depends(teacher_required)
):
    class_data = await class_service.get_class_by_id(class_id)

    if not class_data:
        raise HTTPException(
            status_code=404,
            detail="Không tìm thấy lớp học!"
        )

    return {
        "message": "Lấy thông tin lớp học thành công!",
        "data": class_data
    }

@router.put("/{class_id}")
async def update_class(
    class_id: str,
    payload: ClassUpdate,
    current_user: dict = Depends(teacher_required)
):
    try:
        update_data = payload.model_dump(exclude_unset=True)

        if not update_data:
            raise HTTPException(
                status_code=400,
                detail="Không có dữ liệu cần cập nhật!"
            )

        updated_class = await class_service.update_class(
            class_id,
            update_data
        )

        return {
            "message": "Cập nhật lớp học thành công!",
            "data": updated_class
        }

    except ValueError as e:
        if str(e) == "Không tìm thấy lớp học!":
            raise HTTPException(status_code=404, detail=str(e))

        raise HTTPException(status_code=400, detail=str(e))

@router.delete("/{class_id}")
async def delete_class(
    class_id: str,
    current_user: dict = Depends(teacher_required)
):
    try:
        return await class_service.delete_class(class_id)

    except ValueError as e:
        if str(e) == "Không tìm thấy lớp học!":
            raise HTTPException(status_code=404, detail=str(e))

        raise HTTPException(status_code=400, detail=str(e))