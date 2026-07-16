"""Create an admin user (optional bootstrap)."""

import asyncio
import sys

from sqlalchemy import select

from app.core.security import UserRole, hash_password
from app.db.models.user import User
from app.db.session import AsyncSessionLocal


async def main() -> None:
    email = sys.argv[1] if len(sys.argv) > 1 else "admin@example.com"
    password = sys.argv[2] if len(sys.argv) > 2 else "Admin123!"
    full_name = sys.argv[3] if len(sys.argv) > 3 else "System Admin"

    async with AsyncSessionLocal() as session:
        existing = await session.execute(select(User).where(User.email == email.lower()))
        if existing.scalar_one_or_none():
            print(f"User {email} already exists")
            return
        user = User(
            email=email.lower(),
            hashed_password=hash_password(password),
            full_name=full_name,
            role=UserRole.ADMIN.value,
            is_active=True,
            is_verified=True,
        )
        session.add(user)
        await session.commit()
        print(f"Admin created: {email}")


if __name__ == "__main__":
    asyncio.run(main())
