"""
Service Implementation: Telegram Notification.

Triển khai INotificationService để gửi thông báo thay đổi trạng thái tài khoản.
Sử dụng python-telegram-bot Bot client để gửi tin nhắn bất đồng bộ.
"""
from __future__ import annotations

import logging
from datetime import datetime
from telegram import Bot
from telegram.constants import ParseMode
from telegram.error import TelegramError

from app.core.entities.account import FbAccount, AccountStatus
from app.core.interfaces.service import INotificationService
from app.telegram.utils.formatters import format_notify_live, format_notify_die

logger = logging.getLogger(__name__)


class NotificationService(INotificationService):
    """
    Gửi thông báo tới người dùng Telegram qua Telegram Bot API.
    """

    def __init__(self, bot_token: str) -> None:
        self.bot = Bot(token=bot_token)

    async def notify_status_change(
        self,
        telegram_user_id: int,
        account: FbAccount,
        old_status: AccountStatus,
    ) -> None:
        """
        Gửi thông báo định dạng đẹp mắt khi phát hiện trạng thái tài khoản FB thay đổi.
        - Nếu LIVE trở lại: gửi ảnh đại diện + thông báo với thời gian xử lý
        - Nếu DIE: gửi thông báo cảnh báo
        """
        try:
            # TH1: Tài khoản vừa LIVE trở lại (từ DIE/CHECKPOINT)
            if (account.status == AccountStatus.ACTIVE
                    and old_status in (AccountStatus.DISABLED, AccountStatus.CHECKPOINT)):

                # Tính thời gian xử lý
                processing_minutes = account.get_processing_minutes()

                message_text = format_notify_live(account, processing_minutes)

                # Gửi ảnh + caption nếu có avatar
                if account.avatar_url:
                    try:
                        await self.bot.send_photo(
                            chat_id=telegram_user_id,
                            photo=account.avatar_url,
                            caption=message_text,
                            parse_mode=ParseMode.HTML,
                        )
                        logger.info(
                            f"Đã gửi thông báo LIVE (kèm ảnh) UID {account.uid} -> user {telegram_user_id}"
                        )
                        return
                    except TelegramError as photo_err:
                        logger.warning(
                            f"Không gửi được ảnh cho UID {account.uid}, sẽ gửi text: {photo_err}"
                        )

                # Nếu không gửi được ảnh, gửi text thuần
                await self.bot.send_message(
                    chat_id=telegram_user_id,
                    text=message_text,
                    parse_mode=ParseMode.HTML,
                )

            # TH2: Tài khoản vừa DIE (từ ACTIVE)
            elif (account.status in (AccountStatus.DISABLED, AccountStatus.CHECKPOINT)
                    and old_status == AccountStatus.ACTIVE):

                message_text = format_notify_die(account)
                await self.bot.send_message(
                    chat_id=telegram_user_id,
                    text=message_text,
                    parse_mode=ParseMode.HTML,
                )
                logger.info(
                    f"Đã gửi thông báo DIE UID {account.uid} -> user {telegram_user_id}"
                )

            # TH3: Các thay đổi trạng thái khác (ít quan trọng hơn)
            else:
                logger.info(
                    f"Bỏ qua thông báo: UID {account.uid} [{old_status.value}] -> [{account.status.value}] "
                    f"(Không thuộc pattern LIVE/DIE chính)"
                )

        except TelegramError as e:
            logger.error(
                f"Không thể gửi thông báo tới Telegram user {telegram_user_id} do lỗi: {str(e)}"
            )
