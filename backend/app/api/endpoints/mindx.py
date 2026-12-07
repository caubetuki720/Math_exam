from fastapi import APIRouter, Depends, HTTPException

from app.core.permissions import admin_required
from app.mindx.client import MindXClient

router = APIRouter(
    prefix="/mindx",
    tags=["MindX"]
)


@router.get("/test")
async def test_mindx_connection(
    current_user: dict = Depends(admin_required)
):
    # Endpoint trả về dữ liệu users từ MindX nên chỉ admin được truy cập.
    try:
        client = MindXClient()
        result = await client.get_all("users")
        return {
            "status": "success",
            "message": "Connected to MindX Mockup Server!",
            "data": result
        }
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Không thể kết nối MindX Mockup Server!"
        )
