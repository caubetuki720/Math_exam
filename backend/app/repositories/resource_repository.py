
from app.mindx.client import MindXClient
from app.mindx.resource_config import RESOURCES


class ResourceRepository:

    def __init__(self):
        self.client = MindXClient()

    def validate_resource(self, resource: str):
        if resource not in RESOURCES:
            raise ValueError(
                f"Resource '{resource}' không tồn tại!"
            )

        return RESOURCES[resource]

    async def get_all(self, resource: str):
        resource = self.validate_resource(resource)
        return await self.client.get_all(resource)

    async def create(self, resource: str, data: dict):
        resource = self.validate_resource(resource)
        return await self.client.create(resource, data)

    async def update(
        self,
        resource: str,
        data_id: str,
        data: dict
    ):
        resource = self.validate_resource(resource)

        return await self.client.update(
            resource,
            data_id,
            data
        )

    async def delete(self, resource: str, data_id: str):
        resource = self.validate_resource(resource)

        return await self.client.delete(
            resource,
            data_id
        )


resource_repository = ResourceRepository()
