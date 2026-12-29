"""
Service Implementation: FbAccount Management.

Triển khai IAccountService thực hiện các logic nghiệp vụ (CRUD, validate nghiệp vụ,
giới hạn số tài khoản, cập nhật trạng thái đơn lẻ).
"""
from __future__ import annotations

import logging
import re
from typing import List, Optional, Tuple

from app.core.entities.account import FbAccount, AccountStatus
from app.core.interfaces.repository import IAccountRepository
from app.core.interfaces.service import IAccountService, ICheckService
from app.core.exceptions import (
    AccountAlreadyExistsException,
    AccountLimitExceededException,
    AccountNotFoundException,
    InvalidUidException,
)
from app.config.settings import settings

logger = logging.getLogger(__name__)


class AccountService(IAccountService):
    """
    Quản lý nghiệp vụ liên quan đến tài khoản Facebook.
    """

    def __init__(
        self,
        account_repo: IAccountRepository,
        check_service: ICheckService,
    ) -> None:
        self.account_repo = account_repo
        self.check_service = check_service
        # Regex kiểm tra UID Facebook: chỉ chấp nhận số (từ 5 đến 20 chữ số)
        self.uid_pattern = re.compile(r"^\d{5,20}$")

    def _validate_uid(self, uid: str) -> None:
        """
        Kiểm tra định dạng UID Facebook.
        """
        if not uid or not self.uid_pattern.match(uid.strip()):
            raise InvalidUidException(f"UID Facebook '{uid}' không đúng định dạng. Phải là dãy số từ 5 đến 20 ký tự.")

    async def add_account(
        self,
        telegram_user_id: int,
        uid: str,
        display_name: str,
        note: Optional[str] = None,
        price: Optional[float] = None,
    ) -> FbAccount:
        """
        Thêm tài khoản FB mới vào hệ thống.
        """
        # Phân giải Link FB, Username hoặc UID thành UID dạng số duy nhất
        resolved_uid = await self.check_service.resolve_to_uid(uid.strip())


        # 1. Kiểm tra giới hạn số lượng tài khoản của user
        current_count = await self.account_repo.count_by_user(telegram_user_id)
        if current_count >= settings.MAX_ACCOUNTS_PER_USER:
            logger.warning(f"User {telegram_user_id} vượt quá giới hạn theo dõi ({settings.MAX_ACCOUNTS_PER_USER})")
            raise AccountLimitExceededException(
                f"Bạn đã đạt giới hạn tối đa {settings.MAX_ACCOUNTS_PER_USER} tài khoản theo dõi."
            )

        # 2. Kiểm tra trùng lặp
        if await self.account_repo.exists(resolved_uid, telegram_user_id):
            logger.warning(f"Tài khoản FB UID {resolved_uid} đã tồn tại trong danh sách của user {telegram_user_id}")
            raise AccountAlreadyExistsException("Tài khoản này đã được bạn thêm trước đó.")

        # 3. Kiểm tra trạng thái ban đầu của tài khoản ngay lập tức
        initial_status = await self.check_service.check_status(resolved_uid)

        # 4. Lấy thông tin profile Facebook (tên thật + avatar)
        profile_info = {"fb_name": None, "avatar_url": None}
        
        if initial_status == AccountStatus.ACTIVE:
            try:
                profile_info = await self.check_service.fetch_profile_info(resolved_uid)
            except Exception as e:
                logger.warning(f"Lỗi khi lấy thông tin profile cho UID {resolved_uid}: {str(e)}")
            
            if not profile_info.get("fb_name"):
                profile_info["fb_name"] = display_name.strip()
        else:
            # Đối với DIE (disabled/checkpoint): Không tìm được/không lấy tên FB
            # Lấy avatar dự phòng thôi
            profile_info["avatar_url"] = f"https://graph.facebook.com/{resolved_uid}/picture?type=large&width=500&height=500"

        # 5. Tạo mới entity
        new_account = FbAccount(
            uid=resolved_uid,
            display_name=display_name.strip(),
            telegram_user_id=telegram_user_id,
            note=note.strip() if note else None,
            price=price,
            status=AccountStatus.UNKNOWN,
            fb_name=profile_info.get("fb_name"),
            avatar_url=profile_info.get("avatar_url"),
        )
        new_account.mark_as_checked(initial_status)

        # 6. Lưu vào database
        saved_account = await self.account_repo.save(new_account)
        logger.info(f"Đã thêm thành công tài khoản FB {resolved_uid} (fb_name='{new_account.fb_name}') cho user {telegram_user_id}")
        return saved_account


    async def get_account(self, account_id: int, telegram_user_id: int) -> FbAccount:
        """
        Lấy chi tiết tài khoản.
        """
        account = await self.account_repo.find_by_id(account_id)
        if not account or account.telegram_user_id != telegram_user_id:
            raise AccountNotFoundException("Không tìm thấy tài khoản hoặc bạn không có quyền truy cập.")
        return account

    async def get_accounts_by_user(
        self,
        telegram_user_id: int,
        page: int = 1,
        page_size: int = 10,
    ) -> Tuple[List[FbAccount], int]:
        """
        Lấy danh sách tài khoản theo dõi của user kèm phân trang.
        """
        if page < 1:
            page = 1
        
        offset = (page - 1) * page_size
        accounts = await self.account_repo.find_all_by_user(
            telegram_user_id=telegram_user_id,
            offset=offset,
            limit=page_size
        )
        total_count = await self.account_repo.count_by_user(telegram_user_id)
        return accounts, total_count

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
        account = await self.get_account(account_id, telegram_user_id)
        
        # Chỉ cập nhật các giá trị được truyền vào
        account.update_info(
            display_name=display_name.strip() if display_name else None,
            note=note.strip() if note else None,
            price=price,
        )
        
        updated_account = await self.account_repo.save(account)
        logger.info(f"Đã cập nhật tài khoản ID {account_id} cho user {telegram_user_id}")
        return updated_account

    async def delete_account(self, account_id: int, telegram_user_id: int) -> bool:
        """
        Xóa tài khoản khỏi danh sách theo dõi.
        """
        # Xác thực quyền sở hữu trước khi xóa
        await self.get_account(account_id, telegram_user_id)
        return await self.account_repo.delete(account_id)

    async def check_single_account(
        self, account_id: int, telegram_user_id: int
    ) -> FbAccount:
        """
        Yêu cầu kiểm tra trực tiếp trạng thái hiện tại của một tài khoản.
        """
        account = await self.get_account(account_id, telegram_user_id)
        
        # Gọi checker
        new_status = await self.check_service.check_status(account.uid)
        
        # Nếu chuyển sang LIVE, fetch profile info
        if new_status == AccountStatus.ACTIVE:
            profile_info = await self.check_service.fetch_profile_info(account.uid)
            if profile_info.get("fb_name"):
                account.fb_name = profile_info["fb_name"]
            if profile_info.get("avatar_url"):
                account.avatar_url = profile_info["avatar_url"]
        else:
            # DIE: không tìm thấy tên
            account.fb_name = None

        account.mark_as_checked(new_status)
        
        # Lưu lại trạng thái mới
        await self.account_repo.save(account)
        return account

