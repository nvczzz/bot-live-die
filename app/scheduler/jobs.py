"""
Scheduler Jobs.

Định nghĩa các công việc (Jobs) chạy ngầm tự động định kỳ.
Job chính: quét và kiểm tra trạng thái Facebook của toàn bộ tài khoản.
"""
from __future__ import annotations

import logging
from app.core.entities.account import AccountStatus
from app.repositories.account_repository import AccountRepository
from app.services.check_service import CheckService
from app.services.notification_service import NotificationService


logger = logging.getLogger(__name__)


async def check_all_accounts_job(
    account_repo: AccountRepository,
    check_service: CheckService,
    notification_service: NotificationService,
) -> None:
    """
    Job tự động quét toàn bộ tài khoản FB trong database.
    So sánh trạng thái và thông báo nếu có sự thay đổi.
    """
    logger.info("Scheduler: Bắt đầu chu kỳ quét tự động trạng thái các tài khoản Facebook...")
    
    try:
        # 1. Lấy tất cả tài khoản cần theo dõi
        accounts = await account_repo.find_all_active()
        
        if not accounts:
            logger.info("Scheduler: Không có tài khoản nào được lưu trữ để quét.")
            return

        logger.info(f"Scheduler: Tìm thấy {len(accounts)} tài khoản cần kiểm tra.")

        changed_count = 0

        # 2. Duyệt qua từng tài khoản và kiểm tra
        for account in accounts:
            try:
                old_status = account.status
                
                # Gọi check status (đã có sleep nhẹ và retry bên trong check_service)
                new_status = await check_service.check_status(account.uid)
                
                # Nếu chuyển sang LIVE, fetch profile info
                if new_status == AccountStatus.ACTIVE:
                    profile_info = await check_service.fetch_profile_info(account.uid)
                    if profile_info.get("fb_name"):
                        account.fb_name = profile_info["fb_name"]
                    if profile_info.get("avatar_url"):
                        account.avatar_url = profile_info["avatar_url"]
                else:
                    # DIE: không tìm thấy tên
                    account.fb_name = None

                # Lưu thông tin kiểm tra
                account.mark_as_checked(new_status)
                await account_repo.save(account)

                # 3. So sánh và thông báo nếu đổi trạng thái
                if old_status != new_status:
                    changed_count += 1
                    logger.info(
                        f"Scheduler: Phát hiện UID {account.uid} đổi trạng thái "
                        f"[{old_status.value}] -> [{new_status.value}]"
                    )
                    
                    # Gửi tin nhắn qua Telegram Bot
                    await notification_service.notify_status_change(
                        telegram_user_id=account.telegram_user_id,
                        account=account,
                        old_status=old_status
                    )

            except Exception as item_err:
                logger.error(f"Scheduler: Lỗi khi xử lý kiểm tra UID {account.uid}: {str(item_err)}")

        logger.info(
            f"Scheduler: Chu kỳ quét tự động hoàn tất. "
            f"Tổng số tài khoản thay đổi trạng thái: {changed_count}."
        )

    except Exception as e:
        logger.error(f"Scheduler: Lỗi nghiêm trọng xảy ra trong quá trình chạy job quét tự động: {str(e)}", exc_info=True)
