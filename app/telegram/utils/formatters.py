"""
Utility Formatters.

Cung cấp các hàm tiện ích để format hiển thị thông tin tài khoản Facebook
và các thẻ HTML/Markdown đẹp mắt, chống lỗi cú pháp tin nhắn Telegram.
"""
from __future__ import annotations

import html
from datetime import datetime
from typing import Optional

from app.core.entities.account import FbAccount, AccountStatus


def escape_html(text: Optional[str]) -> str:
    """Escape ký tự đặc biệt để tránh lỗi parse HTML của Telegram."""
    if not text:
        return ""
    return html.escape(text)


def format_price(price: Optional[float]) -> str:
    """Format giá tiền theo chuẩn Việt Nam."""
    if price is None:
        return "<i>Chưa cấu hình</i>"
    return f"{price:,.0f}đ"


def format_datetime_vn(dt: Optional[datetime]) -> str:
    """Format datetime theo múi giờ Việt Nam (UTC+7)."""
    if not dt:
        return "<i>Chưa có</i>"
    from datetime import timezone, timedelta
    vn_tz = timezone(timedelta(hours=7))
    local_dt = dt.replace(tzinfo=timezone.utc).astimezone(vn_tz)
    return local_dt.strftime("%H:%M:%S %d/%m/%Y")


def format_add_success(account: FbAccount, show_detail: bool = True) -> str:
    """
    Format thông báo sau khi thêm tài khoản thành công.
    Hiển thị đúng format như yêu cầu:
    - Nếu FB LIVE: Trạng thái theo dõi/tiến trình là DIE 🔴 (Ngừng quét / Hoàn tất)
    - Nếu FB DIE: Trạng thái theo dõi/tiến trình là LIVE 🟢 (Đang hoạt động / Quét tìm LIVE)
    """
    uid_link = f'<a href="https://www.facebook.com/profile.php?id={account.uid}">{account.uid}</a>'

    if account.status == AccountStatus.ACTIVE:
        status_line = f"✅ UID {uid_link} - LIVE 🟢"
        progress_line = "🔴 DIE (Đã dừng theo dõi / Hoàn tất) ❌"
        fb_name_line = escape_html(account.fb_name) if account.fb_name else "<i>Bắt buộc phải tìm được tên</i>"
    elif account.status == AccountStatus.DISABLED:
        status_line = f"❌ UID {uid_link} - DIE 💀"
        progress_line = "🟢 LIVE (Đang hoạt động theo dõi chờ LIVE) ✅"
        fb_name_line = "Không tìm thấy tên (Acc DIE)"
    elif account.status == AccountStatus.CHECKPOINT:
        status_line = f"⚠️ UID {uid_link} - CHECKPOINT ⚠️"
        progress_line = "🟢 LIVE (Đang hoạt động theo dõi Checkpoint) ✅"
        fb_name_line = "Không tìm thấy tên (Acc DIE)"
    else:
        status_line = f"❓ UID {uid_link} - UNKNOWN"
        progress_line = "🟡 LIVE (Đang hoạt động theo dõi) ✅"
        fb_name_line = "Không tìm thấy tên (Acc UNKNOWN)"

    if not show_detail:
        return (
            f"<b>✅ Đã thêm UID thành công!</b>\n\n"
            f"{status_line}\n"
            f"👤 <b>Tên Facebook:</b> {fb_name_line}"
        )

    note_line = escape_html(account.note) if account.note else "<i>Không có</i>"
    price_line = format_price(account.price)
    time_line = format_datetime_vn(account.last_checked_at or account.created_at)

    return (
        f"<b>✅ Đã thêm UID thành công!</b>\n\n"
        f"{status_line}\n"
        f"👤 <b>Tên Facebook:</b> {fb_name_line}\n"
        f"📝 <b>Ghi chú:</b> {note_line}\n"
        f"💰 <b>Giá:</b> {price_line}\n"
        f"🔄 <b>Tiến trình:</b> {progress_line}\n"
        f"🕐 <b>Thời gian:</b> {time_line}"
    )




def format_status(status: AccountStatus) -> str:
    """ Định dạng trạng thái kèm emoji. """
    if status == AccountStatus.ACTIVE:
        return "🟢 HOẠT ĐỘNG"
    elif status == AccountStatus.DISABLED:
        return "🔴 BỊ VÔ HIỆU HÓA"
    elif status == AccountStatus.CHECKPOINT:
        return "🟡 CHECKPOINT"
    return "❓ KHÔNG XÁC ĐỊNH"


def format_account_detail(account: FbAccount) -> str:
    """
    Tạo nội dung HTML hiển thị chi tiết tài khoản Facebook.
    """
    if account.status == AccountStatus.ACTIVE:
        status_str = "✅ LIVE / Hoạt động"
        fb_name_line = escape_html(account.fb_name) if account.fb_name else "<i>Bắt buộc phải tìm được tên</i>"
    elif account.status == AccountStatus.DISABLED:
        status_str = "❌ DIE 💀"
        fb_name_line = "Không tìm thấy tên (Acc DIE)"
    elif account.status == AccountStatus.CHECKPOINT:
        status_str = "⚠️ CHECKPOINT"
        fb_name_line = "Không tìm thấy tên (Acc DIE)"
    else:
        status_str = "❓ Chưa xác định"
        fb_name_line = "Không tìm thấy tên (Acc UNKNOWN)"

    uid_link = f'<a href="https://www.facebook.com/profile.php?id={account.uid}">{account.uid}</a>'
    note_str = escape_html(account.note) if account.note else "<i>Trống</i>"
    price_str = format_price(account.price)
    created_str = format_datetime_vn(account.created_at)
    checked_str = format_datetime_vn(account.last_checked_at)

    return (
        f"🆔 <b>UID:</b> {uid_link}\n"
        f"👤 <b>Tên gợi nhớ:</b> {escape_html(account.display_name)}\n"
        f"📛 <b>Tên Facebook:</b> {fb_name_line}\n"
        f"📶 <b>Trạng thái:</b> {status_str}\n"
        f"📝 <b>Ghi chú:</b> {note_str}\n"
        f"💰 <b>Giá:</b> {price_str}\n"
        f"📅 <b>Thêm lúc:</b> <i>{created_str}</i>\n"
        f"⏱ <b>Check cuối:</b> <i>{checked_str}</i>"
    )



def format_notify_live(account: FbAccount, processing_minutes: int = 0) -> str:
    """
    Format thông báo khi tài khoản LIVE trở lại - đúng như ảnh mẫu.
    """
    uid_link = f'<a href="https://www.facebook.com/profile.php?id={account.uid}">{account.uid}</a>'
    fb_name_line = escape_html(account.fb_name) if account.fb_name else "<i>Bắt buộc phải tìm được tên</i>"
    note_line = escape_html(account.note) if account.note else "<i>Không có</i>"
    price_line = format_price(account.price)
    time_line = format_datetime_vn(account.last_checked_at or datetime.utcnow())

    return (
        f"🔔 🟢 <b>THÔNG BÁO TÀI KHOẢN ĐÃ LIVE!</b>\n\n"
        f"✅ UID {uid_link} - đã Sống lại ✅\n"
        f"👤 <b>Tên Facebook:</b> {fb_name_line}\n"
        f"📝 <b>Ghi chú:</b> {note_line}\n"
        f"💰 <b>Giá:</b> {price_line}\n"
        f"🔄 <b>Tiến trình:</b> 🔴 DIE (Đã dừng theo dõi / Hoàn tất) ❌\n"
        f"🕐 <b>Thời gian:</b> {time_line}\n"
        f"⏱ <b>Thời Gian Xử Lý:</b> {processing_minutes} phút"
    )


def format_notify_die(account: FbAccount) -> str:
    """
    Format thông báo khi tài khoản DIE.
    """
    uid_link = f'<a href="https://www.facebook.com/profile.php?id={account.uid}">{account.uid}</a>'
    fb_name_line = "Không tìm thấy tên (Acc DIE)"
    note_line = escape_html(account.note) if account.note else "<i>Không có</i>"
    price_line = format_price(account.price)
    time_line = format_datetime_vn(account.last_checked_at or datetime.utcnow())

    return (
        f"🔔 🔴 <b>THÔNG BÁO TÀI KHOẢN ĐÃ DIE!</b>\n\n"
        f"❌ UID {uid_link} - DIE 💀\n"
        f"👤 <b>Tên Facebook:</b> {fb_name_line}\n"
        f"📝 <b>Ghi chú:</b> {note_line}\n"
        f"💰 <b>Giá:</b> {price_line}\n"
        f"🔄 <b>Tiến trình:</b> 🟢 LIVE (Đang hoạt động theo dõi chờ LIVE) ✅\n"
        f"🕐 <b>Thời gian:</b> {time_line}"
    )

