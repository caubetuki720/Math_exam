from app.repositories.resource_repository import resource_repository


class QuestionAnswerKeyService:
    def __init__(self):
        self.repository = resource_repository

    async def get_all_keys(self):
        result = await self.repository.get_all("question_answer_keys")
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

    async def get_key_by_question(self, question_id: str):
        for item in await self.get_all_keys():
            if item.get("question_id") == question_id:
                return item
        return None

    async def create_key(self, data: dict):
        result = await self.repository.create("question_answer_keys", data)
        return result.get("data", {})

    async def update_key(self, key_id: str, data: dict):
        keys = await self.get_all_keys()
        old = next((x for x in keys if x.get("_id") == key_id), None)
        if not old:
            raise ValueError("Không tìm thấy đáp án!")
        merged = {k: v for k, v in old.items() if k != "_id"}
        merged.update(data)
        await self.repository.update("question_answer_keys", key_id, merged)
        return {"id": key_id, **merged}

    async def delete_key(self, key_id: str):
        await self.repository.delete("question_answer_keys", key_id)


question_answer_key_service = QuestionAnswerKeyService()
