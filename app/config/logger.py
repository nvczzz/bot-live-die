"""
Logger configuration module.

Thiết lập hệ thống logging cho toàn dự án:
- Ghi log ra cả Console (stdout) và File.
- Tự động xoay vòng log file theo ngày (TimedRotatingFileHandler), lưu trữ tối đa 7 ngày.
- Định dạng log chuyên nghiệp: thời gian, mức độ, tên module, dòng code và thông điệp.
"""
import os
import sys
import logging
from logging.handlers import TimedRotatingFileHandler

from app.config.settings import settings


def setup_logger() -> None:
    """
    Cấu hình hệ thống logging toàn cục.
    """
    # Fix UnicodeEncodeError on Windows terminals when printing Vietnamese logs
    if sys.platform.startswith("win"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except AttributeError:
            pass

    log_level_str = settings.LOG_LEVEL.upper()

    log_level = getattr(logging, log_level_str, logging.INFO)

    # Đảm bảo thư mục logs tồn tại
    log_file_path = settings.LOG_FILE_PATH
    log_dir = os.path.dirname(os.path.abspath(log_file_path))
    if log_dir:
        os.makedirs(log_dir, exist_ok=True)

    # Định dạng log thống nhất
    # format: [2026-06-27 18:20:00] [INFO] [app.services.account_service:45] Tin nhắn log
    formatter = logging.Formatter(
        fmt="[%(asctime)s] [%(levelname)s] [%(name)s:%(lineno)d] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # 1. Console Handler (Render đọc trực tiếp từ stdout)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    console_handler.setLevel(log_level)

    # 2. File Handler (Tự động xoay vòng mỗi ngày vào lúc nửa đêm)
    file_handler = TimedRotatingFileHandler(
        filename=log_file_path,
        when="midnight",
        interval=1,
        backupCount=7,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    file_handler.setLevel(log_level)

    # Cấu hình Root Logger
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    
    # Xóa các handler cũ nếu có để tránh lặp log
    root_logger.handlers.clear()
    
    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)

    # Giảm nhiễu log từ các thư viện bên thứ 3
    logging.getLogger("apscheduler").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("telegram").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)

    logging.info(f"Hệ thống logger đã được thiết lập thành công ở mức: {log_level_str}")
