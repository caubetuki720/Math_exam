from app.repositories.resource_repository import resource_repository


class ClassService:

    def __init__(self):
        self.repository = resource_repository

    async def get_all_classes(self):
        result = await self.repository.get_all("classes")
        classes = result.get("data", {}).get("data", [])

        return [
            {
                "id": item.get("_id"),
                **{
                    key: value
                    for key, value in item.items()
                    if key != "_id"
                }
            }
            for item in classes
        ]

    async def create_class(self, class_data: dict):
        name = class_data.get("name", "").strip()

        if not name:
            raise ValueError("Tên lớp học không được để trống!")

        class_data["name"] = name

        result = await self.repository.create(
            "classes",
            class_data
        )

        created_class = result.get("data", {})

        return {
            "id": created_class.get("_id"),
            **{
                key: value
                for key, value in created_class.items()
                if key != "_id"
            }
        }

    async def get_class_by_id(self, class_id: str):
        classes = await self.get_all_classes()

        for item in classes:
            if item["id"] == class_id:
                return item

        return None

    async def update_class(self, class_id: str, update_data: dict):
        class_item = await self.get_class_by_id(class_id)

        if not class_item:
            raise ValueError("Không tìm thấy lớp học!")

        if "name" in update_data:
            name = update_data["name"].strip()

            if not name:
                raise ValueError("Tên lớp học không được để trống!")

            update_data["name"] = name

        updated_data = {
            key: value
            for key, value in class_item.items()
            if key != "id"
        }

        updated_data.update(update_data)

        await self.repository.update(
            "classes",
            class_id,
            updated_data
        )

        return {
            "id": class_id,
            **updated_data
        }

    async def delete_class(self, class_id: str):
        class_item = await self.get_class_by_id(class_id)

        if not class_item:
            raise ValueError("Không tìm thấy lớp học!")

        await self.repository.delete("classes", class_id)

        return {
            "id": class_id,
            "message": "Xóa lớp học thành công!"
        }


class_service = ClassService()