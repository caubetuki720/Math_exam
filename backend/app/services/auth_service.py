from app.repositories.resource_repository import resource_repository
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token
)


class AuthService:

    def __init__(self):
        self.repository = resource_repository

    async def get_users(self):
        result = await self.repository.get_all("users")

        return result.get("data", {}).get("data", [])

    async def register(self, user_data: dict):
        users = await self.get_users()

        email = user_data["email"].strip().lower()

        # Kiểm tra email đã tồn tại
        for user in users:
            if user.get("email", "").lower() == email:
                raise ValueError("Email đã được sử dụng!")

        # Tạo tài khoản mới
        new_user = {
            "name": user_data["name"],
            "email": email,
            "password_hash": hash_password(user_data["password"]),
            "role": "student"
        }

        result = await self.repository.create(
            "users",
            new_user
        )

        return result

    async def login(self, email: str, password: str):
        users = await self.get_users()

        email = email.strip().lower()

        for user in users:
            if user.get("email", "").lower() == email:

                if not verify_password(
                    password,
                    user.get("password_hash", "")
                ):
                    raise ValueError("Mật khẩu không chính xác!")

                token = create_access_token({
                    "sub": user["_id"],
                    "role": user.get("role", "student")
                })

                return {
                    "access_token": token,
                    "token_type": "bearer"
                }

        raise ValueError("Tài khoản không tồn tại!")


auth_service = AuthService()