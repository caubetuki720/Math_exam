import httpx

from app.core.config import settings


class MindXClient:
    def __init__(self):
        self.base_url = settings.MINDX_API_URL
        self.api_key = settings.MINDX_API_KEY

        if not self.base_url:
            raise ValueError("MINDX_API_URL chưa được cấu hình!")

        if not self.api_key:
            raise ValueError("MINDX_API_KEY chưa được cấu hình!")

    async def request(self, method: str, endpoint: str, data=None):
        url = f"{self.base_url}/api/resources/{endpoint}"

        params = {
            "apiKey": self.api_key
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.request(
                method=method,
                url=url,
                params=params,
                json=data
            )

        response.raise_for_status()

        return response.json()

    async def get_all(self, resource: str):
        return await self.request("GET", resource)

    async def create(self, resource: str, data: dict):
        return await self.request("POST", resource, data)

    async def update(self, resource: str, data_id: str, data: dict):
        return await self.request(
            "PUT",
            f"{resource}/{data_id}",
            data
        )

    async def delete(self, resource: str, data_id: str):
        return await self.request(
            "DELETE",
            f"{resource}/{data_id}"
        )


mindx_client = MindXClient