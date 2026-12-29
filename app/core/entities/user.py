"""
Entity: BotUser

Đại diện cho người dùng Telegram đã tương tác với bot.
Lưu trữ thông tin cần thiết để phân quyền và cá nhân hóa.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class BotUser:
    """
    Domain entity đại diện cho một người dùng Telegram.

    Attributes:
        telegram_id: ID Telegram duy nhất của người dùng.
        username: Username Telegram (có thể None).
        full_name: Tên đầy đủ hiển thị trên Telegram.
        is_active: Trạng thái hoạt động của người dùng trong hệ thống.
        created_at: Thời điểm lần đầu sử dụng bot.
        last_active_at: Thời điểm tương tác gần nhất.
        id: Primary key trong database (None nếu chưa lưu).
    """

    telegram_id: int
    username: Optional[str]
    full_name: str
    is_active: bool = True
    created_at: datetime = field(default_factory=datetime.utcnow)
    last_active_at: datetime = field(default_factory=datetime.utcnow)
    id: Optional[int] = None

    def update_activity(self) -> None:
        """Ghi nhận thời điểm tương tác gần nhất."""
        self.last_active_at = datetime.utcnow()

    def deactivate(self) -> None:
        """Vô hiệu hóa người dùng (không xóa dữ liệu)."""
        self.is_active = False

    @property
    def display_name(self) -> str:
        """Tên hiển thị ưu tiên: username nếu có, ngược lại dùng full_name."""
        if self.username:
            return f"@{self.username}"
        return self.full_name

    def __repr__(self) -> str:
        return (
            f"BotUser(telegram_id={self.telegram_id}, "
            f"username={self.username!r}, active={self.is_active})"
        )
