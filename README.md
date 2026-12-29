# 🤖 FB Account Monitor Bot

Telegram Bot chạy 24/7 giúp quản lý và theo dõi trạng thái hoạt động của danh sách tài khoản Facebook (UID), tự động gửi cảnh báo về Telegram khi phát hiện trạng thái thay đổi.

Dự án được thiết kế chuyên nghiệp tuân thủ chặt chẽ **Clean Architecture**, **SOLID**, **Repository Pattern** và chạy bất đồng bộ hoàn toàn (`asyncio`).

---

## ✨ Tính Năng Nổi Bật

- 🛡️ **Bảo mật tuyệt đối**: Chỉ người dùng có trong danh sách `ADMIN_IDS` cấu hình trong `.env` mới có quyền truy cập bot.
- 🔄 **Quét tự động**: Scheduler chạy độc lập lập lịch quét định kỳ (1, 5, 10, 30 phút...) không gây blocking luồng chính.
- 📋 **Bàn phím tương tác Inline**: Giao diện trực quan đẹp mắt, hỗ trợ phân trang (`pagination`) danh sách, xem chi tiết, và xóa an toàn.
- 🔔 **Thông báo thời gian thực**: Định dạng tin nhắn HTML căn lề đẹp mắt, gửi tin thông báo tức thì khi tài khoản đổi trạng thái.
- 💾 **SQLite với WAL mode**: Hoạt động bền bỉ, hỗ trợ đọc ghi song song cao, chống lỗi lock database.
- ☁️ **Sẵn sàng Deploy lên Render**: Đi kèm file `Procfile`, `render.yaml` hỗ trợ lưu trữ Persistent Disk cho file SQLite.

---

## 📐 Cấu Trúc Dự Án (Clean Architecture)

```
project/
├── app/
│   ├── config/          # Quản lý cấu hình toàn hệ thống & Log
│   ├── core/            # Domain Entities, Interfaces & Exceptions (Pure Python)
│   ├── database/        # Quản lý kết nối & Schema migrations cho SQLite
│   ├── models/          # Lớp Mapper ánh xạ SQLite Row <=> Domain Entity
│   ├── repositories/    # Implementation của Repository truy vấn SQL
│   ├── services/        # Nơi chứa Business Logic (Kiểm tra FB, Quản lý Accounts)
│   ├── scheduler/       # Bộ lập lịch AsyncIOScheduler chạy ngầm định kỳ
│   └── telegram/        # Giao diện tương tác Telegram (Handlers, Keyboards, Middlewares)
├── logs/                # Thư mục lưu trữ log xoay vòng theo ngày
├── main.py              # File khởi chạy ứng dụng chính (Entrypoint)
├── Procfile             # Hướng dẫn Render chạy Worker
├── render.yaml          # Blueprint định nghĩa hạ tầng Render (IaC)
└── requirements.txt     # Danh sách thư viện phụ thuộc
```

---

## 🛠️ Cài Đặt và Chạy Local

### 1. Yêu cầu hệ thống
- Python 3.10 trở lên.
- Một token Telegram Bot nhận từ [@BotFather](https://t.me/BotFather).
- Telegram User ID của bạn (sử dụng bot như `@userinfobot` để lấy ID dạng số).

### 2. Các bước thiết lập
1. **Clone mã nguồn về máy**
2. **Tạo môi trường ảo và cài đặt thư viện:**
   ```bash
   python -m venv venv
   # Active môi trường ảo:
   # Trên Windows:
   venv\Scripts\activate
   # Trên Linux/MacOS:
   source venv/bin/activate

   # Cài đặt thư viện
   pip install -r requirements.txt
   ```

3. **Tạo file cấu hình môi trường `.env`:**
   Copy file `.env.example` thành `.env` và cập nhật thông tin của bạn:
   ```bash
   cp .env.example .env
   ```
   *Điền các thông số:*
   - `BOT_TOKEN`: Token bot của bạn.
   - `ADMIN_IDS`: Telegram ID của bạn (ví dụ: `182947294`). Nhiều admin cách nhau bởi dấu phẩy.
   - `CHECK_INTERVAL_MINUTES`: Chu kỳ chạy quét tự động (Ví dụ: `10` phút).

4. **Chạy ứng dụng:**
   ```bash
   python main.py
   ```
   Hệ thống sẽ tự tạo file database SQLite tại `data/db.sqlite` và chạy migration khởi tạo bảng, tạo thư mục ghi log `logs/bot.log`.

---

## ☁️ Triển Khai lên Render (Chạy 24/7 Miễn Phí / Trả Phí)

Dự án đã được tích hợp sẵn cấu hình Blueprint của Render (`render.yaml`) bao gồm cả ổ đĩa lưu trữ ngoài (**Persistent Disk**) để giữ lại file database SQLite khi ứng dụng restart.

### Các bước deploy:
1. Đưa mã nguồn của bạn lên một repository Private hoặc Public trên **GitHub** hoặc **GitLab**.
2. Truy cập vào trang quản lý [Render Dashboard](https://dashboard.render.com/).
3. Bấm **New** -> Chọn **Blueprint**.
4. Kết nối tới Repository của bạn. Render sẽ tự động đọc cấu hình từ file `render.yaml` trong project.
5. Ở mục cấu hình biến môi trường trên Render, hệ thống sẽ yêu cầu bạn điền 2 biến bí mật:
   - `BOT_TOKEN`: Token bot của bạn.
   - `ADMIN_IDS`: Danh sách ID Telegram Admin được phép dùng bot.
6. Bấm **Apply**. Render sẽ tự động build image, mount ổ đĩa `sqlite-db-storage` 1GB, và khởi chạy Worker bot 24/7.

---

## 📝 Danh Sách Các Lệnh Tương Tác Trên Telegram

- `/start` - Ghi nhận tài khoản admin và hiển thị menu hướng dẫn.
- `/help` - Xem hướng dẫn chi tiết cú pháp các lệnh.
- `/add <UID> <Tên> [Ghi_Chú] [Giá]` - Thêm tài khoản cần theo dõi (Ví dụ: `/add 1000123 Acc_Moi Ghi_chu_1 150000`).
- `/list` - Liệt kê danh sách tài khoản theo dõi với giao diện phân trang nút bấm.
- `/info <UID>` - Xem thông tin chi tiết trạng thái, giá trị, ghi chú, lần check cuối của tài khoản.
- `/edit <UID> <Tên_Mới> [Ghi_Chú_Mới] [Giá_Mới]` - Sửa thông tin tài khoản (Điền `-` nếu giữ nguyên trường cũ).
- `/delete <UID>` - Yêu cầu xác nhận ngừng theo dõi tài khoản.
- `/check` - Yêu cầu hệ thống quét kiểm tra trạng thái tất cả tài khoản ngay lập tức.

---

## ⚠️ Khắc Phục Sự Cố (Troubleshooting)

1. **Lỗi `Database is locked`**: 
   *Khắc phục:* Hệ thống đã được bật chế độ `WAL (Write-Ahead Logging)` giúp đọc ghi song song, tuy nhiên nếu gặp phải lỗi này khi chạy local, hãy đảm bảo bạn không mở file `db.sqlite` bằng một tool viết dữ liệu khác (như DB Browser for SQLite ở chế độ Edit chưa commit).
2. **Trạng thái tài khoản trả về `UNKNOWN`**:
   *Giải thích:* Khi Facebook chặn hoặc rate limit IP của server, bot không thể đọc được thông tin profile công khai của UID đó. Bot sẽ đánh dấu là `UNKNOWN`.
   *Khắc phục:* Hệ thống tự động phục hồi trong chu kỳ quét tiếp theo hoặc bạn có thể sửa đổi cấu hình proxy trong `CheckService` nếu cần quét số lượng cực lớn.
