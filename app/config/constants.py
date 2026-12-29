"""
Constants definitions.

Định nghĩa các hằng số giao diện (UI Emojis), tin nhắn mẫu,
callback query prefixes và các hằng số dùng chung toàn bot.
"""

# ── Emojis Thống Nhất ──────────────────────────────────────────────────────────

SUCCESS_EMOJI = "✅"
ERROR_EMOJI = "❌"
WARNING_EMOJI = "⚠️"
ACTIVE_EMOJI = "🟢"
DISABLED_EMOJI = "🔴"
CHECKPOINT_EMOJI = "🟡"
INFO_EMOJI = "📌"
TIME_EMOJI = "📅"
PRICE_EMOJI = "💰"
NAME_EMOJI = "👤"
NOTE_EMOJI = "📝"
PROCESS_EMOJI = "⏱"
KEYBOARD_EMOJI = "⌨️"
TRASH_EMOJI = "🗑️"
EDIT_EMOJI = "✏️"
REFRESH_EMOJI = "🔄"
BACK_EMOJI = "🔙"
NEXT_EMOJI = "▶️"
PREV_EMOJI = "◀️"


# ── Tin Nhắn Định Dạng Đẹp (HTML format) ───────────────────────────────────────

NOTIFICATION_TEMPLATE = (
    "━━━━━━━━━━━━━━━━━━\n"
    "🔔 <b>THÔNG BÁO TRẠNG THÁI</b>\n\n"
    f"{NAME_EMOJI} <b>Tên:</b> {{display_name}}\n"
    f"🆔 <b>UID:</b> <code>{{uid}}</code>\n"
    f"📶 <b>Trạng thái:</b> {{status_formatted}}\n"
    f"{NOTE_EMOJI} <b>Ghi chú:</b> {{note}}\n"
    f"{PRICE_EMOJI} <b>Giá:</b> {{price}}\n"
    f"{TIME_EMOJI} <b>Thời gian cập nhật:</b> <i>{{time_str}}</i>\n"
    "━━━━━━━━━━━━━━━━━━"
)

ACCOUNT_DETAIL_TEMPLATE = (
    "━━━━━━━━━━━━━━━━━━\n"
    f"{INFO_EMOJI} <b>CHI TIẾT TÀI KHOẢN</b>\n\n"
    f"{NAME_EMOJI} <b>Tên:</b> {{display_name}}\n"
    f"🆔 <b>UID:</b> <code>{{uid}}</code>\n"
    f"📶 <b>Trạng thái:</b> {{status_formatted}}\n"
    f"{NOTE_EMOJI} <b>Ghi chú:</b> {{note}}\n"
    f"{PRICE_EMOJI} <b>Giá:</b> {{price}}\n"
    f"{TIME_EMOJI} <b>Thời gian thêm:</b> <i>{{created_at}}</i>\n"
    f"{PROCESS_EMOJI} <b>Kiểm tra cuối:</b> <i>{{last_checked}}</i>\n"
    "━━━━━━━━━━━━━━━━━━"
)

START_MESSAGE = (
    f"👋 Xin chào <b>{{name}}</b>!\n\n"
    f"🤖 Chào mừng bạn đến với <b>FB Account Monitor Bot</b>.\n"
    f"Bot giúp bạn theo dõi trạng thái hoạt động của các tài khoản Facebook 24/7.\n\n"
    f"{INFO_EMOJI} <b>Các lệnh chính:</b>\n"
    f"\u2795 /add &lt;UID&gt; &lt;Tên&gt; [Ghi chú] [Giá] - Thêm tài khoản cần theo dõi\n"
    f"📋 /list - Hiển thị danh sách tài khoản đang theo dõi\n"
    f"🔍 /check - Kiểm tra ngay lập tức tất cả tài khoản\n"
    f"\u2753 /help - Hướng dẫn chi tiết sử dụng bot\n\n"
    f"<i>Sử dụng bàn phím menu bên dưới để tương tác tiện lợi hơn!</i>"
)

HELP_MESSAGE = (
    f"📖 <b>HƯỚNG DẪN SỬ DỤNG BOT</b>\n\n"
    f"<b>1. Thêm tài khoản:</b>\n"
    f"👉 <code>/add &lt;UID_Facebook&gt; &lt;Tên_Gợi_Nhớ&gt; [Ghi_Chú] [Giá]</code>\n"
    f"<i>Ví dụ:</i> <code>/add 100012345678901 Acc_Clone_01 Via_Ngoai 150000</code>\n\n"
    f"<b>2. Xem danh sách theo dõi:</b>\n"
    f"👉 <code>/list</code>\n"
    f"Hiển thị danh sách tài khoản phân trang, cho phép xem chi tiết, chỉnh sửa hoặc xóa nhanh bằng nút bấm.\n\n"
    f"<b>3. Xem chi tiết:</b>\n"
    f"👉 <code>/info &lt;UID&gt;</code>\n"
    f"Xem trạng thái chi tiết của tài khoản.\n\n"
    f"<b>4. Xóa tài khoản:</b>\n"
    f"👉 <code>/delete &lt;UID&gt;</code>\n"
    f"Ngừng theo dõi tài khoản Facebook.\n\n"
    f"<b>5. Sửa tài khoản:</b>\n"
    f"👉 <code>/edit &lt;UID&gt; [Tên_Mới] [Ghi_Chú_Mới] [Giá_Mới]</code>\n"
    f"Để trống hoặc nhập <code>-</code> nếu không muốn sửa trường đó.\n\n"
    f"<b>6. Kiểm tra thủ công:</b>\n"
    f"👉 <code>/check</code>\n"
    f"Yêu cầu hệ thống kiểm tra ngay lập tức trạng thái của toàn bộ tài khoản."
)


# ── Callback Query Prefixes ───────────────────────────────────────────────────

CB_ACCOUNT_PREFIX = "acc_"
CB_PAGE_PREFIX = "page_"
CB_CHECK_PREFIX = "check_"
CB_DELETE_PREFIX = "del_"
CB_CONFIRM_DELETE_PREFIX = "cfdel_"
CB_EDIT_PREFIX = "edit_"
CB_CLOSE = "close_panel"
