from app.repositories.resource_repository import resource_repository


class UserService:

    def __init__(self):
        self.repository = resource_repository

    async def get_all_users(self):
        result = await self.repository.get_all("users")
        users = result.get("data", {}).get("data", [])

        return [
            {
                "id": user.get("_id"),
                "name": user.get("name"),
                "email": user.get("email"),
                "role": user.get("role", "student")
            }
            for user in users
        ]

    async def get_user_by_id(self, user_id: str):
        users = await self.get_all_users()

        for user in users:
            if user["id"] == user_id:
                return user

        return None

    async def update_user(self, user_id: str, update_data: dict):
        result = await self.repository.get_all("users")
        users = result.get("data", {}).get("data", [])

        target_user = next(
            (user for user in users if user.get("_id") == user_id),
            None
        )

        if not target_user:
            raise ValueError("Không tìm thấy người dùng!")

        email = update_data.get("email")

        if email:
            email = email.strip().lower()

            for user in users:
                if (
                    user.get("_id") != user_id
                    and user.get("email", "").lower() == email
                ):
                    raise ValueError("Email đã được sử dụng!")

            update_data["email"] = email

        if "name" in update_data:
            name = update_data["name"].strip()

            if not name:
                raise ValueError("Họ tên không được để trống!")

            update_data["name"] = name

        updated_data = {
            key: value
            for key, value in target_user.items()
            if key != "_id"
        }

        updated_data.update(update_data)

        await self.repository.update(
            "users",
            user_id,
            updated_data
        )

        return {
            "id": user_id,
            "name": updated_data.get("name"),
            "email": updated_data.get("email"),
            "role": updated_data.get("role", "student")
        }

    async def delete_user(self, user_id: str):
        user = await self.get_user_by_id(user_id)

        if not user:
            raise ValueError("Không tìm thấy người dùng!")

        await self.repository.delete("users", user_id)

        return {
            "id": user_id,
            "message": "Xóa người dùng thành công!"
        }

user_service = UserService()