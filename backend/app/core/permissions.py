
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError

from app.core.security import decode_access_token


oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/auth/login"
)


# Danh sách vai trò
ROLES = {
    "ADMIN": "admin",
    "TEACHER": "teacher",
    "STUDENT": "student"
}


# Lấy thông tin người dùng hiện tại
async def get_current_user(
    token: str = Depends(oauth2_scheme)
):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token không hợp lệ hoặc đã hết hạn!",
        headers={"WWW-Authenticate": "Bearer"}
    )

    try:
        payload = decode_access_token(token)

        user_id = payload.get("sub")
        role = payload.get("role")

        if not user_id or role not in ROLES.values():
            raise credentials_exception

        return {
            "id": user_id,
            "role": role
        }

    except JWTError:
        raise credentials_exception


# Kiểm tra quyền truy cập theo vai trò
def require_roles(*allowed_roles):

    async def role_checker(
        current_user: dict = Depends(get_current_user)
    ):
        if current_user["role"] not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Bạn không có quyền thực hiện thao tác này!"
            )

        return current_user

    return role_checker


# Các quyền truy cập thường dùng
admin_required = require_roles(ROLES["ADMIN"])

teacher_required = require_roles(
    ROLES["ADMIN"],
    ROLES["TEACHER"]
)

student_required = require_roles(
    ROLES["STUDENT"]
)
