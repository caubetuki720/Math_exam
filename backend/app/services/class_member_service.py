from datetime import datetime, timezone

from app.repositories.resource_repository import resource_repository


class ClassMemberService:

    def __init__(self):
        self.repository = resource_repository

    async def get_members(self):
        result = await self.repository.get_all("class_members")
        if isinstance(result, list):
            return result
        if not isinstance(result, dict):
            return []
        data = result.get("data", result)
        if isinstance(data, list):
            return data
        if isinstance(data, dict):
            for field in ("data", "items", "results"):
                records = data.get(field)
                if isinstance(records, list):
                    return records
        return []

    async def get_classes(self):
        result = await self.repository.get_all("classes")
        if isinstance(result, list):
            return result
        if not isinstance(result, dict):
            return []
        data = result.get("data", result)
        if isinstance(data, list):
            return data
        if isinstance(data, dict):
            for field in ("data", "items", "results"):
                records = data.get(field)
                if isinstance(records, list):
                    return records
        return []

    async def get_users(self):
        result = await self.repository.get_all("users")
        if isinstance(result, list):
            return result
        if not isinstance(result, dict):
            return []
        data = result.get("data", result)
        if isinstance(data, list):
            return data
        if isinstance(data, dict):
            for field in ("data", "items", "results"):
                records = data.get(field)
                if isinstance(records, list):
                    return records
        return []

    async def get_all_members(self, class_id=None):
        members = await self.get_members()

        if class_id:
            members = [
                item for item in members
                if item.get("class_id") == class_id
            ]

        return [
            {
                "id": item.get("_id"),
                "class_id": item.get("class_id"),
                "user_id": item.get("user_id"),
                "joined_at": item.get("joined_at")
            }
            for item in members
        ]

    async def get_member_by_id(self, member_id):
        members = await self.get_all_members()

        return next(
            (item for item in members if item["id"] == member_id),
            None
        )

    async def add_member(self, class_id, user_id):
        classes = await self.get_classes()
        users = await self.get_users()
        members = await self.get_members()

        target_class = next(
            (item for item in classes if item.get("_id") == class_id),
            None
        )

        if not target_class:
            raise ValueError("Không tìm thấy lớp học!")

        target_user = next(
            (item for item in users if item.get("_id") == user_id),
            None
        )

        if not target_user:
            raise ValueError("Không tìm thấy học sinh!")

        if target_user.get("role") != "student":
            raise ValueError("Chỉ được thêm tài khoản học sinh!")

        duplicated = any(
            item.get("class_id") == class_id
            and item.get("user_id") == user_id
            for item in members
        )

        if duplicated:
            raise ValueError("Học sinh đã có trong lớp!")

        new_member = {
            "class_id": class_id,
            "user_id": user_id,
            "joined_at": datetime.now(timezone.utc).isoformat()
        }

        result = await self.repository.create(
            "class_members",
            new_member
        )

        created = result.get("data", {})

        return {
            "id": created.get("_id"),
            **{
                key: value
                for key, value in created.items()
                if key != "_id"
            }
        }

    async def delete_member(self, member_id):
        member = await self.get_member_by_id(member_id)

        if not member:
            raise ValueError("Không tìm thấy thành viên lớp!")

        await self.repository.delete("class_members", member_id)

        return {
            "id": member_id,
            "message": "Xóa thành viên khỏi lớp thành công!"
        }


class_member_service = ClassMemberService()