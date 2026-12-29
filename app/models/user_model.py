"""
Database Model: User

Chuyển đổi dữ liệu giữa database row (SQLite) và Core Domain Entity (BotUser).
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, Optional
import aiosqlite

from app.core.entities.user import BotUser


class UserModel:
    """
    Lớp định nghĩa cấu trúc lưu trữ và chuyển đổi thực thể User trong SQLite.
    """

    @staticmethod
    def to_entity(row: aiosqlite.Row) -> BotUser:
        """
        Chuyển đổi từ một dòng kết quả SQLite (Row) sang Domain Entity (BotUser).
        """
        return BotUser(
            id=row["id"],
            telegram_id=row["telegram_id"],
            username=row["username"],
            full_name=row["full_name"],
            is_active=bool(row["is_active"]),
            created_at=datetime.fromisoformat(row["created_at"]),
            last_active_at=datetime.fromisoformat(row["last_active_at"]),
        )

    @staticmethod
    def to_db_dict(user: BotUser) -> Dict[str, Any]:
        """
        Chuyển đổi từ Domain Entity sang dạng dict để chèn/cập nhật vào SQLite.
        """
        return {
            "telegram_id": user.telegram_id,
            "username": user.username,
            "full_name": user.full_name,
            "is_active": 1 if user.is_active else 0,
            "created_at": user.created_at.isoformat(),
            "last_active_at": user.last_active_at.isoformat(),
        }
