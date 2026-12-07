
from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import OAuth2PasswordRequestForm

from app.schemas.auth import UserRegister, UserLogin
from app.services.auth_service import auth_service
from app.core.permissions import (
    get_current_user,
    admin_required,
    teacher_required,
    student_required
)

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


@router.post("/register")
async def register(payload: UserRegister):
    try:
        if len(payload.password.encode("utf-8")) > 72:
            raise HTTPException(
                status_code=400,
                detail="Mật khẩu không được vượt quá 72 bytes!"
            )

        if not payload.name.strip():
            raise HTTPException(
                status_code=400,
                detail="Họ tên không được để trống!"
            )

        if "@" not in payload.email:
            raise HTTPException(
                status_code=400,
                detail="Email không hợp lệ!"
            )

        result = await auth_service.register(
            payload.model_dump()
        )

        return {
            "message": "Đăng ký thành công!",
            "data": {
                "id": result["data"]["_id"],
                "name": result["data"]["name"],
                "email": result["data"]["email"],
                "role": result["data"]["role"]
            }
        }

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )


@router.post("/login")
async def login(
    form_data: OAuth2PasswordRequestForm = Depends()
):
    try:
        return await auth_service.login(
            form_data.username,
            form_data.password
        )

    except ValueError as e:
        raise HTTPException(
            status_code=401,
            detail=str(e)
        )
        
@router.get("/me")
async def get_me(
    current_user: dict = Depends(get_current_user)
):
    return {
        "message": "Xác thực thành công!",
        "user": current_user
    }

@router.get("/test-admin")
async def test_admin(
    user: dict = Depends(admin_required)
):
    return {
        "message": "Bạn có quyền Admin!",
        "user": user
    }


@router.get("/test-teacher")
async def test_teacher(
    user: dict = Depends(teacher_required)
):
    return {
        "message": "Bạn có quyền Teacher!",
        "user": user
    }


@router.get("/test-student")
async def test_student(
    user: dict = Depends(student_required)
):
    return {
        "message": "Bạn có quyền Student!",
        "user": user
    }