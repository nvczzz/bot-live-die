"""
SQLite Repository Implementation: BotUser.

Triển khai interface IUserRepository sử dụng aiosqlite làm driver truy vấn SQLite.
"""
from __future__ import annotations

import logging
from typing import Optional
from datetime import datetime

from app.core.entities.user import BotUser
from app.core.interfaces.repository import IUserRepository
from app.database.connection import DatabaseConnectionManager
from app.models.user_model import UserModel

logger = logging.getLogger(__name__)


class UserRepository(IUserRepository):
    """
    Repository thao tác bảng 'users' trong SQLite.
    """

    def __init__(self, conn_manager: DatabaseConnectionManager) -> None:
        """
        Khởi tạo repository với Connection Manager.
        """
        self.conn_manager = conn_manager

    async def save(self, user: BotUser) -> BotUser:
        """
        Lưu mới hoặc cập nhật thông tin user.
        """
        user_data = UserModel.to_db_dict(user)
        
        async with self.conn_manager.connect() as conn:
            if user.id is None:
                # Insert mới
                query = """
                    INSERT INTO users (telegram_id, username, full_name, is_active, created_at, last_active_at)
                    VALUES (:telegram_id, :username, :full_name, :is_active, :created_at, :last_active_at)
                """
                cursor = await conn.execute(query, user_data)
                user.id = cursor.lastrowid
                logger.info(f"Đã thêm người dùng Telegram mới: {user.display_name} (ID: {user.telegram_id})")
            else:
                # Update thông tin hiện tại
                query = """
                    UPDATE users 
                    SET username = :username,
                        full_name = :full_name,
                        is_active = :is_active,
                        last_active_at = :last_active_at
                    WHERE id = :id
                """
                data_to_update = {**user_data, "id": user.id}
                await conn.execute(query, data_to_update)
                logger.debug(f"Đã cập nhật thông tin người dùng ID: {user.telegram_id}")
                
        return user

    async def find_by_telegram_id(self, telegram_id: int) -> Optional[BotUser]:
        """
        Tìm user dựa trên telegram id.
        """
        query = "SELECT * FROM users WHERE telegram_id = ?"
        async with self.conn_manager.connect() as conn:
            async with conn.execute(query, (telegram_id,)) as cursor:
                row = await cursor.fetchone()
                if row:
                    return UserModel.to_entity(row)
        return None

    async def get_or_create(
        self,
        telegram_id: int,
        username: Optional[str],
        full_name: str,
    ) -> BotUser:
        """
        Lấy thông tin người dùng nếu đã tồn tại, nếu chưa có thì tự động tạo mới.
        """
        user = await self.find_by_telegram_id(telegram_id)
        if user:
            # Cập nhật thông tin mới nhất từ Telegram và thời gian hoạt động
            user.username = username
            user.full_name = full_name
            user.update_activity()
            return await self.save(user)

        # Tạo mới
        new_user = BotUser(
            telegram_id=telegram_id,
            username=username,
            full_name=full_name
        )
        return await self.save(new_user)
