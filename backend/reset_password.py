import asyncio
from getpass import getpass

import httpx

from app.core.config import settings
from app.core.security import hash_password, verify_password


DEFAULT_EMAIL = "teachertest@example.com"


def extract_users(response: dict) -> list:
    """MindX thường trả dữ liệu trong data.data."""
    return response.get("data", {}).get("data", [])


async def main():
    if not settings.MINDX_API_URL or not settings.MINDX_API_KEY:
        raise RuntimeError(
            "Thiếu MINDX_API_URL hoặc MINDX_API_KEY trong file backend/.env"
        )

    email = input(f"Email tài khoản cần đặt lại [{DEFAULT_EMAIL}]: ").strip()
    if not email:
        email = DEFAULT_EMAIL
    email = email.lower()

    # VS Code terminal có thể không hỗ trợ getpass; khi đó dùng input().
    try:
        new_password = input("Nhập mật khẩu mới: ")
        confirm_password = input("Nhập lại mật khẩu mới: ")
    except Exception:
        new_password = input("Nhập mật khẩu mới: ")
        confirm_password = input("Nhập lại mật khẩu mới: ")

    if len(new_password) < 8:
        raise ValueError("Mật khẩu nên có ít nhất 8 ký tự.")
    if len(new_password.encode("utf-8")) > 72:
        raise ValueError("Mật khẩu bcrypt không được vượt quá 72 byte.")
    if new_password != confirm_password:
        raise ValueError("Hai lần nhập mật khẩu không khớp.")

    base_url = settings.MINDX_API_URL.rstrip("/")
    params = {"apiKey": settings.MINDX_API_KEY}

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.get(
            f"{base_url}/api/resources/users",
            params=params,
        )
        response.raise_for_status()
        users = extract_users(response.json())

        target = next(
            (
                user for user in users
                if str(user.get("email", "")).strip().lower() == email
            ),
            None,
        )

        if not target:
            raise LookupError(f"Không tìm thấy tài khoản: {email}")

        user_id = target.get("_id")
        if not user_id:
            raise RuntimeError("Bản ghi người dùng không có _id.")

        # Giữ nguyên toàn bộ dữ liệu hiện có, chỉ thay password đã hash.
        updated_user = {
            key: value
            for key, value in target.items()
            if key != "_id"
        }
        updated_user["password_hash"] = hash_password(new_password)

        update_response = await client.put(
            f"{base_url}/api/resources/users/{user_id}",
            params=params,
            json=updated_user,
        )
        update_response.raise_for_status()

        # Đọc lại để xác minh hash mới được lưu và có thể xác thực.
        verify_response = await client.get(
            f"{base_url}/api/resources/users",
            params=params,
        )
        verify_response.raise_for_status()
        refreshed_users = extract_users(verify_response.json())
        refreshed = next(
            (
                user for user in refreshed_users
                if user.get("_id") == user_id
            ),
            None,
        )

        if not refreshed or not refreshed.get("password_hash"):
            raise RuntimeError(
                "Đã gửi cập nhật nhưng không đọc lại được trường password để xác minh."
            )

        if not verify_password(new_password, refreshed["password_hash"]):
            raise RuntimeError(
                "Không xác minh được mật khẩu sau cập nhật. "
                "Hãy kiểm tra quy tắc lưu dữ liệu của MindX trước khi thử đăng nhập."
            )

    print("\nĐặt lại mật khẩu thành công.")
    print(f"Email: {email}")
    print(f"User ID: {user_id}")
    print("Mật khẩu mới không được in ra màn hình.")


if __name__ == "__main__":
    asyncio.run(main())
