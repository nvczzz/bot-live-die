"""
Entity: FbAccount

Đây là pure domain object — không phụ thuộc vào database hay framework nào.
Đại diện cho một tài khoản Facebook mà người dùng muốn theo dõi.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class AccountStatus(str, Enum):
    """Trạng thái của tài khoản Facebook."""

    ACTIVE = "active"          # Tài khoản đang hoạt động bình thường
    DISABLED = "disabled"      # Tài khoản bị vô hiệu hóa
    CHECKPOINT = "checkpoint"  # Tài khoản đang bị checkpoint
    UNKNOWN = "unknown"        # Chưa kiểm tra hoặc không xác định


@dataclass
class FbAccount:
    """
    Domain entity đại diện cho một tài khoản Facebook cần theo dõi.

    Attributes:
        uid: Facebook User ID (định danh duy nhất).
        display_name: Tên hiển thị do người dùng đặt.
        telegram_user_id: ID người dùng Telegram sở hữu account này.
        note: Ghi chú tùy chọn của người dùng.
        price: Giá trị/chi phí liên quan đến tài khoản (nếu có).
        status: Trạng thái hiện tại của tài khoản.
        last_checked_at: Thời điểm kiểm tra trạng thái gần nhất.
        created_at: Thời điểm thêm vào hệ thống.
        updated_at: Thời điểm cập nhật gần nhất.
        id: Primary key trong database (None nếu chưa lưu).
        fb_name: Tên thật trên Facebook (lấy tự động từ Facebook).
        avatar_url: URL ảnh đại diện Facebook.
        died_at: Thời điểm tài khoản chuyển sang trạng thái DISABLED/CHECKPOINT.
    """

    uid: str
    display_name: str
    telegram_user_id: int
    note: Optional[str] = None
    price: Optional[float] = None
    status: AccountStatus = AccountStatus.UNKNOWN
    last_checked_at: Optional[datetime] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    id: Optional[int] = None
    fb_name: Optional[str] = None
    avatar_url: Optional[str] = None
    died_at: Optional[datetime] = None

    def mark_as_checked(self, new_status: AccountStatus) -> None:
        """
        Cập nhật trạng thái sau mỗi lần kiểm tra.
        Tự động ghi nhận thời điểm bắt đầu DIE và xóa khi LIVE trở lại.
        """
        old_status = self.status

        # Ghi nhận thời điểm bắt đầu DIE (lần đầu chuyển sang disabled/checkpoint)
        if (new_status in (AccountStatus.DISABLED, AccountStatus.CHECKPOINT)
                and old_status == AccountStatus.ACTIVE):
            self.died_at = datetime.utcnow()

        # Xóa thời điểm DIE khi LIVE trở lại
        if new_status == AccountStatus.ACTIVE and old_status in (AccountStatus.DISABLED, AccountStatus.CHECKPOINT):
            self.died_at = None

        self.status = new_status
        self.last_checked_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()

    def update_info(
        self,
        display_name: Optional[str] = None,
        note: Optional[str] = None,
        price: Optional[float] = None,
    ) -> None:
        """
        Cập nhật thông tin tài khoản.
        """
        if display_name is not None:
            self.display_name = display_name
        if note is not None:
            self.note = note
        if price is not None:
            self.price = price
        self.updated_at = datetime.utcnow()

    def is_status_changed(self, new_status: AccountStatus) -> bool:
        """Kiểm tra xem trạng thái có thay đổi so với hiện tại không."""
        return self.status != new_status

    def get_processing_minutes(self) -> Optional[int]:
        """
        Tính số phút từ lúc tài khoản DIE đến lúc LIVE trở lại.
        Chỉ có giá trị ngay sau khi tài khoản vừa ACTIVE trở lại.
        """
        if self.died_at is None:
            return 0
        delta = datetime.utcnow() - self.died_at
        return int(delta.total_seconds() / 60)

    def __repr__(self) -> str:
        return (
            f"FbAccount(id={self.id}, uid={self.uid!r}, "
            f"name={self.display_name!r}, status={self.status.value})"
        )
