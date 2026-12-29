"""
Telegram Keyboards Module.

Định nghĩa các bàn phím Inline tương tác thông minh cho giao diện bot.
"""
from __future__ import annotations

from typing import List
from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from app.core.entities.account import FbAccount
from app.config.constants import (
    CB_ACCOUNT_PREFIX,
    CB_PAGE_PREFIX,
    CB_CHECK_PREFIX,
    CB_DELETE_PREFIX,
    CB_CONFIRM_DELETE_PREFIX,
    CB_CLOSE,
    PREV_EMOJI,
    NEXT_EMOJI,
    REFRESH_EMOJI,
    TRASH_EMOJI,
    EDIT_EMOJI,
    BACK_EMOJI,
    ACTIVE_EMOJI,
    DISABLED_EMOJI,
    CHECKPOINT_EMOJI,
)


def get_accounts_keyboard(
    accounts: List[FbAccount],
    page: int,
    total_pages: int,
) -> InlineKeyboardMarkup:
    """
    Tạo bàn phím danh sách tài khoản kèm phân trang và xem chi tiết.
    """
    keyboard = []

    # 1. Danh sách các nút tài khoản (nhấn vào xem chi tiết)
    for acc in accounts:
        # Hiển thị icon trạng thái trước tên tài khoản
        status_icon = "❓"
        if acc.status.value == "active":
            status_icon = ACTIVE_EMOJI
        elif acc.status.value == "disabled":
            status_icon = DISABLED_EMOJI
        elif acc.status.value == "checkpoint":
            status_icon = CHECKPOINT_EMOJI

        button_text = f"{status_icon} {acc.display_name} ({acc.uid})"
        callback_data = f"{CB_ACCOUNT_PREFIX}{acc.id}"
        keyboard.append([InlineKeyboardButton(button_text, callback_data=callback_data)])

    # 2. Hàng nút phân trang
    pagination_row = []
    if page > 1:
        pagination_row.append(
            InlineKeyboardButton(f"{PREV_EMOJI} Trước", callback_data=f"{CB_PAGE_PREFIX}{page - 1}")
        )
    
    # Nút chỉ số trang hiện tại
    if total_pages > 0:
        pagination_row.append(
            InlineKeyboardButton(f"Trang {page}/{total_pages}", callback_data="noop")
        )

    if page < total_pages:
        pagination_row.append(
            InlineKeyboardButton(f"Sau {NEXT_EMOJI}", callback_data=f"{CB_PAGE_PREFIX}{page + 1}")
        )

    if pagination_row:
        keyboard.append(pagination_row)

    # 3. Nút đóng bảng điều khiển
    keyboard.append([InlineKeyboardButton("❌ Đóng Menu", callback_data=CB_CLOSE)])

    return InlineKeyboardMarkup(keyboard)


def get_account_detail_keyboard(account_id: int, page_back: int = 1) -> InlineKeyboardMarkup:
    """
    Bàn phím tương tác khi xem chi tiết một tài khoản FB.
    """
    keyboard = [
        [
            InlineKeyboardButton(f"{REFRESH_EMOJI} Kiểm tra ngay", callback_data=f"{CB_CHECK_PREFIX}{account_id}"),
            InlineKeyboardButton(f"{TRASH_EMOJI} Xóa", callback_data=f"{CB_DELETE_PREFIX}{account_id}"),
        ],
        [
            InlineKeyboardButton(f"{BACK_EMOJI} Quay lại danh sách", callback_data=f"{CB_PAGE_PREFIX}{page_back}")
        ]
    ]
    return InlineKeyboardMarkup(keyboard)


def get_delete_confirm_keyboard(account_id: int) -> InlineKeyboardMarkup:
    """
    Bàn phím xác nhận xóa tài khoản để tránh thao tác nhầm.
    """
    keyboard = [
        [
            InlineKeyboardButton("🚨 Xác nhận xóa", callback_data=f"{CB_CONFIRM_DELETE_PREFIX}{account_id}"),
            InlineKeyboardButton("❌ Hủy bỏ", callback_data=f"{CB_ACCOUNT_PREFIX}{account_id}"),
        ]
    ]
    return InlineKeyboardMarkup(keyboard)


def get_hide_show_keyboard(account_id: int, show_detail: bool = True) -> InlineKeyboardMarkup:
    """
    Bàn phím "Ẩn thông tin / Hiện thông tin" dùng sau khi thêm tài khoản.
    Có các nút:
    - Done (đóng panel/tin nhắn)
    - Hủy (xóa tài khoản)
    - Cập nhật (check ngay)
    - Danh sách (quay lại danh sách)
    """
    if show_detail:
        toggle_button = InlineKeyboardButton(
            "🙈 Ẩn thông tin",
            callback_data=f"hide_detail_{account_id}"
        )
    else:
        toggle_button = InlineKeyboardButton(
            "👁 Hiện thông tin",
            callback_data=f"show_detail_{account_id}"
        )

    keyboard = [
        [toggle_button],
        [
            InlineKeyboardButton("✅ Done", callback_data=CB_CLOSE),
            InlineKeyboardButton("❌ Hủy", callback_data=f"{CB_DELETE_PREFIX}{account_id}"),
        ],
        [
            InlineKeyboardButton("🔄 Cập nhật", callback_data=f"{CB_CHECK_PREFIX}{account_id}"),
            InlineKeyboardButton("📋 Danh sách", callback_data=f"{CB_PAGE_PREFIX}1"),
        ]
    ]
    return InlineKeyboardMarkup(keyboard)


