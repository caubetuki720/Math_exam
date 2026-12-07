import asyncio
from getpass import getpass

from app.repositories.resource_repository import resource_repository
from app.core.security import hash_password


async def create_admin():
    print("=== CREATE ADMIN ACCOUNT ===")

    name = input("Ho ten: ").strip()
    email = input("Email: ").strip().lower()
    password = input("Mat khau: ")
    confirm_password = input("Nhap lai mat khau: ")

    if not name or not email or "@" not in email:
        print("Ho ten hoac email khong hop le!")
        return

    if password != confirm_password:
        print("Mat khau khong trung khop!")
        return

    if len(password.encode("utf-8")) < 8:
        print("Mat khau phai co it nhat 8 bytes!")
        return

    if len(password.encode("utf-8")) > 72:
        print("Mat khau khong duoc vuot qua 72 bytes!")
        return

    result = await resource_repository.get_all("users")
    users = result.get("data", {}).get("data", [])

    if any(user.get("email", "").lower() == email for user in users):
        print("Email da ton tai!")
        return

    admin_data = {
        "name": name,
        "email": email,
        "password_hash": hash_password(password),
        "role": "admin"
    }

    result = await resource_repository.create("users", admin_data)

    if result.get("data", {}).get("_id"):
        print("Tao tai khoan Admin thanh cong!")
    else:
        print("Khong xac nhan duoc ket qua tao tai khoan!")


if __name__ == "__main__":
    asyncio.run(create_admin())