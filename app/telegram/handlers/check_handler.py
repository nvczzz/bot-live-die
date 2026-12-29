"""
Telegram Handler: Manual Status Check.

Thực hiện lệnh /check để yêu cầu hệ thống kiểm tra ngay lập tức toàn bộ tài khoản Facebook.
"""
from __future__ import annotations

import logging
import asyncio
from telegram import Update
from telegram.ext import ContextTypes

from app.telegram.middlewares.auth_middleware import admin_only
from app.services.account_service import AccountService
from app.services.check_service import CheckService
from app.services.notification_service import NotificationService
from app.repositories.account_repository import AccountRepository
from app.core.entities.account import AccountStatus
from app.config.constants import (
    PROCESS_EMOJI,
    SUCCESS_EMOJI,
    ERROR_EMOJI,
    ACTIVE_EMOJI,
    DISABLED_EMOJI,
    CHECKPOINT_EMOJI,
)
from app.telegram.utils.formatters import format_status


logger = logging.getLogger(__name__)


@admin_only
async def check_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Xử lý lệnh /check.
    Quét qua toàn bộ tài khoản Facebook đang hoạt động, cập nhật trạng thái mới
    và gửi thông báo nếu có sự thay đổi.
    """
    message = update.message
    if not message:
        return

    account_repo: AccountRepository = context.bot_data["account_repo"]
    check_service: CheckService = context.bot_data["check_service"]
    notification_service: NotificationService = context.bot_data["notification_service"]

    # 1. Thông báo bắt đầu
    status_msg = await message.reply_html(
        f"{PROCESS_EMOJI} <b>Bắt đầu kiểm tra trạng thái toàn bộ tài khoản...</b>"
    )

    try:
        # 2. Lấy toàn bộ tài khoản
        accounts = await account_repo.find_all_active()
        
        if not accounts:
            await status_msg.edit_text(
                f"{SUCCESS_EMOJI} Không có tài khoản nào trong hệ thống cần kiểm tra.",
                parse_mode="HTML"
            )
            return

        total_accounts = len(accounts)
        await status_msg.edit_text(
            f"{PROCESS_EMOJI} Đang quét {total_accounts} tài khoản. Vui lòng đợi trong giây lát...",
            parse_mode="HTML"
        )

        changed_count = 0
        success_count = 0
        failed_count = 0

        # Duyệt qua từng tài khoản để kiểm tra
        # Giới hạn số lượng request song song hoặc chạy tuần tự nhanh để tránh bị Facebook chặn (rate limit)
        for idx, account in enumerate(accounts, 1):
            try:
                # Cập nhật tiến trình nhẹ nhàng lên UI (nếu có quá nhiều acc, update mỗi 5-10 acc một lần để tránh rate limit API telegram)
                if total_accounts > 5 and idx % 5 == 0:
                    try:
                        await status_msg.edit_text(
                            f"{PROCESS_EMOJI} Đang quét: {idx}/{total_accounts} tài khoản...",
                            parse_mode="HTML"
                        )
                    except Exception:
                        pass  # Bỏ qua nếu message không đổi (Telegram rate limit edit)

                old_status = account.status
                # Gửi request check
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

                # Cập nhật thời điểm kiểm tra và trạng thái
                account.mark_as_checked(new_status)
                await account_repo.save(account)
                
                success_count += 1

                # Nếu trạng thái thay đổi, gửi thông báo ngay
                if old_status != new_status:
                    changed_count += 1
                    await notification_service.notify_status_change(
                        telegram_user_id=account.telegram_user_id,
                        account=account,
                        old_status=old_status
                    )

            except Exception as item_err:
                logger.error(f"Lỗi khi check tài khoản {account.uid}: {str(item_err)}")
                failed_count += 1

        # 3. Thông báo kết quả tổng hợp
        summary_text = (
            f"{SUCCESS_EMOJI} <b>Quá trình kiểm tra hoàn tất!</b>\n\n"
            f"📊 <b>Kết quả tổng quan:</b>\n"
            f"🟢 Quét thành công: {success_count}/{total_accounts}\n"
            f"🔴 Quét lỗi: {failed_count}\n"
            f"🔄 Trạng thái thay đổi: <b>{changed_count}</b> tài khoản.\n\n"
            f"<i>Hệ thống tự động thông báo chi tiết các tài khoản đổi trạng thái ở trên (nếu có).</i>"
        )
        await status_msg.edit_text(summary_text, parse_mode="HTML")

    except Exception as e:
        logger.error(f"Lỗi nghiêm trọng khi thực hiện lệnh check: {str(e)}", exc_info=True)
        try:
            await status_msg.edit_text(
                f"{ERROR_EMOJI} <b>Đã có lỗi hệ thống xảy ra khi đang chạy check.</b>",
                parse_mode="HTML"
            )
        except Exception:
            pass
