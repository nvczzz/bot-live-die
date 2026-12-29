"""
Telegram Handler: Start & Help.

Xử lý lệnh khởi đầu /start và lệnh trợ giúp /help.
Ghi nhận người dùng vào hệ thống khi sử dụng /start.
"""
from __future__ import annotations

import logging
from telegram import Update
from telegram.ext import ContextTypes

from app.telegram.middlewares.auth_middleware import admin_only
from app.config.constants import START_MESSAGE, HELP_MESSAGE
from app.repositories.user_repository import UserRepository

logger = logging.getLogger(__name__)


@admin_only
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Xử lý lệnh /start.
    Ghi nhận thông tin người dùng vào database và hiển thị lời chào kèm Menu.
    """
    user = update.effective_user
    message = update.message
    if not user or not message:
        return

    # Lấy UserRepository từ bot_data được khởi tạo ở main.py
    user_repo: UserRepository = context.bot_data["user_repo"]

    try:
        # Tự động lấy thông tin cũ hoặc tạo user mới trong SQLite
        await user_repo.get_or_create(
            telegram_id=user.id,
            username=user.username,
            full_name=user.full_name,
        )
    except Exception as e:
        logger.error(f"Lỗi ghi nhận user vào database khi chạy /start: {str(e)}", exc_info=True)

    # Gửi tin nhắn chào mừng
    welcome_text = START_MESSAGE.format(name=user.full_name)
    await message.reply_html(welcome_text)


@admin_only
async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Xử lý lệnh /help.
    Hiển thị hướng dẫn sử dụng chi tiết cho admin.
    """
    message = update.message
    if message:
        await message.reply_html(HELP_MESSAGE)
