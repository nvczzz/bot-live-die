"""
SQLite Repository Implementation: FbAccount.

Triển khai interface IAccountRepository sử dụng aiosqlite để thao tác dữ liệu.
"""
from __future__ import annotations

import logging
from typing import List, Optional
from datetime import datetime

from app.core.entities.account import FbAccount, AccountStatus
from app.core.interfaces.repository import IAccountRepository
from app.database.connection import DatabaseConnectionManager
from app.models.account_model import AccountModel

logger = logging.getLogger(__name__)


class AccountRepository(IAccountRepository):
    """
    Repository thao tác bảng 'accounts' trong SQLite.
    """

    def __init__(self, conn_manager: DatabaseConnectionManager) -> None:
        self.conn_manager = conn_manager

    async def save(self, account: FbAccount) -> FbAccount:
        """
        Lưu mới hoặc cập nhật thông tin một tài khoản Facebook.
        """
        account_data = AccountModel.to_db_dict(account)
        
        async with self.conn_manager.connect() as conn:
            if account.id is None:
                # Thêm mới tài khoản
                query = """
                    INSERT INTO accounts (
                        uid, display_name, telegram_user_id, note, price, 
                        status, last_checked_at, created_at, updated_at,
                        fb_name, avatar_url, died_at
                    ) VALUES (
                        :uid, :display_name, :telegram_user_id, :note, :price, 
                        :status, :last_checked_at, :created_at, :updated_at,
                        :fb_name, :avatar_url, :died_at
                    )
                """
                cursor = await conn.execute(query, account_data)
                account.id = cursor.lastrowid
                logger.info(f"Đã lưu tài khoản FB mới: {account.display_name} (UID: {account.uid})")
            else:
                # Cập nhật tài khoản hiện có
                query = """
                    UPDATE accounts
                    SET display_name = :display_name,
                        note = :note,
                        price = :price,
                        status = :status,
                        last_checked_at = :last_checked_at,
                        updated_at = :updated_at,
                        fb_name = :fb_name,
                        avatar_url = :avatar_url,
                        died_at = :died_at
                    WHERE id = :id
                """
                data_to_update = {**account_data, "id": account.id}
                await conn.execute(query, data_to_update)
                logger.debug(f"Đã cập nhật thông tin tài khoản ID: {account.id}")
                
        return account

    async def find_by_id(self, account_id: int) -> Optional[FbAccount]:
        """
        Tìm tài khoản theo primary key.
        """
        query = "SELECT * FROM accounts WHERE id = ?"
        async with self.conn_manager.connect() as conn:
            async with conn.execute(query, (account_id,)) as cursor:
                row = await cursor.fetchone()
                if row:
                    return AccountModel.to_entity(row)
        return None

    async def find_by_uid(self, uid: str, telegram_user_id: int) -> Optional[FbAccount]:
        """
        Tìm tài khoản theo UID Facebook của một người dùng cụ thể.
        """
        query = "SELECT * FROM accounts WHERE uid = ? AND telegram_user_id = ?"
        async with self.conn_manager.connect() as conn:
            async with conn.execute(query, (uid, telegram_user_id)) as cursor:
                row = await cursor.fetchone()
                if row:
                    return AccountModel.to_entity(row)
        return None

    async def find_all_by_user(
        self,
        telegram_user_id: int,
        offset: int = 0,
        limit: int = 10,
    ) -> List[FbAccount]:
        """
        Lấy danh sách các tài khoản đang theo dõi của một user (phân trang).
        """
        query = """
            SELECT * FROM accounts 
            WHERE telegram_user_id = ? 
            ORDER BY created_at DESC 
            LIMIT ? OFFSET ?
        """
        accounts = []
        async with self.conn_manager.connect() as conn:
            async with conn.execute(query, (telegram_user_id, limit, offset)) as cursor:
                rows = await cursor.fetchall()
                for row in rows:
                    accounts.append(AccountModel.to_entity(row))
        return accounts

    async def count_by_user(self, telegram_user_id: int) -> int:
        """
        Đếm số tài khoản hiện có của một user.
        """
        query = "SELECT COUNT(*) as count FROM accounts WHERE telegram_user_id = ?"
        async with self.conn_manager.connect() as conn:
            async with conn.execute(query, (telegram_user_id,)) as cursor:
                row = await cursor.fetchone()
                if row:
                    return row["count"]
        return 0

    async def find_all_active(self) -> List[FbAccount]:
        """
        Lấy tất cả tài khoản từ database để Scheduler tiến hành kiểm tra.
        Chỉ lấy các tài khoản chưa LIVE (status != 'active').
        """
        query = "SELECT * FROM accounts WHERE status != 'active'"
        accounts = []
        async with self.conn_manager.connect() as conn:
            async with conn.execute(query) as cursor:
                rows = await cursor.fetchall()
                for row in rows:
                    accounts.append(AccountModel.to_entity(row))
        return accounts

    async def update_status(self, account_id: int, new_status: AccountStatus) -> None:
        """
        Cập nhật trạng thái của tài khoản và thời điểm kiểm tra cuối.
        """
        now = datetime.utcnow().isoformat()
        query = """
            UPDATE accounts 
            SET status = ?, last_checked_at = ?, updated_at = ?
            WHERE id = ?
        """
        async with self.conn_manager.connect() as conn:
            await conn.execute(query, (new_status.value, now, now, account_id))
            logger.debug(f"Đã cập nhật trạng thái mới [{new_status.value}] cho account ID {account_id}")

    async def delete(self, account_id: int) -> bool:
        """
        Xóa một tài khoản khỏi danh sách theo dõi.
        """
        query = "DELETE FROM accounts WHERE id = ?"
        async with self.conn_manager.connect() as conn:
            cursor = await conn.execute(query, (account_id,))
            deleted = cursor.rowcount > 0
            if deleted:
                logger.info(f"Đã xóa tài khoản ID: {account_id} khỏi database.")
            return deleted

    async def exists(self, uid: str, telegram_user_id: int) -> bool:
        """
        Kiểm tra một UID đã tồn tại trong danh sách của user cụ thể chưa.
        """
        query = "SELECT 1 FROM accounts WHERE uid = ? AND telegram_user_id = ? LIMIT 1"
        async with self.conn_manager.connect() as conn:
            async with conn.execute(query, (uid, telegram_user_id)) as cursor:
                row = await cursor.fetchone()
                return row is not None
