"""
Main Entry Point.

Điểm khởi chạy duy nhất của Telegram Monitor Bot.
Kết nối cơ sở dữ liệu, chạy migration, khởi tạo Repo, Service, Scheduler
và đăng ký các sự kiện tương tác của Telegram Bot.
"""
from __future__ import annotations

import logging
import asyncio
from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
)

from app.config.settings import settings
from app.config.logger import setup_logger
from app.database.connection import DatabaseConnectionManager
from app.database.migrations import DatabaseMigration
from app.repositories.user_repository import UserRepository
from app.repositories.account_repository import AccountRepository
from app.services.check_service import CheckService
from app.services.account_service import AccountService
from app.services.notification_service import NotificationService
from app.scheduler.scheduler import BotScheduler

# Import Handlers
from app.telegram.handlers.start_handler import start_command, help_command
from app.telegram.handlers.account_handler import (
    add_command,
    list_command,
    info_command,
    delete_command,
    edit_command,
)
from app.telegram.handlers.check_handler import check_command
from app.telegram.handlers.callback_handler import handle_callback_query
from app.telegram.handlers.error_handler import error_handler

# Thiết lập logger trước tiên
setup_logger()
logger = logging.getLogger("app.main")


async def _handle_health_request(
    reader: asyncio.StreamReader, writer: asyncio.StreamWriter
) -> None:
    """Phản hồi HTTP 200 OK để Render Web Service biết bot đang hoạt động."""
    try:
        await asyncio.wait_for(reader.read(1024), timeout=5.0)
        response = (
            b"HTTP/1.1 200 OK\r\n"
            b"Content-Type: text/plain; charset=utf-8\r\n"
            b"Content-Length: 2\r\n"
            b"Connection: close\r\n"
            b"\r\n"
            b"OK"
        )
        writer.write(response)
        await writer.drain()
    except Exception:
        pass
    finally:
        writer.close()
        try:
            await writer.wait_closed()
        except Exception:
            pass


async def start_health_server(port: int) -> asyncio.AbstractServer:
    """Khởi chạy HTTP healthcheck server nhẹ trên cổng PORT (dùng cho Render Free)."""
    server = await asyncio.start_server(_handle_health_request, "0.0.0.0", port)
    logger.info(f"Healthcheck HTTP server đang lắng nghe tại 0.0.0.0:{port}")
    return server


async def main() -> None:
    """
    Hàm khởi động chính của ứng dụng.
    """
    logger.info("=== Bắt đầu khởi động FB Account Monitor Bot ===")

    # 1. Khởi tạo Database Connection Manager & chạy migration tạo bảng
    db_manager = DatabaseConnectionManager(settings.DATABASE_PATH)
    migration = DatabaseMigration(db_manager)
    try:
        await migration.run_migrations()
    except Exception as e:
        logger.critical(f"Không thể khởi tạo cơ sở dữ liệu: {str(e)}", exc_info=True)
        return

    # 2. Khởi tạo Repositories & Services
    user_repo = UserRepository(db_manager)
    account_repo = AccountRepository(db_manager)
    
    check_service = CheckService()
    account_service = AccountService(account_repo, check_service)
    notification_service = NotificationService(settings.BOT_TOKEN)

    # 3. Khởi tạo và kích hoạt Scheduler ngầm
    scheduler = BotScheduler(
        account_repo=account_repo,
        check_service=check_service,
        notification_service=notification_service
    )
    scheduler.start()

    # 4. Xây dựng Telegram Application
    # Sử dụng ApplicationBuilder của python-telegram-bot
    application = ApplicationBuilder().token(settings.BOT_TOKEN).build()

    # Chia sẻ Repo và Service vào bot_data để các Handlers truy xuất dễ dàng
    application.bot_data["user_repo"] = user_repo
    application.bot_data["account_repo"] = account_repo
    application.bot_data["account_service"] = account_service
    application.bot_data["check_service"] = check_service
    application.bot_data["notification_service"] = notification_service

    # 5. Đăng ký các Lệnh (Commands)
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("add", add_command))
    application.add_handler(CommandHandler("list", list_command))
    application.add_handler(CommandHandler("info", info_command))
    application.add_handler(CommandHandler("delete", delete_command))
    application.add_handler(CommandHandler("edit", edit_command))
    application.add_handler(CommandHandler("check", check_command))

    # 6. Đăng ký Callback Query Handler (Cho các nút bấm bàn phím Inline)
    application.add_handler(CallbackQueryHandler(handle_callback_query))

    # 7. Đăng ký bộ xử lý lỗi toàn cục (Global Error Handler)
    application.add_error_handler(error_handler)

    logger.info("Đăng ký tất cả Telegram Handlers thành công.")
    logger.info("Bot đang kết nối với Telegram API và bắt đầu lắng nghe sự kiện...")

    # 8. Khởi chạy HTTP healthcheck server (phục vụ Render Web Service gói Free)
    health_server = await start_health_server(settings.PORT)

    # 9. Khởi chạy Bot theo cơ chế không gây blocking để đồng hành cùng Scheduler
    async with application:
        await application.initialize()
        await application.start()
        await application.updater.start_polling(allowed_updates=Update.ALL_TYPES)
        
        # Giữ chương trình chạy ổn định cho đến khi nhận được tín hiệu dừng
        # Ví dụ: Nhấn Ctrl+C ở local hoặc Render gửi tín hiệu SIGTERM để khởi động lại
        try:
            while True:
                await asyncio.sleep(3600)  # Sleep 1 giờ và lặp lại để giữ event loop chạy
        except (KeyboardInterrupt, asyncio.CancelledError):
            logger.info("Nhận được tín hiệu ngắt, đang tiến hành tắt ứng dụng an toàn...")
        finally:
            # Tắt healthcheck server, scheduler và dừng kết nối bot an toàn
            health_server.close()
            await health_server.wait_closed()
            scheduler.shutdown()
            await application.updater.stop()
            await application.stop()
            await application.shutdown()
            logger.info("=== FB Account Monitor Bot đã dừng hoạt động an toàn ===")


if __name__ == "__main__":
    try:
        # Chạy Event Loop chính
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Ứng dụng dừng đột ngột do lệnh ngắt hệ thống.")
