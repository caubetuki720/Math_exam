from fastapi import APIRouter, Depends, HTTPException

from app.core.permissions import admin_required
from app.repositories.resource_repository import resource_repository
from app.schemas.resource import ResourceCreate, ResourceUpdate

router = APIRouter(
    prefix="/resources",
    tags=["Resources"]
)


# Đây là API CRUD tổng quát, có thể truy cập mọi resource của hệ thống.
# Chỉ admin được sử dụng; teacher/student phải đi qua API chuyên biệt.
@router.get("/{resource}")
async def get_resources(
    resource: str,
    current_user: dict = Depends(admin_required)
):
    try:
        return await resource_repository.get_all(resource)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception:
        raise HTTPException(status_code=500, detail="Không thể lấy dữ liệu resource!")


@router.post("/{resource}")
async def create_resource(
    resource: str,
    payload: ResourceCreate,
    current_user: dict = Depends(admin_required)
):
    try:
        return await resource_repository.create(resource, payload.data)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception:
        raise HTTPException(status_code=500, detail="Không thể tạo dữ liệu resource!")


@router.put("/{resource}/{data_id}")
async def update_resource(
    resource: str,
    data_id: str,
    payload: ResourceUpdate,
    current_user: dict = Depends(admin_required)
):
    try:
        return await resource_repository.update(resource, data_id, payload.data)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception:
        raise HTTPException(status_code=500, detail="Không thể cập nhật dữ liệu resource!")


@router.delete("/{resource}/{data_id}")
async def delete_resource(
    resource: str,
    data_id: str,
    current_user: dict = Depends(admin_required)
):
    try:
        return await resource_repository.delete(resource, data_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception:
        raise HTTPException(status_code=500, detail="Không thể xóa dữ liệu resource!")
