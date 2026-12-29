"""
Scheduler Setup.

Khởi tạo và quản lý vòng đời của AsyncIOScheduler.
Đăng ký job quét tự động với cấu hình thời gian chạy linh hoạt từ biến môi trường.
"""
from __future__ import annotations

import logging
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.config.settings import settings
from app.scheduler.jobs import check_all_accounts_job
from app.repositories.account_repository import AccountRepository
from app.services.check_service import CheckService
from app.services.notification_service import NotificationService

logger = logging.getLogger(__name__)


class BotScheduler:
    """
    Quản lý bộ lập lịch tác vụ ngầm (Scheduler) của bot.
    """

    def __init__(
        self,
        account_repo: AccountRepository,
        check_service: CheckService,
        notification_service: NotificationService,
    ) -> None:
        self.scheduler = AsyncIOScheduler()
        self.account_repo = account_repo
        self.check_service = check_service
        self.notification_service = notification_service

    def start(self) -> None:
        """
        Bắt đầu khởi chạy Scheduler.
        """
        interval_minutes = settings.CHECK_INTERVAL_MINUTES
        logger.info(f"Khởi chạy bộ lập lịch quét tự động định kỳ: {interval_minutes} phút/lần.")

        # Thêm job quét tự động, truyền các service cần thiết làm tham số
        self.scheduler.add_job(
            func=check_all_accounts_job,
            trigger=IntervalTrigger(minutes=interval_minutes),
            args=[self.account_repo, self.check_service, self.notification_service],
            id="facebook_status_monitor_job",
            replace_existing=True,
        )

        self.scheduler.start()
        logger.info("Scheduler ngầm đã được kích hoạt thành công.")

    def shutdown(self) -> None:
        """
        Dừng scheduler khi tắt ứng dụng.
        """
        if self.scheduler.running:
            self.scheduler.shutdown(wait=False)
            logger.info("Đã dừng bộ lập lịch Scheduler.")
        else:
            logger.warning("Yêu cầu dừng Scheduler nhưng bộ lập lịch chưa hoạt động.")
