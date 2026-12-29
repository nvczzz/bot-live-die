"""
Telegram Handler: Callback Query.

Xử lý các sự kiện click nút bấm (Inline Keyboard buttons) từ người dùng.
Bao gồm: chuyển trang danh sách, xem chi tiết tài khoản, check thủ công nhanh, xóa tài khoản.
"""
from __future__ import annotations

import logging
import math
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

from app.telegram.middlewares.auth_middleware import admin_only
from app.telegram.keyboards.inline_keyboards import (
    get_accounts_keyboard,
    get_account_detail_keyboard,
    get_delete_confirm_keyboard,
    get_hide_show_keyboard,
)
from app.telegram.utils.formatters import format_account_detail, format_add_success, escape_html

from app.services.account_service import AccountService
from app.repositories.account_repository import AccountRepository
from app.services.check_service import CheckService
from app.config.constants import (
    CB_ACCOUNT_PREFIX,
    CB_PAGE_PREFIX,
    CB_CHECK_PREFIX,
    CB_DELETE_PREFIX,
    CB_CONFIRM_DELETE_PREFIX,
    CB_CLOSE,
    SUCCESS_EMOJI,
    ERROR_EMOJI,
    PROCESS_EMOJI,
)

logger = logging.getLogger(__name__)


@admin_only
async def handle_callback_query(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Router phân tách và điều phối xử lý callback từ các nút bấm.
    """
    query = update.callback_query
    if not query:
        return

    # Trả lời Telegram ngay lập tức để tắt trạng thái loading của nút
    await query.answer()

    data = query.data
    if not data:
        return

    user_id = query.from_user.id
    account_service: AccountService = context.bot_data["account_service"]
    account_repo: AccountRepository = context.bot_data["account_repo"]
    check_service: CheckService = context.bot_data["check_service"]

    try:
        # 0. Bỏ qua nút không có action (noop - nút trang hiện tại)
        if data == "noop":
            return

        # 1. Đóng panel menu
        if data == CB_CLOSE:
            try:
                await query.message.delete()
            except Exception:
                pass
            return

        # 1.1 Xử lý Ẩn thông tin tài khoản
        if data.startswith("hide_detail_"):
            account_id = int(data[len("hide_detail_"):])
            account = await account_service.get_account(account_id, user_id)
            detail_html = format_add_success(account, show_detail=False)
            markup = get_hide_show_keyboard(account.id, show_detail=False)
            await query.edit_message_text(
                text=detail_html,
                reply_markup=markup,
                parse_mode="HTML"
            )
            return

        # 1.2 Xử lý Hiện thông tin tài khoản
        if data.startswith("show_detail_"):
            account_id = int(data[len("show_detail_"):])
            account = await account_service.get_account(account_id, user_id)
            detail_html = format_add_success(account, show_detail=True)
            markup = get_hide_show_keyboard(account.id, show_detail=True)
            await query.edit_message_text(
                text=detail_html,
                reply_markup=markup,
                parse_mode="HTML"
            )
            return

        # 2. Xử lý phân trang danh sách accounts: "page_<num>"
        if data.startswith(CB_PAGE_PREFIX):
            page = int(data[len(CB_PAGE_PREFIX):])
            accounts, total_count = await account_service.get_accounts_by_user(
                telegram_user_id=user_id,
                page=page,
                page_size=10
            )
            
            if not accounts and page > 1:
                # Nếu trang trống (do vừa xóa acc ở trang cuối), quay lại trang trước
                page = page - 1
                accounts, total_count = await account_service.get_accounts_by_user(
                    telegram_user_id=user_id,
                    page=page,
                    page_size=10
                )

            total_pages = math.ceil(total_count / 10)
            markup = get_accounts_keyboard(accounts, page=page, total_pages=total_pages)
            
            await query.edit_message_text(
                text=f"📋 <b>DANH SÁCH FB ACCOUNTS ({total_count})</b>\n"
                     f"Chọn một tài khoản bên dưới để xem chi tiết hoặc thực hiện thao tác:",
                reply_markup=markup,
                parse_mode="HTML"
            )
            return

        # 3. Xem chi tiết tài khoản: "acc_<id>"
        if data.startswith(CB_ACCOUNT_PREFIX):
            account_id = int(data[len(CB_ACCOUNT_PREFIX):])
            account = await account_service.get_account(account_id, user_id)
            
            detail_html = format_account_detail(account)
            markup = get_account_detail_keyboard(account.id, page_back=1)
            
            await query.edit_message_text(
                text=detail_html,
                reply_markup=markup,
                parse_mode="HTML"
            )
            return

        # 4. Kiểm tra trạng thái ngay lập tức của 1 account: "check_<id>"
        if data.startswith(CB_CHECK_PREFIX):
            account_id = int(data[len(CB_CHECK_PREFIX):])
            
            # Thay đổi text tạm thời báo hiệu đang check
            await query.edit_message_text(
                text=f"{PROCESS_EMOJI} Đang quét trạng thái tài khoản..."
            )
            
            # Thực hiện check và lưu
            account = await account_service.check_single_account(account_id, user_id)
            
            detail_html = format_account_detail(account)
            markup = get_account_detail_keyboard(account.id, page_back=1)
            
            await query.edit_message_text(
                text=detail_html,
                reply_markup=markup,
                parse_mode="HTML"
            )
            return

        # 5. Yêu cầu xóa (hiển thị xác nhận): "del_<id>"
        if data.startswith(CB_DELETE_PREFIX):
            account_id = int(data[len(CB_DELETE_PREFIX):])
            account = await account_service.get_account(account_id, user_id)
            
            markup = get_delete_confirm_keyboard(account.id)
            await query.edit_message_text(
                text=f"🚨 <b>XÁC NHẬN NGỪNG THEO DÕI</b>\n\n"
                     f"Bạn có chắc chắn muốn xóa tài khoản <b>{escape_html(account.display_name)}</b> "
                     f"(UID: <code>{account.uid}</code>)?",
                reply_markup=markup,
                parse_mode="HTML"
            )
            return

        # 6. Xác nhận xóa thực tế: "cfdel_<id>"
        if data.startswith(CB_CONFIRM_DELETE_PREFIX):
            account_id = int(data[len(CB_CONFIRM_DELETE_PREFIX):])
            
            # Xóa
            success = await account_service.delete_account(account_id, user_id)
            
            if success:
                # Trả về màn hình thông báo và nút quay lại danh sách
                keyboard = [[InlineKeyboardButton(f"📋 Quay lại danh sách", callback_data=f"{CB_PAGE_PREFIX}1")]]
                markup = InlineKeyboardMarkup(keyboard)
                
                await query.edit_message_text(
                    text=f"{SUCCESS_EMOJI} <b>Đã xóa tài khoản khỏi danh sách theo dõi thành công.</b>",
                    reply_markup=markup,
                    parse_mode="HTML"
                )
            else:
                await query.edit_message_text(
                    text=f"{ERROR_EMOJI} <b>Lỗi:</b> Không thể thực hiện xóa tài khoản này."
                )
            return

    except Exception as e:
        logger.error(f"Lỗi khi xử lý Callback Query: {str(e)}", exc_info=True)
        try:
            await query.edit_message_text(
                text=f"{ERROR_EMOJI} Đã xảy ra lỗi khi thực thi hành động này."
            )
        except Exception:
            pass
