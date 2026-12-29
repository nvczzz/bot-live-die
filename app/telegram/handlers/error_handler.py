"""
Telegram Handler: Error Handler.

Bắt mọi exception chưa xử lý ở tầng Telegram Handler, ghi log chi tiết
và gửi thông báo nhẹ nhàng cho admin để tránh bot bị crash hoặc im lặng.
"""
from __future__ import annotations

import logging
import traceback
from telegram import Update
from telegram.ext import ContextTypes

from app.config.settings import settings
from app.config.constants import ERROR_EMOJI

logger = logging.getLogger(__name__)


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Hàm xử lý lỗi toàn cục cho Telegram Bot.
    """
    # Ghi log trace lỗi chi tiết
    logger.error(
        msg="Exception chưa được xử lý xảy ra khi xử lý Update:", 
        exc_info=context.error
    )
    
    # Traceback chi tiết (chỉ lưu log để tránh rò rỉ thông tin nhạy cảm ra Telegram)
    tb_list = traceback.format_exception(None, context.error, context.error.__traceback__)
    tb_string = "".join(tb_list)
    logger.debug(f"Traceback chi tiết:\n{tb_string}")

    # Nếu lỗi xảy ra do tin nhắn của admin, thông báo lỗi nhẹ nhàng
    if isinstance(update, Update) and update.effective_message:
        try:
            # Chỉ gửi tin nhắn nếu người dùng là admin
            user_id = update.effective_user.id if update.effective_user else None
            
            if user_id and user_id in settings.ADMIN_IDS:
                await update.effective_message.reply_html(
                    f"{ERROR_EMOJI} <b>Đã xảy ra lỗi không mong muốn trong hệ thống.</b>\n"
                    f"Chi tiết lỗi đã được ghi vào hệ thống log để admin kiểm tra."
                )
        except Exception as e:
            logger.error(f"Không thể gửi thông báo lỗi tới người dùng: {str(e)}")
