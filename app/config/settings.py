"""
Configuration Settings Module.

Sử dụng pydantic-settings để đọc và xác thực cấu hình từ biến môi trường hoặc file .env.
Giúp phát hiện sớm các lỗi cấu hình sai/thiếu ngay khi bot khởi chạy (fail-fast).
"""
import os
from typing import List, Optional, Any
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Chứa toàn bộ cấu hình của ứng dụng.
    """
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    # Telegram configuration
    BOT_TOKEN: str = Field(..., description="Token Telegram Bot nhận từ BotFather")
    ADMIN_IDS: List[int] = Field(
        default_factory=list, 
        description="Danh sách ID Telegram Admin được phân quyền sử dụng hệ thống, phân cách bằng dấu phẩy"
    )

    @field_validator("ADMIN_IDS", mode="before")
    @classmethod
    def parse_admin_ids(cls, v: Any) -> List[int]:
        if isinstance(v, str):
            # Hỗ trợ chuỗi trống hoặc chuỗi dạng JSON list: "[123, 456]"
            val = v.strip()
            if not val:
                return []
            if val.startswith("[") and val.endswith("]"):
                import json
                try:
                    parsed = json.loads(val)
                    if isinstance(parsed, list):
                        return [int(x) for x in parsed]
                except Exception:
                    pass
            # Hỗ trợ phân tách dấu phẩy
            return [int(x.strip()) for x in val.split(",") if x.strip()]
        if isinstance(v, int):
            return [v]
        if isinstance(v, list):
            return [int(x) for x in v]
        return v


    # Database configuration
    DATABASE_PATH: str = Field(
        default="data/db.sqlite",
        description="Đường dẫn lưu trữ file SQLite"
    )

    # Scheduler configuration
    # Hỗ trợ cấu hình: 1, 5, 10, 30 phút
    CHECK_INTERVAL_MINUTES: int = Field(
        default=10,
        ge=1,
        le=1440,
        description="Khoảng thời gian kiểm tra tự động giữa các lần (phút)"
    )

    # Logging configuration
    LOG_LEVEL: str = Field(default="INFO", description="Mức độ ghi log (DEBUG, INFO, WARNING, ERROR, CRITICAL)")
    LOG_FILE_PATH: str = Field(default="logs/bot.log", description="Đường dẫn file ghi log")

    # Facebook check configurations
    MAX_ACCOUNTS_PER_USER: int = Field(
        default=100,
        description="Số lượng tài khoản FB tối đa một user được theo dõi"
    )

    # Render integration (Port definition if needed for webhooks/health checks)
    PORT: int = Field(default=8080, description="Cổng chạy web server nếu triển khai webhooks/port binding trên Render")


# Khởi tạo instance cấu hình toàn cục
# Sẽ tự động load file .env nằm ở thư mục chạy chính
settings = Settings()
