"""
Database Migration System.

Thực hiện khởi tạo database schema ban đầu cho SQLite.
"""
import logging
import aiosqlite
from app.database.connection import DatabaseConnectionManager

logger = logging.getLogger(__name__)


class DatabaseMigration:
    """
    Thực hiện tạo bảng và cập nhật cấu trúc database.
    """

    def __init__(self, connection_manager: DatabaseConnectionManager) -> None:
        self.conn_manager = connection_manager

    async def run_migrations(self) -> None:
        """
        Khởi tạo các bảng nếu chưa tồn tại.
        """
        logger.info("Bắt đầu chạy migration khởi tạo database...")
        
        async with self.conn_manager.connect() as conn:
            # 1. Tạo bảng users
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    telegram_id INTEGER UNIQUE NOT NULL,
                    username TEXT,
                    full_name TEXT NOT NULL,
                    is_active INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL,
                    last_active_at TEXT NOT NULL
                );
            """)
            
            # Tạo index cho telegram_id
            await conn.execute("CREATE INDEX IF NOT EXISTS idx_users_telegram_id ON users (telegram_id);")

            # 2. Tạo bảng accounts
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS accounts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    uid TEXT NOT NULL,
                    display_name TEXT NOT NULL,
                    telegram_user_id INTEGER NOT NULL,
                    note TEXT,
                    price REAL,
                    status TEXT NOT NULL,
                    last_checked_at TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    fb_name TEXT,
                    avatar_url TEXT,
                    died_at TEXT,
                    FOREIGN KEY (telegram_user_id) REFERENCES users (telegram_id) ON DELETE CASCADE,
                    UNIQUE(uid, telegram_user_id)
                );
            """)

            # Tạo index cho uid, telegram_user_id, status
            await conn.execute("CREATE INDEX IF NOT EXISTS idx_accounts_uid_user ON accounts (uid, telegram_user_id);")
            await conn.execute("CREATE INDEX IF NOT EXISTS idx_accounts_user ON accounts (telegram_user_id);")
            await conn.execute("CREATE INDEX IF NOT EXISTS idx_accounts_status ON accounts (status);")

            # 3. Migration thêm cột mới vào bảng accounts nếu chưa có (an toàn khi DB cũ)
            try:
                await conn.execute("ALTER TABLE accounts ADD COLUMN fb_name TEXT;")
                logger.info("Migration: Đã thêm cột fb_name vào bảng accounts.")
            except Exception:
                pass  # Cột đã tồn tại, bỏ qua

            try:
                await conn.execute("ALTER TABLE accounts ADD COLUMN avatar_url TEXT;")
                logger.info("Migration: Đã thêm cột avatar_url vào bảng accounts.")
            except Exception:
                pass

            try:
                await conn.execute("ALTER TABLE accounts ADD COLUMN died_at TEXT;")
                logger.info("Migration: Đã thêm cột died_at vào bảng accounts.")
            except Exception:
                pass

            logger.info("Chạy migration hoàn tất thành công.")
