"""
Abstract Service Interfaces (Core Layer).

Định nghĩa "hợp đồng" cho các service thực hiện business logic.
Các Telegram handlers và Scheduler chỉ gọi qua các interface này.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Optional

from app.core.entities.account import FbAccount, AccountStatus
from app.core.entities.user import BotUser


class IAccountService(ABC):
    """
    Interface định nghĩa business logic cho quản lý FbAccount.
    """

    @abstractmethod
    async def add_account(
        self,
        telegram_user_id: int,
        uid: str,
        display_name: str,
        note: Optional[str] = None,
        price: Optional[float] = None,
    ) -> FbAccount:
        """
        Thêm một tài khoản Facebook mới vào danh sách theo dõi.
        Kiểm tra trùng lặp và định dạng UID.
        """
        ...

    @abstractmethod
    async def get_account(self, account_id: int, telegram_user_id: int) -> FbAccount:
        """
        Lấy thông tin chi tiết tài khoản.
        """
        ...

    @abstractmethod
    async def get_accounts_by_user(
        self,
        telegram_user_id: int,
        page: int = 1,
        page_size: int = 10,
    ) -> tuple[List[FbAccount], int]:
        """
        Lấy danh sách tài khoản của user (phân trang).
        Trả về: (Danh sách accounts, tổng số lượng accounts).
        """
        ...

    @abstractmethod
    async def update_account(
        self,
        account_id: int,
        telegram_user_id: int,
        display_name: Optional[str] = None,
        note: Optional[str] = None,
        price: Optional[float] = None,
    ) -> FbAccount:
        """
        Cập nhật thông tin tài khoản Facebook.
        """
        ...

    @abstractmethod
    async def delete_account(self, account_id: int, telegram_user_id: int) -> bool:
        """
        Xóa tài khoản khỏi danh sách theo dõi.
        """
        ...

    @abstractmethod
    async def check_single_account(
        self, account_id: int, telegram_user_id: int
    ) -> FbAccount:
        """
        Yêu cầu kiểm tra thủ công trạng thái của một tài khoản cụ thể.
        """
        ...


class ICheckService(ABC):
    """
    Interface định nghĩa logic kiểm tra trạng thái Facebook.
    Tách biệt hoàn toàn khỏi delivery layer và database.
    """

    @abstractmethod
    async def check_status(self, uid: str) -> AccountStatus:
        """
        Thực hiện gửi request hoặc dùng logic nghiệp vụ để xác định trạng thái Facebook UID.
        """
        ...

    @abstractmethod
    async def resolve_to_uid(self, input_str: str) -> str:
        """
        Chuyển đổi link FB, username FB hoặc UID thành UID dạng số.
        """
        ...

    @abstractmethod
    async def fetch_profile_info(self, uid: str) -> dict:
        """
        Lấy thông tin profile Facebook: tên thật và URL ảnh đại diện.
        Trả về dict với keys: 'fb_name', 'avatar_url'.
        """
        ...




class INotificationService(ABC):
    """
    Interface định nghĩa logic gửi thông báo cho Telegram User.
    """

    @abstractmethod
    async def notify_status_change(
        self,
        telegram_user_id: int,
        account: FbAccount,
        old_status: AccountStatus,
    ) -> None:
        """
        Gửi thông báo thay đổi trạng thái của tài khoản đến người dùng.
        """
        ...
