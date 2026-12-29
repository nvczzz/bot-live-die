"""
Database Connection Manager.

Quản lý kết nối SQLite bất đồng bộ sử dụng aiosqlite.
Cung cấp context manager để tự động đóng mở connection.
"""
from __future__ import annotations

import os
import aiosqlite
import logging
from typing import AsyncGenerator
from contextlib import asynccontextmanager

logger = logging.getLogger(__name__)


class DatabaseConnectionManager:
    """
    Quản lý kết nối tới SQLite Database.
    """

    def __init__(self, db_path: str) -> None:
        """
        Khởi tạo Connection Manager.

        Args:
            db_path: Đường dẫn tới file sqlite (ví dụ: database.sqlite).
        """
        self.db_path = db_path

    @asynccontextmanager
    async def connect(self) -> AsyncGenerator[aiosqlite.Connection, None]:
        """
        Context manager để lấy kết nối bất đồng bộ.
        Tự động commit khi thành công, rollback khi xảy ra lỗi.
        """
        # Đảm bảo thư mục chứa file db đã tồn tại
        db_dir = os.path.dirname(os.path.abspath(self.db_path))
        if db_dir:
            os.makedirs(db_dir, exist_ok=True)

        logger.debug(f"Đang kết nối tới database SQLite tại: {self.db_path}")
        async with aiosqlite.connect(self.db_path) as conn:
            # Bật tính năng khóa ngoại (Foreign Key constraints) của SQLite
            await conn.execute("PRAGMA foreign_keys = ON;")
            # Chế độ WAL (Write-Ahead Logging) giúp ghi và đọc song song tốt hơn
            await conn.execute("PRAGMA journal_mode = WAL;")
            
            # Cấu hình trả về kết quả dạng Row thay vì tuple mặc định
            conn.row_factory = aiosqlite.Row
            
            try:
                yield conn
                await conn.commit()
            except Exception as e:
                await conn.rollback()
                logger.error(f"Lỗi database connection context, rollback transaction: {str(e)}")
                raise
