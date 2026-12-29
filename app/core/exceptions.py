"""
Custom Domain Exceptions.

Tất cả exception của business logic được định nghĩa tập trung tại đây.
Mục đích: phân biệt rõ lỗi domain với lỗi hệ thống (IOError, ValueError...).
"""


class BotBaseException(Exception):
    """Base exception cho toàn bộ dự án."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


# ── Account Exceptions ────────────────────────────────────────────────────────

class AccountNotFoundException(BotBaseException):
    """Không tìm thấy tài khoản Facebook trong database."""


class AccountAlreadyExistsException(BotBaseException):
    """Tài khoản Facebook đã tồn tại trong danh sách theo dõi."""


class AccountLimitExceededException(BotBaseException):
    """Người dùng đã đạt giới hạn số tài khoản được theo dõi."""


class InvalidUidException(BotBaseException):
    """UID Facebook không hợp lệ (sai định dạng, quá ngắn/dài...)."""


# ── User Exceptions ───────────────────────────────────────────────────────────

class UserNotFoundException(BotBaseException):
    """Không tìm thấy người dùng Telegram trong database."""


class UserNotAuthorizedException(BotBaseException):
    """Người dùng không có quyền thực hiện hành động này."""


# ── Service Exceptions ────────────────────────────────────────────────────────

class CheckServiceException(BotBaseException):
    """Lỗi xảy ra trong quá trình kiểm tra trạng thái tài khoản."""


class NotificationException(BotBaseException):
    """Lỗi khi gửi thông báo Telegram."""


# ── Database Exceptions ───────────────────────────────────────────────────────

class DatabaseException(BotBaseException):
    """Lỗi tầng database không thể phục hồi."""


class DatabaseConnectionException(DatabaseException):
    """Không thể kết nối đến database."""
