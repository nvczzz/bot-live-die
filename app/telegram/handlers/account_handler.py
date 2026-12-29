"""
Telegram Handler: FB Accounts Management.

Thực hiện các lệnh liên quan đến quản lý tài khoản FB:
- /add: Thêm tài khoản mới
- /list: Liệt kê danh sách (kèm Inline Keyboard phân trang)
- /info: Xem chi tiết tài khoản theo UID
- /delete: Xóa tài khoản theo UID
- /edit: Chỉnh sửa tài khoản theo UID
"""
from __future__ import annotations

import logging
from typing import List
from telegram import Update
from telegram.ext import ContextTypes

from app.telegram.middlewares.auth_middleware import admin_only
from app.telegram.keyboards.inline_keyboards import (
    get_accounts_keyboard, get_account_detail_keyboard,
    get_delete_confirm_keyboard, get_hide_show_keyboard
)
from app.telegram.utils.formatters import format_account_detail, format_add_success, escape_html
from app.services.account_service import AccountService
from app.core.exceptions import BotBaseException
from app.config.constants import (
    SUCCESS_EMOJI,
    ERROR_EMOJI,
    INFO_EMOJI,
    PROCESS_EMOJI,
)

logger = logging.getLogger(__name__)



@admin_only
async def add_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Xử lý lệnh /add <UID/Link/Username> <Tên> [Ghi chú] [Giá]
    Hỗ trợ phân cách bằng ký tự '|' để nhập tên/ghi chú có khoảng trắng dễ dàng hơn.
    """
    message = update.message
    if not message:
        return

    # Lấy text thô của tin nhắn
    message_text = message.text if message.text else ""
    first_space_idx = message_text.find(" ")
    
    # Nếu không có tham số nào đi kèm
    if first_space_idx == -1:
        await message.reply_html(
            f"{INFO_EMOJI} <b>Cú pháp lệnh thêm tài khoản:</b>\n\n"
            f"1️⃣ <b>Cách 1 (Khuyên dùng - hỗ trợ khoảng trắng):</b>\n"
            f"<code>/add UID/Link/Username | Tên gợi nhớ | Ghi chú | Giá</code>\n"
            f"Ví dụ: <code>/add nhat.kem.1234 | Nhật Anh clone | Via ngoại | 150000</code>\n\n"
            f"2️⃣ <b>Cách 2 (Cách cũ - phân tách bằng khoảng trắng):</b>\n"
            f"<code>/add UID/Link/Username Tên_Gợi_Nhớ [Ghi_Chú] [Giá]</code>\n"
            f"Ví dụ: <code>/add 1000284848 Acc_Clone_1 Via_Ngoai 120000</code>"
        )
        return

    raw_args_text = message_text[first_space_idx:].strip()

    # 1. Phân tích tham số nếu người dùng sử dụng dấu gạch đứng "|"
    if "|" in raw_args_text:
        parts = [p.strip() for p in raw_args_text.split("|")]
        if len(parts) < 2 or not parts[0] or not parts[1]:
            await message.reply_html(
                f"{ERROR_EMOJI} <b>Lỗi:</b> Vui lòng nhập tối thiểu UID/Link và Tên gợi nhớ.\n"
                f"Cú pháp: <code>/add UID/Link | Tên gợi nhớ | Ghi chú | Giá</code>"
            )
            return
        
        uid = parts[0]
        display_name = parts[1]
        note = parts[2] if (len(parts) >= 3 and parts[2] and parts[2] != "-") else None
        
        price = None
        if len(parts) >= 4 and parts[3] and parts[3] != "-":
            try:
                price = float(parts[3])
            except ValueError:
                await message.reply_html(f"{ERROR_EMOJI} <b>Lỗi:</b> Giá trị 'Giá' phải là số.")
                return
    else:
        # 2. Phân tích tham số theo khoảng trắng như cũ
        args = context.args
        if not args or len(args) < 2:
            await message.reply_html(
                f"{ERROR_EMOJI} <b>Lỗi:</b> Thiếu UID/Link hoặc Tên gợi nhớ.\n"
                f"Cú pháp: <code>/add UID/Link Tên_gợi_nhớ [Ghi_chú] [Giá]</code>"
            )
            return
        
        uid = args[0]
        display_name = args[1].replace("_", " ")
        
        note = None
        if len(args) >= 3:
            note = args[2].replace("_", " ")

        price = None
        if len(args) >= 4:
            try:
                price = float(args[3])
            except ValueError:
                await message.reply_html(f"{ERROR_EMOJI} <b>Lỗi:</b> Giá trị 'Giá' phải là số.")
                return

    account_service: AccountService = context.bot_data["account_service"]
    
    sent_msg = await message.reply_html(f"{PROCESS_EMOJI} Đang kiểm tra, phân giải UID và thêm vào database...")

    try:
        # Gọi service thêm account (sẽ tự động phân giải username/link thành UID số)
        account = await account_service.add_account(
            telegram_user_id=message.from_user.id,
            uid=uid,
            display_name=display_name,
            note=note,
            price=price,
        )
        
        detail_html = format_add_success(account, show_detail=True)
        markup = get_hide_show_keyboard(account.id, show_detail=True)
        await sent_msg.edit_text(
            detail_html,
            reply_markup=markup,
            parse_mode="HTML"
        )
    except BotBaseException as e:
        await sent_msg.edit_text(f"{ERROR_EMOJI} <b>Thất bại:</b> {e.message}")
    except Exception as e:
        logger.error(f"Lỗi không xác định khi thêm tài khoản: {str(e)}", exc_info=True)
        await sent_msg.edit_text(f"{ERROR_EMOJI} <b>Đã xảy ra lỗi hệ thống.</b> Vui lòng thử lại sau.")




@admin_only
async def list_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Xử lý lệnh /list.
    Hiển thị danh sách tài khoản theo dõi với phân trang (mặc định trang 1).
    """
    message = update.message
    if not message:
        return

    account_service: AccountService = context.bot_data["account_service"]
    user_id = message.from_user.id
    
    try:
        # Lấy trang 1, kích thước 10 tài khoản
        accounts, total_count = await account_service.get_accounts_by_user(
            telegram_user_id=user_id,
            page=1,
            page_size=10
        )

        if not accounts:
            await message.reply_html(
                f"{INFO_EMOJI} Danh sách của bạn hiện đang trống.\n"
                f"Sử dụng <code>/add</code> để bắt đầu theo dõi tài khoản đầu tiên!"
            )
            return

        import math
        total_pages = math.ceil(total_count / 10)
        
        reply_markup = get_accounts_keyboard(accounts, page=1, total_pages=total_pages)
        await message.reply_html(
            f"📋 <b>DANH SÁCH FB ACCOUNTS ({total_count})</b>\n"
            f"Chọn một tài khoản bên dưới để xem chi tiết hoặc thực hiện thao tác:",
            reply_markup=reply_markup
        )
    except Exception as e:
        logger.error(f"Lỗi khi lấy danh sách tài khoản: {str(e)}", exc_info=True)
        await message.reply_html(f"{ERROR_EMOJI} Không thể lấy danh sách. Đã có lỗi xảy ra.")


@admin_only
async def info_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Xử lý lệnh /info <UID>
    """
    message = update.message
    if not message or not context.args:
        await message.reply_html(f"{INFO_EMOJI} Cú pháp: <code>/info &lt;UID&gt;</code>")
        return

    uid = context.args[0].strip()
    account_service: AccountService = context.bot_data["account_service"]
    
    try:
        # Tìm account từ db
        account_repo = context.bot_data["account_repo"]
        account_db = await account_repo.find_by_uid(uid, message.from_user.id)
        
        if not account_db:
            await message.reply_html(f"{ERROR_EMOJI} Không tìm thấy UID <code>{uid}</code> trong danh sách theo dõi của bạn.")
            return

        detail_html = format_account_detail(account_db)
        # Truyền bàn phím chi tiết tài khoản
        markup = get_account_detail_keyboard(account_db.id, page_back=1)
        await message.reply_html(detail_html, reply_markup=markup)
    except Exception as e:
        logger.error(f"Lỗi khi xem chi tiết: {str(e)}", exc_info=True)
        await message.reply_html(f"{ERROR_EMOJI} Đã xảy ra lỗi.")


@admin_only
async def delete_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Xử lý lệnh /delete <UID>
    """
    message = update.message
    if not message or not context.args:
        await message.reply_html(f"{INFO_EMOJI} Cú pháp: <code>/delete &lt;UID&gt;</code>")
        return

    uid = context.args[0].strip()
    account_repo = context.bot_data["account_repo"]
    
    try:
        account = await account_repo.find_by_uid(uid, message.from_user.id)
        if not account:
            await message.reply_html(f"{ERROR_EMOJI} Không tìm thấy UID <code>{uid}</code> trong danh sách theo dõi.")
            return

        markup = get_delete_confirm_keyboard(account.id)
        await message.reply_html(
            f"❓ Bạn có chắc chắn muốn ngừng theo dõi tài khoản <b>{escape_html(account.display_name)}</b> (UID: <code>{uid}</code>)?",
            reply_markup=markup
        )
    except Exception as e:
        logger.error(f"Lỗi khi chạy lệnh xóa: {str(e)}", exc_info=True)
        await message.reply_html(f"{ERROR_EMOJI} Đã xảy ra lỗi.")


@admin_only
async def edit_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Xử lý lệnh /edit <UID/Link/Username> [Tên] [Ghi chú] [Giá]
    Nhập - để bỏ qua không sửa.
    """
    message = update.message
    if not message:
        return

    # Lấy text thô của tin nhắn
    message_text = message.text if message.text else ""
    first_space_idx = message_text.find(" ")
    
    if first_space_idx == -1:
        await message.reply_html(
            f"{INFO_EMOJI} <b>Cú pháp lệnh sửa tài khoản:</b>\n\n"
            f"1️⃣ <b>Cách 1 (Hỗ trợ khoảng trắng):</b>\n"
            f"<code>/edit UID/Link/Username | Tên_Mới | Ghi_Chú_Mới | Giá_Mới</code>\n"
            f"Ví dụ: <code>/edit 1000123 | Nhật Anh mới | - | 180000</code>\n\n"
            f"2️⃣ <b>Cách 2 (Cách cũ - phân tách khoảng trắng):</b>\n"
            f"<code>/edit UID/Link/Username Tên_Mới [Ghi_Chú_Mới] [Giá_Mới]</code>\n"
            f"Ví dụ: <code>/edit 1000123 Acc_Moi - 180000</code>"
        )
        return

    raw_args_text = message_text[first_space_idx:].strip()

    # 1. Phân tích tham số nếu người dùng sử dụng dấu gạch đứng "|"
    if "|" in raw_args_text:
        parts = [p.strip() for p in raw_args_text.split("|")]
        if len(parts) < 2 or not parts[0]:
            await message.reply_html(
                f"{ERROR_EMOJI} <b>Lỗi:</b> Vui lòng nhập tối thiểu UID/Link và trường cần sửa.\n"
                f"Cú pháp: <code>/edit UID/Link | Tên mới | Ghi chú | Giá</code>"
            )
            return
        
        uid = parts[0]
        
        display_name = parts[1] if parts[1] != "-" else None
        note = parts[2] if (len(parts) >= 3 and parts[2] != "-") else None
        
        price = None
        if len(parts) >= 4 and parts[3] != "-":
            try:
                price = float(parts[3])
            except ValueError:
                await message.reply_html(f"{ERROR_EMOJI} <b>Lỗi:</b> Giá trị 'Giá' phải là số.")
                return
    else:
        # 2. Phân tích theo khoảng trắng
        args = context.args
        if not args or len(args) < 2:
            await message.reply_html(
                f"{ERROR_EMOJI} <b>Lỗi:</b> Thiếu tham số sửa.\n"
                f"Cú pháp: <code>/edit UID/Link Tên_mới [Ghi_chú] [Giá]</code>"
            )
            return
        
        uid = args[0]
        
        display_name = args[1].replace("_", " ") if args[1] != "-" else None
        
        note = None
        if len(args) >= 3 and args[2] != "-":
            note = args[2].replace("_", " ")

        price = None
        if len(args) >= 4 and args[3] != "-":
            try:
                price = float(args[3])
            except ValueError:
                await message.reply_html(f"{ERROR_EMOJI} <b>Lỗi:</b> Giá trị 'Giá' phải là số.")
                return

    # Phân giải UID/Link trước khi sửa
    check_service = context.bot_data["check_service"]
    account_repo = context.bot_data["account_repo"]
    account_service: AccountService = context.bot_data["account_service"]
    
    sent_msg = await message.reply_html(f"{PROCESS_EMOJI} Đang tìm kiếm và phân giải tài khoản...")

    try:
        resolved_uid = await check_service.resolve_to_uid(uid)
        account_db = await account_repo.find_by_uid(resolved_uid, message.from_user.id)
        if not account_db:
            await sent_msg.edit_text(f"{ERROR_EMOJI} Không tìm thấy UID <code>{resolved_uid}</code> để sửa trong danh sách của bạn.")
            return

        updated = await account_service.update_account(
            account_id=account_db.id,
            telegram_user_id=message.from_user.id,
            display_name=display_name,
            note=note,
            price=price
        )
        
        detail_html = format_account_detail(updated)
        await sent_msg.edit_text(
            f"{SUCCESS_EMOJI} <b>Cập nhật thông tin tài khoản thành công!</b>\n\n{detail_html}",
            parse_mode="HTML"
        )
    except BotBaseException as e:
        await sent_msg.edit_text(f"{ERROR_EMOJI} <b>Thất bại:</b> {e.message}")
    except Exception as e:
        logger.error(f"Lỗi khi sửa tài khoản: {str(e)}", exc_info=True)
        await sent_msg.edit_text(f"{ERROR_EMOJI} Không thể cập nhật thông tin tài khoản.")
