"""
Abstract Repository Interfaces (Core Layer).

Định nghĩa "hợp đồng" giữa Service Layer và Data Layer.
Service chỉ phụ thuộc vào các interface này — không bao giờ phụ thuộc
vào implementation cụ thể (SQLite, PostgreSQL, ...).

Nguyên tắc: Dependency Inversion Principle (SOLID - D).
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Optional

from app.core.entities.account import FbAccount, AccountStatus
from app.core.entities.user import BotUser


class IAccountRepository(ABC):
    """
    Interface định nghĩa các thao tác dữ liệu cho FbAccount.

    Mọi implementation (SQLite, PostgreSQL, InMemory cho test)
    phải implement đầy đủ các method này.
    """

    @abstractmethod
    async def save(self, account: FbAccount) -> FbAccount:
        """
        Lưu mới hoặc cập nhật một FbAccount.

        Args:
            account: Entity cần lưu.

        Returns:
            Entity đã được lưu (có id nếu là mới).
        """
        ...

    @abstractmethod
    async def find_by_id(self, account_id: int) -> Optional[FbAccount]:
        """
        Tìm tài khoản theo primary key.

        Args:
            account_id: ID trong database.

        Returns:
            FbAccount nếu tìm thấy, None nếu không.
        """
        ...

    @abstractmethod
    async def find_by_uid(
        self, uid: str, telegram_user_id: int
    ) -> Optional[FbAccount]:
        """
        Tìm tài khoản theo Facebook UID và người sở hữu.

        Args:
            uid: Facebook User ID.
            telegram_user_id: Telegram ID của người sở hữu.

        Returns:
            FbAccount nếu tìm thấy, None nếu không.
        """
        ...

    @abstractmethod
    async def find_all_by_user(
        self,
        telegram_user_id: int,
        offset: int = 0,
        limit: int = 10,
    ) -> List[FbAccount]:
        """
        Lấy danh sách tài khoản của một người dùng (có phân trang).

        Args:
            telegram_user_id: Telegram ID của người sở hữu.
            offset: Vị trí bắt đầu.
            limit: Số lượng tối đa trả về.

        Returns:
            Danh sách FbAccount.
        """
        ...

    @abstractmethod
    async def count_by_user(self, telegram_user_id: int) -> int:
        """
        Đếm số tài khoản của một người dùng.

        Args:
            telegram_user_id: Telegram ID của người sở hữu.

        Returns:
            Số lượng tài khoản.
        """
        ...

    @abstractmethod
    async def find_all_active(self) -> List[FbAccount]:
        """
        Lấy toàn bộ tài khoản active để scheduler kiểm tra.

        Returns:
            Danh sách tất cả FbAccount có status không phải UNKNOWN.
        """
        ...

    @abstractmethod
    async def update_status(
        self, account_id: int, new_status: AccountStatus
    ) -> None:
        """
        Cập nhật trạng thái tài khoản (dùng riêng cho scheduler).

        Args:
            account_id: ID tài khoản.
            new_status: Trạng thái mới.
        """
        ...

    @abstractmethod
    async def delete(self, account_id: int) -> bool:
        """
        Xóa tài khoản khỏi database.

        Args:
            account_id: ID tài khoản cần xóa.

        Returns:
            True nếu xóa thành công, False nếu không tìm thấy.
        """
        ...

    @abstractmethod
    async def exists(self, uid: str, telegram_user_id: int) -> bool:
        """
        Kiểm tra tài khoản đã tồn tại trong danh sách của người dùng chưa.

        Args:
            uid: Facebook User ID.
            telegram_user_id: Telegram ID của người sở hữu.

        Returns:
            True nếu đã tồn tại.
        """
        ...


class IUserRepository(ABC):
    """
    Interface định nghĩa các thao tác dữ liệu cho BotUser.
    """

    @abstractmethod
    async def save(self, user: BotUser) -> BotUser:
        """
        Lưu mới hoặc cập nhật một BotUser.

        Args:
            user: Entity cần lưu.

        Returns:
            Entity đã được lưu.
        """
        ...

    @abstractmethod
    async def find_by_telegram_id(self, telegram_id: int) -> Optional[BotUser]:
        """
        Tìm người dùng theo Telegram ID.

        Args:
            telegram_id: ID Telegram duy nhất.

        Returns:
            BotUser nếu tìm thấy, None nếu không.
        """
        ...

    @abstractmethod
    async def get_or_create(
        self,
        telegram_id: int,
        username: Optional[str],
        full_name: str,
    ) -> BotUser:
        """
        Lấy người dùng nếu tồn tại, tạo mới nếu chưa có.

        Args:
            telegram_id: Telegram ID.
            username: Username Telegram.
            full_name: Tên đầy đủ.

        Returns:
            BotUser (mới hoặc đã có).
        """
        ...
