"""
Database Model: Account

Chuyển đổi dữ liệu giữa database row (SQLite) và Core Domain Entity (FbAccount).
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, Optional
import aiosqlite

from app.core.entities.account import FbAccount, AccountStatus


class AccountModel:
    """
    Lớp định nghĩa cấu trúc lưu trữ và chuyển đổi thực thể FbAccount trong SQLite.
    """

    @staticmethod
    def to_entity(row: aiosqlite.Row) -> FbAccount:
        """
        Chuyển đổi từ một dòng SQLite (Row) sang Domain Entity (FbAccount).
        """
        last_checked = row["last_checked_at"]
        last_checked_dt = datetime.fromisoformat(last_checked) if last_checked else None

        died_at = row["died_at"] if "died_at" in row.keys() else None
        died_at_dt = datetime.fromisoformat(died_at) if died_at else None

        return FbAccount(
            id=row["id"],
            uid=row["uid"],
            display_name=row["display_name"],
            telegram_user_id=row["telegram_user_id"],
            note=row["note"],
            price=row["price"],
            status=AccountStatus(row["status"]),
            last_checked_at=last_checked_dt,
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"]),
            fb_name=row["fb_name"] if "fb_name" in row.keys() else None,
            avatar_url=row["avatar_url"] if "avatar_url" in row.keys() else None,
            died_at=died_at_dt,
        )

    @staticmethod
    def to_db_dict(account: FbAccount) -> Dict[str, Any]:
        """
        Chuyển đổi từ Domain Entity sang dạng dict để lưu/cập nhật vào SQLite.
        """
        return {
            "uid": account.uid,
            "display_name": account.display_name,
            "telegram_user_id": account.telegram_user_id,
            "note": account.note,
            "price": account.price,
            "status": account.status.value,
            "last_checked_at": account.last_checked_at.isoformat() if account.last_checked_at else None,
            "created_at": account.created_at.isoformat(),
            "updated_at": account.updated_at.isoformat(),
            "fb_name": account.fb_name,
            "avatar_url": account.avatar_url,
            "died_at": account.died_at.isoformat() if account.died_at else None,
        }
