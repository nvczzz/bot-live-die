"""
Service: Check Facebook Status.

Triển khai ICheckService để xác định trạng thái Facebook UID.
Sử dụng httpx bất đồng bộ để gửi request kiểm tra và có cơ chế retry khi lỗi mạng.
"""
from __future__ import annotations

import logging
import httpx
import asyncio
import re
from urllib.parse import urlparse, parse_qs

from app.core.entities.account import AccountStatus
from app.core.interfaces.service import ICheckService
from app.core.exceptions import InvalidUidException

logger = logging.getLogger(__name__)


class CheckService(ICheckService):
    """
    Thực hiện kiểm tra trạng thái và phân giải Facebook UID.
    """

    def __init__(self, timeout: float = 8.0, retries: int = 2) -> None:
        """
        Args:
            timeout: Thời gian tối đa chờ phản hồi HTTP.
            retries: Số lần thử lại nếu gặp lỗi mạng.
        """
        self.timeout = timeout
        self.retries = retries
        self.user_agent = (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        self.uid_pattern = re.compile(r"^\d{5,20}$")

    async def resolve_to_uid(self, input_str: str) -> str:
        """
        Chuyển đổi link FB, username FB hoặc UID thành UID dạng số.
        """
        cleaned = input_str.strip()
        if not cleaned:
            raise InvalidUidException("Dữ liệu đầu vào trống.")

        # 1. Nếu đã là UID dạng số (từ 5 đến 20 số)
        if self.uid_pattern.match(cleaned):
            return cleaned

        # 2. Xử lý nếu là URL Facebook
        username = None
        target_url = None
        if "facebook.com" in cleaned or "fb.com" in cleaned or cleaned.startswith("http"):
            # Nếu URL có dạng profile.php?id=12345
            parsed_url = urlparse(cleaned)
            query_params = parse_qs(parsed_url.query)
            if "id" in query_params:
                potential_id = query_params["id"][0]
                if self.uid_pattern.match(potential_id):
                    return potential_id

            # Kiểm tra xem có chứa dạng /people/Ten-Người/1000123...
            people_match = re.search(r"/people/[^/]+/(\d+)", cleaned)
            if people_match:
                return people_match.group(1)

            # Kiểm tra dạng /groups/12345 hoặc /pages/12345
            special_match = re.search(r"/(groups|pages|profile)/(\d+)", cleaned)
            if special_match:
                return special_match.group(2)

            # Lấy segment cuối cùng của đường dẫn làm username (ví dụ: facebook.com/nhat.kem.1234)
            path_segments = [seg for seg in parsed_url.path.split("/") if seg]
            if path_segments:
                # Bỏ qua các segment hệ thống của FB
                ignored_segments = {"profile.php", "groups", "pages", "people", "photo.php", "photo", "permalink.php"}
                for segment in path_segments:
                    if segment not in ignored_segments:
                        username = segment
                        break
            target_url = cleaned
        else:
            # Nếu là username trực tiếp (ví dụ: nhat.kem.1234)
            username = cleaned
            target_url = f"https://www.facebook.com/{username}"

        if not username and not target_url:
            raise InvalidUidException(
                f"Không thể phân tích Link/Username từ đầu vào: '{input_str}'. "
                "Vui lòng kiểm tra lại định dạng."
            )

        logger.info(f"Đang phân giải link '{target_url}' sang UID số qua lookup-id.com...")

        # --- PHƯƠNG PHÁP 1: Tra cứu qua lookup-id.com ---
        try:
            lookup_url = "https://lookup-id.com/"
            headers = {
                "User-Agent": self.user_agent,
                "Origin": "https://lookup-id.com",
                "Referer": "https://lookup-id.com/",
            }
            async with httpx.AsyncClient(follow_redirects=True, timeout=self.timeout) as client:
                data = {
                    "fburl": target_url,
                    "check": "Lookup"
                }
                response = await client.post(lookup_url, data=data)
                if response.status_code == 200:
                    html_content = response.text
                    # Tìm span id="code"
                    code_match = re.search(r'id=["\']code["\']\s*>(\d+)</', html_content)
                    if code_match:
                        found_uid = code_match.group(1)
                        if self.uid_pattern.match(found_uid):
                            logger.info(f"Phân giải qua lookup-id.com thành công: '{target_url}' -> UID '{found_uid}'")
                            return found_uid
        except Exception as e:
            logger.warning(f"Lỗi khi tra cứu qua lookup-id.com: {str(e)}. Sẽ chuyển sang phương pháp dự phòng.")

        # --- PHƯƠNG PHÁP 2 (DỰ PHÒNG): Cào HTML trực tiếp từ facebook.com ---
        if not username:
            raise InvalidUidException(
                f"Không thể phân tích username từ đầu vào: '{input_str}'. "
                "Vui lòng kiểm tra lại định dạng link/username."
            )
        logger.info(f"Đang chạy phương pháp dự phòng: Cào HTML trực tiếp cho username '{username}'...")
        url = f"https://www.facebook.com/{username}"
        headers = {
            "User-Agent": self.user_agent,
            "Accept-Language": "en-US,en;q=0.9",
        }

        try:
            async with httpx.AsyncClient(follow_redirects=True, timeout=self.timeout) as client:
                response = await client.get(url, headers=headers)
                
                # Quét HTML content
                html_content = response.text

                # Các mẫu regex tìm UID phổ biến trong HTML Facebook
                uid_patterns = [
                    r"fb://profile/(\d+)",
                    r"fb://page/(\d+)",
                    r"fb://group/(\d+)",
                    r"\"entity_id\":\"(\d+)\"",
                    r"\"target_id\":\"(\d+)\"",
                    r"\"delegate\":\"(\d+)\"",
                    r"\"userID\":\"(\d+)\"",
                    r"\"userID\":\s*(\d+)",
                    r"&quot;entity_id&quot;:&quot;(\d+)&quot;",
                    r"&quot;target_id&quot;:&quot;(\d+)&quot;",
                    r"pageID=(\d+)",
                    r"owner_id=(\d+)",
                    r"profile_id=(\d+)",
                    r"container_id=(\d+)"
                ]

                for pattern in uid_patterns:
                    match = re.search(pattern, html_content)
                    if match:
                        found_uid = match.group(1)
                        if self.uid_pattern.match(found_uid):
                            logger.info(f"Phân giải qua facebook.com (dự phòng) thành công: username '{username}' -> UID '{found_uid}'")
                            return found_uid

                # Nếu cả 2 phương pháp đều không tìm thấy UID
                raise InvalidUidException(
                    f"Không tìm thấy ID số tương ứng với Username/Link '{input_str}'. "
                    "Vui lòng kiểm tra lại sự tồn tại hoặc chế độ công khai của tài khoản."
                )

        except (httpx.ConnectError, httpx.TimeoutException) as e:
            logger.error(f"Lỗi kết nối khi phân giải username {username}: {str(e)}")
            raise InvalidUidException(f"Lỗi kết nối mạng khi đang tìm UID của {username}. Vui lòng thử lại.")
        except InvalidUidException:
            raise
        except Exception as e:
            logger.error(f"Lỗi không xác định khi phân giải username {username}: {str(e)}", exc_info=True)
            raise InvalidUidException(f"Đã xảy ra lỗi không xác định khi tìm UID cho {username}.")

    async def check_status(self, uid: str) -> AccountStatus:
        """
        Kiểm tra trạng thái Facebook UID bằng cách phân tích profile page công khai.
        """
        url = f"https://www.facebook.com/profile.php?id={uid}"
        headers = {
            "User-Agent": self.user_agent,
            "Accept-Language": "en-US,en;q=0.9",
        }

        # Tránh spam FB liên tục
        await asyncio.sleep(0.5)

        for attempt in range(self.retries + 1):
            try:
                async with httpx.AsyncClient(follow_redirects=True, timeout=self.timeout) as client:
                    response = await client.get(url, headers=headers)
                    
                    if response.status_code == 404:
                        logger.warning(f"Facebook trả về 404 cho UID {uid}. Account có thể đã bị xóa/khóa.")
                        return AccountStatus.DISABLED

                    html_content = response.text
                    
                    # Một số keyword báo hiệu tài khoản không tồn tại hoặc bị checkpoint / khóa
                    disabled_keywords = [
                        "This content isn't available right now",
                        "Trang này không hiển thị",
                        "Liên kết có thể bị hỏng",
                        "The link you followed may be broken",
                        "nội dung này hiện không khả dụng",
                        "Hoặc trang đã bị gỡ"
                    ]

                    checkpoint_keywords = [
                        "nhập mã bảo mật",
                        "checkpoint",
                        "chúng tôi đã phát hiện hoạt động bất thường",
                        "confirm your identity",
                        "xác minh danh tính"
                    ]

                    # Phân tích nội dung phản hồi và URL chuyển hướng
                    final_url = str(response.url).lower()
                    if "checkpoint" in final_url:
                        logger.warning(f"Facebook chuyển hướng đến trang checkpoint cho UID {uid}.")
                        return AccountStatus.CHECKPOINT

                    if "login" in final_url or "login.php" in final_url:
                        logger.warning(f"Facebook yêu cầu đăng nhập / chặn IP (login wall) khi check UID {uid}. Trạng thái: UNKNOWN.")
                        return AccountStatus.UNKNOWN

                    if any(keyword.lower() in html_content.lower() for keyword in disabled_keywords):
                        return AccountStatus.DISABLED
                    
                    if any(keyword.lower() in html_content.lower() for keyword in checkpoint_keywords):
                        return AccountStatus.CHECKPOINT

                    # Nếu phản hồi 200 và không chứa dấu hiệu lỗi hay login wall, coi như đang hoạt động
                    if response.status_code == 200:
                        return AccountStatus.ACTIVE
                    
                    return AccountStatus.UNKNOWN

            except (httpx.ConnectError, httpx.TimeoutException) as e:
                logger.warning(f"Lỗi kết nối khi check UID {uid} (Lần thử {attempt + 1}/{self.retries + 1}): {str(e)}")
                if attempt < self.retries:
                    # Chờ một lúc trước khi retry (Exponential backoff)
                    await asyncio.sleep(1.5 * (attempt + 1))
                    continue
                # Hết lượt retry
                return AccountStatus.UNKNOWN
            except Exception as e:
                logger.error(f"Lỗi không xác định khi check trạng thái UID {uid}: {str(e)}", exc_info=True)
                return AccountStatus.UNKNOWN

        return AccountStatus.UNKNOWN

    async def fetch_profile_info(self, uid: str) -> dict:
        """
        Lấy tên thật và URL ảnh đại diện Facebook từ UID.
        Trả về dict: {'fb_name': str | None, 'avatar_url': str | None}
        """
        result = {"fb_name": None, "avatar_url": None}
        url = f"https://www.facebook.com/profile.php?id={uid}"
        headers = {
            "User-Agent": self.user_agent,
            "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8,en;q=0.7",
        }

        try:
            async with httpx.AsyncClient(follow_redirects=True, timeout=self.timeout) as client:
                response = await client.get(url, headers=headers)
                if response.status_code == 200:
                    html = response.text

                    # --- Lấy tên ---
                    name_patterns = [
                        r'<meta property="og:title" content="([^"]+)"',
                        r'"name":"([^"]{2,80})"',
                        r'<title>([^<]+)</title>',
                    ]
                    for pattern in name_patterns:
                        m = re.search(pattern, html)
                        if m:
                            name = m.group(1).strip()
                            if name and name.lower() not in ("facebook", "log into facebook", "error", ""):
                                result["fb_name"] = name
                                break

                    # --- Lấy avatar via graph.facebook.com (không cần auth cho ảnh công khai) ---
                    result["avatar_url"] = f"https://graph.facebook.com/{uid}/picture?type=large&width=500&height=500"

                    logger.info(f"Đã lấy profile UID {uid}: name='{result['fb_name']}'")

        except Exception as e:
            logger.warning(f"Không thể lấy thông tin profile cho UID {uid}: {str(e)}")
            # Vẫn trả về avatar url dù không lấy được tên
            result["avatar_url"] = f"https://graph.facebook.com/{uid}/picture?type=large&width=500&height=500"

        return result
