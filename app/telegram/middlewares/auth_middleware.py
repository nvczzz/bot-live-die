"""
Authorization Middleware / Decorator.

Kiểm tra quyền hạn người dùng Telegram gửi tin nhắn đến.
Chỉ cho phép các Telegram ID có trong cấu hình settings.ADMIN_IDS được phép sử dụng.
"""
from __future__ import annotations

import logging
from functools import wraps
from typing import Callable, Any
from telegram import Update
from telegram.ext import ContextTypes

from app.config.settings import settings
from app.config.constants import WARNING_EMOJI

logger = logging.getLogger(__name__)


def admin_only(func: Callable[..., Any]) -> Callable[..., Any]:
    """
    Decorator kiểm tra quyền Admin.
    Nếu user gửi lệnh không phải Admin, gửi tin nhắn cảnh báo từ chối truy cập.
    """
    @wraps(func)
    async def wrapper(
        update: Update,
        context: ContextTypes.DEFAULT_TYPE,
        *args: Any,
        **kwargs: Any,
    ) -> Any:
        # Lấy thông tin user từ Update (tin nhắn chat hoặc click callback)
        user = update.effective_user
        if not user:
            logger.warning("Không thể lấy thông tin người dùng từ sự kiện Update.")
            return

        user_id = user.id

        # Kiểm tra xem user_id có nằm trong danh sách Admin cấu hình không
        if user_id not in settings.ADMIN_IDS:
            logger.warning(
                f"Truy cập trái phép bị từ chối: User {user.full_name} "
                f"({user.username or 'No Username'}, ID: {user_id}) cố gắng sử dụng lệnh {func.__name__}"
            )
            
            refusal_text = (
                f"{WARNING_EMOJI} <b>TRUY CẬP BỊ TỪ CHỐI</b>\n\n"
                f"Bạn không có quyền sử dụng hệ thống này.\n"
                f"Vui lòng liên hệ quản trị viên và cung cấp ID của bạn:\n"
                f"👉 ID của bạn: <code>{user_id}</code>"
            )

            # Phản hồi phù hợp tùy theo sự kiện (tin nhắn chat thường hay click nút bấm inline)
            if update.message:
                await update.message.reply_html(refusal_text)
            elif update.callback_query:
                await update.callback_query.answer("Bạn không có quyền admin!", show_alert=True)
            return

        # Cho phép chạy tiếp
        return await func(update, context, *args, **kwargs)

    return wrapper
