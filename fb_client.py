"""Meta Graph API v27.0 client for managing a Facebook Page.

Supports:
- Page info & connection verification (auto-detects Page ID from Page Access Token)
- Text & link posts, drafts, native scheduling, editing, deleting
- Single photo & multi-photo album/carousel posts (local file or public URL)
- Regular videos (direct upload <= 20 MB, chunked resumable upload > 20 MB, or URL) + custom thumbnail
- Facebook Reels (3-phase video_reels + rupload.facebook.com OAuth flow, local file or URL, publish/draft/schedule)
- Photo & Video Stories
- Comments listing, reply, hide/unhide, delete
- 2026-compliant Page & Post insights (avoids deprecated impression/fan metrics)

Security:
- Sends the token exclusively via HTTP Authorization headers (never URL query strings or bodies).
- Uses Bearer on graph.facebook.com / graph-video.facebook.com and OAuth on rupload.facebook.com.
- Redacts the token from all error messages.
"""

from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import requests

DEFAULT_GRAPH_VERSION = "v27.0"
GRAPH_HOST = "https://graph.facebook.com"
GRAPH_VIDEO_HOST = "https://graph-video.facebook.com"
RUPLOAD_HOST = "https://rupload.facebook.com"
ALLOWED_RUPLOAD_HOSTS = {"rupload.facebook.com"}

DIRECT_VIDEO_THRESHOLD_BYTES = 20 * 1024 * 1024  # 20 MB
MIN_SCHEDULE_MINUTES = 10
MAX_POST_SCHEDULE_DAYS = 75
MAX_REEL_SCHEDULE_DAYS = 29
MAX_PHOTOS_PER_POST = 10

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".tiff"}
VIDEO_EXTENSIONS = {".mp4", ".mov", ".m4v", ".avi", ".mkv", ".webm", ".wmv"}

REEL_STATES = {"PUBLISHED", "DRAFT", "SCHEDULED"}

ERROR_HINTS: dict[int, str] = {
    190: "Access Token منتهي أو غير صالح — ولّد Page Access Token دائم جديد وخزّنه بأمان.",
    10: "الصلاحية ناقصة في التطبيق/التوكن — تأكد من pages_show_list وpages_read_engagement وpages_manage_posts.",
    200: "الصلاحية ناقصة — تأكد من وجود صلاحية pages_manage_posts (وpages_manage_engagement للتعليقات وread_insights للإحصائيات).",
    368: "الحساب/الصفحة مقيّد مؤقتًا بسبب سياسات ميتا أو معدل النشر — أوقف المحاولات لفترة.",
    100: "بارامتر غير صالح أو حقل غير مدعوم — راجع تفاصيل الخطأ.",
    6000: "مشكلة في رفع أو معالجة الفيديو — تأكد من صيغة MP4 وأبعاد الفيديو ومواصفات الريل.",
}


def redact_secrets(text: str, token: str | None) -> str:
    """Replace any occurrence of the access token in text."""
    if not token:
        return text
    return text.replace(token, "[REDACTED]")


def validate_public_url(url: str, *, forbid_fbcdn: bool = False) -> str:
    """Validate an http(s) URL before sending it to Meta."""
    cleaned = url.strip()
    parsed = urlparse(cleaned)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError(f"الرابط غير صالح (لازم يبدأ بـ http:// أو https://): {cleaned}")
    host = (parsed.hostname or "").lower()
    if forbid_fbcdn and (host.endswith("fbcdn.net") or host == "fbcdn.net"):
        raise ValueError("فيسبوك بيرفض روابط fbcdn.net في رفع الريلز والفيديو — استخدم رابط استضافة خارجي أو ملف محلي.")
    return cleaned


def validate_local_file(
    file_path: str,
    *,
    allowed_exts: set[str] | None = None,
) -> Path:
    """Validate that a local media file exists, is a regular file, and is non-empty."""
    path = Path(file_path).expanduser().resolve()
    if not path.exists():
        raise FileNotFoundError(f"الملف غير موجود: {path}")
    if not path.is_file():
        raise ValueError(f"المسار ليس ملفًا: {path}")
    size = path.stat().st_size
    if size <= 0:
        raise ValueError(f"الملف فارغ (0 bytes): {path}")
    if allowed_exts and path.suffix.lower() not in allowed_exts:
        raise ValueError(
            f"امتداد الملف غير مدعوم ({path.suffix}). الامتدادات المدعومة: {', '.join(sorted(allowed_exts))}"
        )
    return path


def is_url(source: str) -> bool:
    """Return True if source looks like an http(s) URL."""
    return source.strip().lower().startswith(("http://", "https://"))


def parse_schedule_time(
    value: int | float | str | None,
    *,
    max_days: int = MAX_POST_SCHEDULE_DAYS,
    now_ts: float | None = None,
) -> int | None:
    """Parse and validate a scheduled_publish_time (Unix seconds or timezone-aware ISO-8601)."""
    if value is None or value == "":
        return None

    ts: int
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        ts = int(value)
    elif isinstance(value, str):
        raw = value.strip()
        if raw.isdigit():
            ts = int(raw)
        else:
            iso = raw[:-1] + "+00:00" if raw.endswith("Z") else raw
            try:
                dt = datetime.fromisoformat(iso)
            except ValueError as exc:
                raise ValueError(
                    f"صيغة وقت الجدولة غير صالحة: {raw}. استخدم ISO-8601 مثل 2027-01-02T18:00:00+02:00 أو Unix timestamp."
                ) from exc
            if dt.tzinfo is None:
                raise ValueError(
                    "وقت الجدولة لازم يحتوي على المنطقة الزمنية (مثال: +02:00 لتوقيت القاهرة أو Z للـ UTC)."
                )
            ts = int(dt.astimezone(timezone.utc).timestamp())
    else:
        raise ValueError(f"نوع وقت الجدولة غير مدعوم: {type(value).__name__}")

    current = time.time() if now_ts is None else now_ts
    min_ts = int(current + MIN_SCHEDULE_MINUTES * 60)
    max_ts = int(current + max_days * 86400)
    if ts < min_ts:
        raise ValueError(
            f"وقت الجدولة لازم يكون بعد {MIN_SCHEDULE_MINUTES} دقائق على الأقل من الآن."
        )
    if ts > max_ts:
        raise ValueError(
            f"وقت الجدولة يتعدى الحد الأقصى ({max_days} يومًا من الآن)."
        )
    return ts


def _bool_str(val: bool) -> str:
    return "true" if val else "false"


def _guess_mime(path: Path, default: str) -> str:
    ext = path.suffix.lower()
    mapping = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".gif": "image/gif",
        ".webp": "image/webp",
        ".bmp": "image/bmp",
        ".tiff": "image/tiff",
        ".mp4": "video/mp4",
        ".mov": "video/quicktime",
        ".m4v": "video/x-m4v",
        ".avi": "video/x-msvideo",
        ".mkv": "video/x-matroska",
        ".webm": "video/webm",
        ".wmv": "video/x-ms-wmv",
    }
    return mapping.get(ext, default)


class FacebookAPIError(RuntimeError):
    """Structured exception for Meta Graph API failures with secret redaction."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        code: int | None = None,
        error_subcode: int | None = None,
        fbtrace_id: str | None = None,
        hint: str | None = None,
    ) -> None:
        self.status_code = status_code
        self.code = code
        self.error_subcode = error_subcode
        self.fbtrace_id = fbtrace_id
        self.hint = hint
        parts = [message]
        meta_bits = []
        if status_code is not None:
            meta_bits.append(f"HTTP {status_code}")
        if code is not None:
            meta_bits.append(f"code={code}")
        if error_subcode is not None:
            meta_bits.append(f"subcode={error_subcode}")
        if fbtrace_id:
            meta_bits.append(f"fbtrace_id={fbtrace_id}")
        if meta_bits:
            parts.append(f"({', '.join(meta_bits)})")
        if hint:
            parts.append(f"— {hint}")
        super().__init__(" ".join(parts))

    def to_dict(self) -> dict[str, Any]:
        return {
            "error": str(self),
            "status_code": self.status_code,
            "code": self.code,
            "error_subcode": self.error_subcode,
            "fbtrace_id": self.fbtrace_id,
            "hint": self.hint,
        }


CONFIG_PATH = Path(__file__).resolve().parent / "page_config.json"


def _load_page_config() -> dict[str, Any]:
    if not CONFIG_PATH.exists():
        return {}
    try:
        data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


class FacebookPageClient:
    """High-level client for Facebook Page (and linked Instagram Business) publishing, moderation, and insights."""

    def __init__(
        self,
        *,
        access_token: str | None = None,
        page_id: str | None = None,
        instagram_account_id: str | None = None,
        graph_version: str | None = None,
        timeout: int = 60,
        upload_timeout: int = 300,
        session: requests.Session | None = None,
    ) -> None:
        cfg = _load_page_config()
        token = (
            access_token
            if access_token is not None
            else (
                os.environ.get("FACEBOOK_PAGE_ACCESS_TOKEN")
                or os.environ.get("FACEBOOK_ACCESS_TOKEN")
            )
        )
        if not token or not token.strip():
            raise ValueError(
                "مفيش FACEBOOK_PAGE_ACCESS_TOKEN مضبوط. "
                "احفظ الـ Page Access Token بأمان عبر بطاقة الاعتماد (credential card) أو متغير البيئة."
            )
        self.access_token = token.strip()
        raw_page_id = (
            page_id
            if page_id is not None
            else (os.environ.get("FACEBOOK_PAGE_ID") or cfg.get("page_id"))
        )
        self.page_id = str(raw_page_id).strip() if raw_page_id and str(raw_page_id).strip() else None
        raw_ig_id = (
            instagram_account_id
            if instagram_account_id is not None
            else (os.environ.get("INSTAGRAM_ACCOUNT_ID") or cfg.get("instagram_account_id"))
        )
        self.instagram_account_id = (
            str(raw_ig_id).strip() if raw_ig_id and str(raw_ig_id).strip() else None
        )
        self.graph_version = (
            graph_version
            or os.environ.get("FACEBOOK_GRAPH_VERSION")
            or cfg.get("graph_version")
            or DEFAULT_GRAPH_VERSION
        ).strip()
        self.timeout = timeout
        self.upload_timeout = upload_timeout
        self.session = session or requests.Session()

    def _headers(self, auth_scheme: str = "Bearer", extra: dict[str, str] | None = None) -> dict[str, str]:
        headers = {"Authorization": f"{auth_scheme} {self.access_token}"}
        if extra:
            headers.update(extra)
        return headers

    def _graph_url(self, path: str, *, video_host: bool = False) -> str:
        host = GRAPH_VIDEO_HOST if video_host else GRAPH_HOST
        clean = path.lstrip("/")
        return f"{host}/{self.graph_version}/{clean}"

    def _rupload_url(self, video_id: str, candidate: str | None = None) -> str:
        if candidate:
            parsed = urlparse(candidate)
            if parsed.scheme == "https" and (parsed.hostname or "").lower() in ALLOWED_RUPLOAD_HOSTS:
                return candidate
        return f"{RUPLOAD_HOST}/video-upload/{self.graph_version}/{video_id}"

    def _raise_api_error(self, response: requests.Response, payload: Any) -> None:
        code: int | None = None
        subcode: int | None = None
        fbtrace_id: str | None = None
        msg = f"فشل طلب Meta Graph API (HTTP {response.status_code})"
        if isinstance(payload, dict) and isinstance(payload.get("error"), dict):
            err = payload["error"]
            msg = str(err.get("message") or msg)
            code = err.get("code") if isinstance(err.get("code"), int) else None
            subcode = err.get("error_subcode") if isinstance(err.get("error_subcode"), int) else None
            fbtrace_id = err.get("fbtrace_id")
            if err.get("error_user_msg"):
                msg = f"{msg} | {err['error_user_msg']}"
        elif isinstance(payload, str) and payload.strip():
            msg = payload.strip()[:400]

        safe_msg = redact_secrets(msg, self.access_token)
        hint = ERROR_HINTS.get(code) if code is not None else None
        raise FacebookAPIError(
            safe_msg,
            status_code=response.status_code,
            code=code,
            error_subcode=subcode,
            fbtrace_id=fbtrace_id,
            hint=hint,
        )

    def _request(
        self,
        method: str,
        url: str,
        *,
        auth_scheme: str = "Bearer",
        headers: dict[str, str] | None = None,
        params: dict[str, Any] | None = None,
        data: Any = None,
        json_body: dict[str, Any] | None = None,
        files: Any = None,
        timeout: int | None = None,
        retry_get: bool = True,
    ) -> dict[str, Any]:
        req_headers = self._headers(auth_scheme=auth_scheme, extra=headers)
        req_timeout = timeout if timeout is not None else self.timeout
        attempts = 3 if (method.upper() == "GET" and retry_get) else 1

        last_exc: Exception | None = None
        for attempt in range(1, attempts + 1):
            try:
                response = self.session.request(
                    method=method.upper(),
                    url=url,
                    headers=req_headers,
                    params=params,
                    data=data,
                    json=json_body,
                    files=files,
                    timeout=req_timeout,
                    allow_redirects=False,
                )
            except requests.RequestException as exc:
                last_exc = exc
                if attempt < attempts:
                    time.sleep(0.5 * (2 ** (attempt - 1)))
                    continue
                raise FacebookAPIError(
                    redact_secrets(f"تعذر الاتصال بفيسبوك: {exc}", self.access_token)
                ) from exc

            if (
                method.upper() == "GET"
                and attempt < attempts
                and response.status_code in {429, 500, 502, 503, 504}
            ):
                time.sleep(0.5 * (2 ** (attempt - 1)))
                continue

            if response.status_code in {301, 302, 303, 307, 308}:
                raise FacebookAPIError(
                    "رفضنا متابعة Redirect حفاظًا على أمان التوكن.",
                    status_code=response.status_code,
                )

            payload: Any
            try:
                payload = response.json()
            except ValueError:
                payload = response.text

            if response.status_code >= 400 or (isinstance(payload, dict) and "error" in payload):
                self._raise_api_error(response, payload)

            if isinstance(payload, dict):
                return payload
            return {"raw": redact_secrets(str(payload), self.access_token)}

        raise FacebookAPIError(redact_secrets(f"فشل الطلب: {last_exc}", self.access_token))

    # ------------------------------------------------------------------
    # Page & Connection
    # ------------------------------------------------------------------

    def resolve_page_id(self) -> str:
        """Return configured page_id or auto-discover it via GET /me (for Page Access Tokens)."""
        if self.page_id:
            return self.page_id
        me = self._request("GET", self._graph_url("me"), params={"fields": "id,name"})
        detected = me.get("id")
        if not detected:
            raise FacebookAPIError("لم نتمكن من تحديد Page ID تلقائيًا. اضبط FACEBOOK_PAGE_ID.")
        self.page_id = str(detected)
        return self.page_id

    def get_page_info(self) -> dict[str, Any]:
        """Verify connection and return basic details for the target Facebook Page."""
        pid = self.resolve_page_id()
        return self._request(
            "GET",
            self._graph_url(pid),
            params={
                "fields": "id,name,about,category,followers_count,fan_count,link,website,verification_status"
            },
        )

    def list_managed_pages(self) -> dict[str, Any]:
        """List Pages accessible to a User token (strips all access_token fields from output)."""
        res = self._request(
            "GET",
            self._graph_url("me/accounts"),
            params={"fields": "id,name,category,tasks,fan_count,followers_count,link"},
        )
        safe_pages = []
        for item in res.get("data", []):
            safe_pages.append({k: v for k, v in item.items() if k != "access_token"})
        return {"pages": safe_pages, "count": len(safe_pages)}

    # ------------------------------------------------------------------
    # Text & Link Posts / Scheduling / Drafts
    # ------------------------------------------------------------------

    def create_post(
        self,
        message: str,
        *,
        link: str | None = None,
        published: bool = True,
        scheduled_publish_time: int | float | str | None = None,
    ) -> dict[str, Any]:
        """Create a text/link post on the Page (immediate, draft, or scheduled)."""
        if not message or not message.strip():
            raise ValueError("نص البوست (message) مطلوب.")
        sched_ts = parse_schedule_time(scheduled_publish_time, max_days=MAX_POST_SCHEDULE_DAYS)
        effective_published = False if sched_ts is not None else bool(published)

        data: dict[str, Any] = {
            "message": message,
            "published": _bool_str(effective_published),
        }
        if link:
            data["link"] = validate_public_url(link)
        if sched_ts is not None:
            data["scheduled_publish_time"] = str(sched_ts)
            data["unpublished_content_type"] = "SCHEDULED"
        elif not effective_published:
            data["unpublished_content_type"] = "DRAFT"

        pid = self.resolve_page_id()
        res = self._request("POST", self._graph_url(f"{pid}/feed"), data=data)
        return {
            **res,
            "mode": "scheduled" if sched_ts is not None else ("published" if effective_published else "draft"),
            "scheduled_publish_time": sched_ts,
        }

    def update_post(self, post_id: str, message: str) -> dict[str, Any]:
        """Update the text of an existing post created by this app."""
        if not post_id.strip() or not message.strip():
            raise ValueError("post_id و message مطلوبان.")
        return self._request("POST", self._graph_url(post_id.strip()), data={"message": message})

    def publish_draft(self, post_id: str) -> dict[str, Any]:
        """Publish an existing draft or scheduled post immediately."""
        if not post_id.strip():
            raise ValueError("post_id مطلوب.")
        return self._request("POST", self._graph_url(post_id.strip()), data={"is_published": "true"})

    def delete_post(self, post_id: str) -> dict[str, Any]:
        """Permanently delete a post by ID."""
        if not post_id.strip():
            raise ValueError("post_id مطلوب.")
        return self._request("DELETE", self._graph_url(post_id.strip()))

    def list_posts(self, limit: int = 20) -> dict[str, Any]:
        """List recent published posts on the Page."""
        pid = self.resolve_page_id()
        bounded = max(1, min(int(limit), 100))
        return self._request(
            "GET",
            self._graph_url(f"{pid}/published_posts"),
            params={
                "limit": bounded,
                "fields": "id,message,created_time,permalink_url,shares,reactions.summary(total_count),comments.summary(total_count)",
            },
        )

    def list_scheduled_posts(self, limit: int = 20) -> dict[str, Any]:
        """List scheduled and draft unpublished posts on the Page."""
        pid = self.resolve_page_id()
        bounded = max(1, min(int(limit), 100))
        return self._request(
            "GET",
            self._graph_url(f"{pid}/scheduled_posts"),
            params={
                "limit": bounded,
                "fields": "id,message,created_time,scheduled_publish_time,permalink_url,is_published",
            },
        )

    # ------------------------------------------------------------------
    # Photo Posts (Single & Multi-Photo Carousel) + Photo Stories
    # ------------------------------------------------------------------

    def _upload_photo(
        self,
        source: str,
        *,
        caption: str | None = None,
        published: bool = True,
        scheduled_publish_time: int | None = None,
    ) -> dict[str, Any]:
        pid = self.resolve_page_id()
        data: dict[str, Any] = {"published": _bool_str(published)}
        if caption:
            data["caption"] = caption
        if scheduled_publish_time is not None:
            data["scheduled_publish_time"] = str(scheduled_publish_time)
            data["unpublished_content_type"] = "SCHEDULED"

        if is_url(source):
            data["url"] = validate_public_url(source)
            return self._request(
                "POST",
                self._graph_url(f"{pid}/photos"),
                data=data,
                timeout=self.upload_timeout,
            )

        path = validate_local_file(source, allowed_exts=IMAGE_EXTENSIONS)
        mime = _guess_mime(path, "image/jpeg")
        with path.open("rb") as fh:
            return self._request(
                "POST",
                self._graph_url(f"{pid}/photos"),
                data=data,
                files={"source": (path.name, fh, mime)},
                timeout=self.upload_timeout,
            )

    def create_photo_post(
        self,
        images: list[str],
        *,
        caption: str | None = None,
        published: bool = True,
        scheduled_publish_time: int | float | str | None = None,
    ) -> dict[str, Any]:
        """Publish or schedule a single photo or multi-photo post (1..10 images)."""
        cleaned = [item.strip() for item in images if item and item.strip()]
        if not cleaned:
            raise ValueError("لازم تمرر صورة واحدة على الأقل (ملف محلي أو رابط عام).")
        if len(cleaned) > MAX_PHOTOS_PER_POST:
            raise ValueError(f"الحد الأقصى هو {MAX_PHOTOS_PER_POST} صور في البوست الواحد.")

        sched_ts = parse_schedule_time(scheduled_publish_time, max_days=MAX_POST_SCHEDULE_DAYS)
        effective_published = False if sched_ts is not None else bool(published)

        # Validate all sources before uploading anything.
        for src in cleaned:
            if is_url(src):
                validate_public_url(src)
            else:
                validate_local_file(src, allowed_exts=IMAGE_EXTENSIONS)

        if len(cleaned) == 1:
            res = self._upload_photo(
                cleaned[0],
                caption=caption,
                published=effective_published,
                scheduled_publish_time=sched_ts,
            )
            return {
                **res,
                "mode": "scheduled" if sched_ts is not None else ("published" if effective_published else "draft"),
                "photo_count": 1,
                "scheduled_publish_time": sched_ts,
            }

        uploaded_ids: list[str] = []
        for idx, src in enumerate(cleaned, start=1):
            try:
                up = self._upload_photo(src, published=False)
            except Exception as exc:
                raise RuntimeError(
                    f"فشل رفع الصورة رقم {idx} ({src}). الصور اللي اترفعت قبل كده: {uploaded_ids}. الخطأ: {exc}"
                ) from exc
            photo_id = up.get("id")
            if not photo_id:
                raise FacebookAPIError(f"لم يرجع ID للصورة رقم {idx}.")
            uploaded_ids.append(str(photo_id))

        pid = self.resolve_page_id()
        feed_data: dict[str, Any] = {
            "published": _bool_str(effective_published),
            "attached_media": json.dumps([{"media_fbid": mid} for mid in uploaded_ids]),
        }
        if caption:
            feed_data["message"] = caption
        if sched_ts is not None:
            feed_data["scheduled_publish_time"] = str(sched_ts)
            feed_data["unpublished_content_type"] = "SCHEDULED"
        elif not effective_published:
            feed_data["unpublished_content_type"] = "DRAFT"

        res = self._request("POST", self._graph_url(f"{pid}/feed"), data=feed_data)
        return {
            **res,
            "attached_photo_ids": uploaded_ids,
            "photo_count": len(uploaded_ids),
            "mode": "scheduled" if sched_ts is not None else ("published" if effective_published else "draft"),
            "scheduled_publish_time": sched_ts,
        }

    def create_photo_story(self, image_source: str) -> dict[str, Any]:
        """Publish a photo to the Page Story."""
        src = image_source.strip()
        if is_url(src):
            validate_public_url(src)
        else:
            validate_local_file(src, allowed_exts=IMAGE_EXTENSIONS)

        up = self._upload_photo(src, published=False)
        photo_id = up.get("id")
        if not photo_id:
            raise FacebookAPIError("لم يرجع photo_id من رفع صورة الاستوري.")
        pid = self.resolve_page_id()
        res = self._request(
            "POST",
            self._graph_url(f"{pid}/photo_stories"),
            data={"photo_id": str(photo_id)},
        )
        return {**res, "photo_id": str(photo_id)}

    # ------------------------------------------------------------------
    # Regular Videos (Direct <= 20 MB, Resumable Chunked > 20 MB, or URL)
    # ------------------------------------------------------------------

    def upload_video(
        self,
        *,
        file_path: str | None = None,
        file_url: str | None = None,
        title: str | None = None,
        description: str | None = None,
        published: bool = True,
        scheduled_publish_time: int | float | str | None = None,
        thumbnail_path: str | None = None,
        chunk_retries: int = 3,
    ) -> dict[str, Any]:
        """Upload a regular video (any aspect ratio/duration) to the Page."""
        if bool(file_path) == bool(file_url):
            raise ValueError("مرّر واحد فقط: file_path (ملف محلي) أو file_url (رابط فيديو عام).")

        sched_ts = parse_schedule_time(scheduled_publish_time, max_days=MAX_POST_SCHEDULE_DAYS)
        effective_published = False if sched_ts is not None else bool(published)
        if thumbnail_path:
            validate_local_file(thumbnail_path, allowed_exts=IMAGE_EXTENSIONS)

        pid = self.resolve_page_id()
        url = self._graph_url(f"{pid}/videos", video_host=True)

        metadata: dict[str, Any] = {"published": _bool_str(effective_published)}
        if title:
            metadata["title"] = title
        if description:
            metadata["description"] = description
        if sched_ts is not None:
            metadata["scheduled_publish_time"] = str(sched_ts)
            metadata["unpublished_content_type"] = "SCHEDULED"
        elif not effective_published:
            metadata["unpublished_content_type"] = "DRAFT"

        if file_url:
            clean_url = validate_public_url(file_url, forbid_fbcdn=True)
            res = self._request(
                "POST",
                url,
                data={**metadata, "file_url": clean_url},
                timeout=self.upload_timeout,
            )
            video_id = str(res.get("id") or "")
        else:
            path = validate_local_file(file_path or "", allowed_exts=VIDEO_EXTENSIONS)
            file_size = path.stat().st_size
            if file_size <= DIRECT_VIDEO_THRESHOLD_BYTES:
                mime = _guess_mime(path, "video/mp4")
                with path.open("rb") as fh:
                    res = self._request(
                        "POST",
                        url,
                        data=metadata,
                        files={"source": (path.name, fh, mime)},
                        timeout=self.upload_timeout,
                    )
                video_id = str(res.get("id") or "")
            else:
                res = self._upload_video_resumable(
                    url=url,
                    path=path,
                    file_size=file_size,
                    metadata=metadata,
                    chunk_retries=chunk_retries,
                )
                video_id = str(res.get("video_id") or res.get("id") or "")

        thumb_result: dict[str, Any] | None = None
        if thumbnail_path and video_id:
            thumb_result = self.set_video_thumbnail(video_id, thumbnail_path)

        return {
            **res,
            "video_id": video_id,
            "mode": "scheduled" if sched_ts is not None else ("published" if effective_published else "draft"),
            "scheduled_publish_time": sched_ts,
            "thumbnail_result": thumb_result,
        }

    def _upload_video_resumable(
        self,
        *,
        url: str,
        path: Path,
        file_size: int,
        metadata: dict[str, Any],
        chunk_retries: int,
    ) -> dict[str, Any]:
        # Phase 1: start
        start = self._request(
            "POST",
            url,
            data={"upload_phase": "start", "file_size": str(file_size)},
            timeout=self.timeout,
        )
        session_id = start.get("upload_session_id")
        video_id = start.get("video_id")
        start_offset = int(start.get("start_offset", 0))
        end_offset = int(start.get("end_offset", file_size))
        if not session_id:
            raise FacebookAPIError(f"فشل بدء جلسة رفع الفيديو (start): {start}")

        # Phase 2: transfer chunks
        mime = _guess_mime(path, "video/mp4")
        with path.open("rb") as fh:
            while start_offset < end_offset:
                chunk_len = end_offset - start_offset
                fh.seek(start_offset)
                chunk = fh.read(chunk_len)
                if not chunk:
                    raise RuntimeError("انتهى الملف بشكل غير متوقع أثناء الرفع المجزأ.")

                transfer: dict[str, Any] | None = None
                last_err: Exception | None = None
                for attempt in range(1, max(1, chunk_retries) + 1):
                    try:
                        transfer = self._request(
                            "POST",
                            url,
                            data={
                                "upload_phase": "transfer",
                                "upload_session_id": str(session_id),
                                "start_offset": str(start_offset),
                            },
                            files={"video_file_chunk": (path.name, chunk, mime)},
                            timeout=self.upload_timeout,
                        )
                        break
                    except FacebookAPIError as exc:
                        last_err = exc
                        if attempt < chunk_retries and (exc.status_code is None or exc.status_code >= 500 or exc.status_code == 429):
                            time.sleep(0.75 * (2 ** (attempt - 1)))
                            continue
                        raise
                if transfer is None:
                    raise RuntimeError(f"فشل رفع جزء الفيديو عند offset {start_offset}: {last_err}")
                next_start = int(transfer.get("start_offset", end_offset))
                next_end = int(transfer.get("end_offset", file_size))
                if next_start <= start_offset and next_start < next_end:
                    raise FacebookAPIError("لم يتقدم offset أثناء رفع الفيديو المجزأ.")
                start_offset, end_offset = next_start, next_end

        # Phase 3: finish
        finish = self._request(
            "POST",
            url,
            data={
                "upload_phase": "finish",
                "upload_session_id": str(session_id),
                **metadata,
            },
            timeout=self.upload_timeout,
        )
        return {**finish, "video_id": str(video_id or ""), "upload_session_id": str(session_id)}

    def set_video_thumbnail(self, video_id: str, thumbnail_path: str) -> dict[str, Any]:
        """Upload and select a custom thumbnail image for a video."""
        path = validate_local_file(thumbnail_path, allowed_exts=IMAGE_EXTENSIONS)
        mime = _guess_mime(path, "image/jpeg")
        with path.open("rb") as fh:
            return self._request(
                "POST",
                self._graph_url(f"{video_id}/thumbnails"),
                data={"is_preferred": "true"},
                files={"source": (path.name, fh, mime)},
                timeout=self.upload_timeout,
            )

    # ------------------------------------------------------------------
    # Reels (3-phase video_reels + rupload.facebook.com OAuth)
    # ------------------------------------------------------------------

    def upload_reel(
        self,
        *,
        file_path: str | None = None,
        file_url: str | None = None,
        description: str | None = None,
        title: str | None = None,
        video_state: str | None = None,
        scheduled_publish_time: int | float | str | None = None,
        share_to_feed: bool | None = None,
    ) -> dict[str, Any]:
        """Upload a Facebook Page Reel (9:16 recommended, 3-90s, MP4) via the 3-phase Reels API.

        Important Meta quirk: Phase 2 uploads to rupload.facebook.com with `Authorization: OAuth <token>`.
        """
        if bool(file_path) == bool(file_url):
            raise ValueError("مرّر واحد فقط: file_path (ملف محلي) أو file_url (رابط عام).")

        sched_ts = parse_schedule_time(scheduled_publish_time, max_days=MAX_REEL_SCHEDULE_DAYS)
        if video_state is None:
            state = "SCHEDULED" if sched_ts is not None else "PUBLISHED"
        else:
            state = video_state.strip().upper()
        if state not in REEL_STATES:
            raise ValueError(f"video_state غير صالح: {state}. المسموح: PUBLISHED أو DRAFT أو SCHEDULED.")
        if sched_ts is not None and state != "SCHEDULED":
            raise ValueError("لو حددت scheduled_publish_time لازم تكون video_state=SCHEDULED.")
        if state == "SCHEDULED" and sched_ts is None:
            raise ValueError("مع video_state=SCHEDULED لازم تحدد scheduled_publish_time (من 10 دقائق لـ 29 يومًا).")

        local_path: Path | None = None
        clean_url: str | None = None
        if file_url:
            clean_url = validate_public_url(file_url, forbid_fbcdn=True)
        else:
            local_path = validate_local_file(file_path or "", allowed_exts=VIDEO_EXTENSIONS)

        pid = self.resolve_page_id()
        edge_url = self._graph_url(f"{pid}/video_reels")

        # Phase 1: Start session
        start = self._request("POST", edge_url, data={"upload_phase": "start"})
        video_id = start.get("video_id")
        if not video_id:
            raise FacebookAPIError(f"فشل بدء جلسة رفع الريل (start): {start}")
        upload_url = self._rupload_url(str(video_id), start.get("upload_url"))

        # Phase 2: Upload bytes or remote file_url using OAuth scheme on rupload.facebook.com
        if clean_url is not None:
            upload_res = self._request(
                "POST",
                upload_url,
                auth_scheme="OAuth",
                headers={"file_url": clean_url},
                timeout=self.upload_timeout,
            )
        else:
            assert local_path is not None
            file_size = local_path.stat().st_size
            with local_path.open("rb") as fh:
                upload_res = self._request(
                    "POST",
                    upload_url,
                    auth_scheme="OAuth",
                    headers={
                        "offset": "0",
                        "file_size": str(file_size),
                        "Content-Type": "application/octet-stream",
                    },
                    data=fh,
                    timeout=self.upload_timeout,
                )

        # Phase 3: Finish / publish / draft / schedule
        finish_data: dict[str, Any] = {
            "upload_phase": "finish",
            "video_id": str(video_id),
            "video_state": state,
        }
        if description is not None:
            finish_data["description"] = description
        if title:
            finish_data["title"] = title
        if sched_ts is not None:
            finish_data["scheduled_publish_time"] = str(sched_ts)
        if share_to_feed is not None:
            finish_data["share_to_feed"] = _bool_str(share_to_feed)

        finish_res = self._request("POST", edge_url, data=finish_data)
        result: dict[str, Any] = {
            "video_id": str(video_id),
            "video_state": state,
            "scheduled_publish_time": sched_ts,
            "upload_result": upload_res,
            "finish_result": finish_res,
        }
        if state == "SCHEDULED":
            result["note"] = (
                "تمت جدولة الريل عبر API. يُنصح بفحص الحالة بـ video-status بعد موعد النشر "
                "(لوحة مطوري ميتا رصدت أحيانًا تأخر نشر الريلز المجدولة في أواخر ديسمبر 2026)."
            )
        return result

    def create_video_story(
        self,
        *,
        file_path: str | None = None,
        file_url: str | None = None,
    ) -> dict[str, Any]:
        """Publish a video Story to the Page (up to 60 seconds recommended)."""
        if bool(file_path) == bool(file_url):
            raise ValueError("مرّر واحد فقط: file_path أو file_url.")

        local_path: Path | None = None
        clean_url: str | None = None
        if file_url:
            clean_url = validate_public_url(file_url, forbid_fbcdn=True)
        else:
            local_path = validate_local_file(file_path or "", allowed_exts=VIDEO_EXTENSIONS)

        pid = self.resolve_page_id()
        edge_url = self._graph_url(f"{pid}/video_stories")

        start = self._request("POST", edge_url, data={"upload_phase": "start"})
        video_id = start.get("video_id")
        if not video_id:
            raise FacebookAPIError(f"فشل بدء جلسة رفع فيديو الاستوري: {start}")
        upload_url = self._rupload_url(str(video_id), start.get("upload_url"))

        if clean_url is not None:
            upload_res = self._request(
                "POST",
                upload_url,
                auth_scheme="OAuth",
                headers={"file_url": clean_url},
                timeout=self.upload_timeout,
            )
        else:
            assert local_path is not None
            file_size = local_path.stat().st_size
            with local_path.open("rb") as fh:
                upload_res = self._request(
                    "POST",
                    upload_url,
                    auth_scheme="OAuth",
                    headers={
                        "offset": "0",
                        "file_size": str(file_size),
                        "Content-Type": "application/octet-stream",
                    },
                    data=fh,
                    timeout=self.upload_timeout,
                )

        finish_res = self._request(
            "POST",
            edge_url,
            data={"upload_phase": "finish", "video_id": str(video_id)},
        )
        return {
            "video_id": str(video_id),
            "upload_result": upload_res,
            "finish_result": finish_res,
        }

    def list_videos(self, limit: int = 20) -> dict[str, Any]:
        """List recent regular videos uploaded to the Page."""
        pid = self.resolve_page_id()
        bounded = max(1, min(int(limit), 100))
        return self._request(
            "GET",
            self._graph_url(f"{pid}/videos"),
            params={
                "limit": bounded,
                "fields": "id,title,description,length,published,created_time,permalink_url,status",
            },
        )

    def list_reels(self, limit: int = 20) -> dict[str, Any]:
        """List recent Reels on the Page."""
        pid = self.resolve_page_id()
        bounded = max(1, min(int(limit), 100))
        return self._request(
            "GET",
            self._graph_url(f"{pid}/video_reels"),
            params={
                "limit": bounded,
                "fields": "id,description,length,created_time,permalink_url,status",
            },
        )

    def get_video_status(self, video_id: str) -> dict[str, Any]:
        """Fetch processing/publishing status for a video or Reel ID."""
        if not video_id.strip():
            raise ValueError("video_id مطلوب.")
        return self._request(
            "GET",
            self._graph_url(video_id.strip()),
            params={
                "fields": "id,title,description,status,published,length,permalink_url,created_time"
            },
        )

    # ------------------------------------------------------------------
    # Comments & Moderation
    # ------------------------------------------------------------------

    def list_comments(self, object_id: str, limit: int = 25) -> dict[str, Any]:
        """List comments on a post or video."""
        if not object_id.strip():
            raise ValueError("object_id مطلوب.")
        bounded = max(1, min(int(limit), 100))
        return self._request(
            "GET",
            self._graph_url(f"{object_id.strip()}/comments"),
            params={
                "limit": bounded,
                "fields": "id,message,from,created_time,is_hidden,like_count,comment_count",
            },
        )

    def reply_to_comment(self, comment_id: str, message: str) -> dict[str, Any]:
        """Reply publicly as the Page to a comment."""
        if not comment_id.strip() or not message.strip():
            raise ValueError("comment_id و message مطلوبان.")
        return self._request(
            "POST",
            self._graph_url(f"{comment_id.strip()}/comments"),
            data={"message": message},
        )

    def hide_comment(self, comment_id: str, *, is_hidden: bool = True) -> dict[str, Any]:
        """Hide or unhide a comment (reversible)."""
        if not comment_id.strip():
            raise ValueError("comment_id مطلوب.")
        return self._request(
            "POST",
            self._graph_url(comment_id.strip()),
            data={"is_hidden": _bool_str(is_hidden)},
        )

    def delete_comment(self, comment_id: str) -> dict[str, Any]:
        """Permanently delete a comment."""
        if not comment_id.strip():
            raise ValueError("comment_id مطلوب.")
        return self._request("DELETE", self._graph_url(comment_id.strip()))

    # ------------------------------------------------------------------
    # Insights (2026-compliant metrics only)
    # ------------------------------------------------------------------

    def get_page_insights(
        self,
        *,
        metrics: list[str] | None = None,
        period: str = "day",
        since: str | None = None,
        until: str | None = None,
    ) -> dict[str, Any]:
        """Fetch Page insights using non-deprecated 2026 metrics."""
        pid = self.resolve_page_id()
        metric_list = metrics or ["page_media_view", "page_post_engagements"]
        params: dict[str, Any] = {
            "metric": ",".join(metric_list),
            "period": period,
        }
        if since:
            params["since"] = since
        if until:
            params["until"] = until
        return self._request("GET", self._graph_url(f"{pid}/insights"), params=params)

    def get_post_insights(
        self,
        post_id: str,
        *,
        metrics: list[str] | None = None,
    ) -> dict[str, Any]:
        """Fetch engagement summary and non-deprecated 2026 insights for a post."""
        if not post_id.strip():
            raise ValueError("post_id مطلوب.")
        pid = post_id.strip()
        summary = self._request(
            "GET",
            self._graph_url(pid),
            params={
                "fields": "id,message,created_time,permalink_url,shares,reactions.summary(total_count),comments.summary(total_count)"
            },
        )
        metric_list = metrics or ["post_media_view", "post_reactions_by_type_total"]
        insights: dict[str, Any]
        try:
            insights = self._request(
                "GET",
                self._graph_url(f"{pid}/insights"),
                params={"metric": ",".join(metric_list)},
            )
        except FacebookAPIError as exc:
            insights = {"warning": str(exc)}
        return {"summary": summary, "insights": insights}

    # ------------------------------------------------------------------
    # Instagram Business Account (linked to the Facebook Page)
    # ------------------------------------------------------------------

    def resolve_instagram_id(self) -> str:
        """Return configured Instagram Business Account ID or look it up via the Facebook Page."""
        if self.instagram_account_id:
            return self.instagram_account_id
        pid = self.resolve_page_id()
        res = self._request(
            "GET",
            self._graph_url(pid),
            params={"fields": "instagram_business_account{id,username}"},
        )
        ig = res.get("instagram_business_account")
        if not isinstance(ig, dict) or not ig.get("id"):
            raise FacebookAPIError(
                "لم نجد حساب Instagram Business مرتبط بالصفحة. تأكد من الربط في إعدادات الصفحة وصلاحية instagram_basic."
            )
        self.instagram_account_id = str(ig["id"])
        return self.instagram_account_id

    def get_instagram_info(self, ig_user_id: str | None = None) -> dict[str, Any]:
        """Verify connection and return basic metadata for the linked Instagram Business Account."""
        ig_id = ig_user_id.strip() if ig_user_id and ig_user_id.strip() else self.resolve_instagram_id()
        return self._request(
            "GET",
            self._graph_url(ig_id),
            params={
                "fields": "id,username,name,followers_count,follows_count,media_count,biography,website"
            },
        )

    def check_all(self) -> dict[str, Any]:
        """Check both Facebook Page and linked Instagram Business Account connectivity."""
        fb_info = self.get_page_info()
        ig_result: dict[str, Any]
        try:
            ig_result = {"connected": True, "account": self.get_instagram_info()}
        except FacebookAPIError as exc:
            ig_result = {"connected": False, "error": exc.to_dict()}
        return {"facebook_page": fb_info, "instagram": ig_result}

    def ig_list_media(self, limit: int = 20) -> dict[str, Any]:
        """List recent media published on the linked Instagram Business Account."""
        ig_id = self.resolve_instagram_id()
        bounded = max(1, min(int(limit), 100))
        return self._request(
            "GET",
            self._graph_url(f"{ig_id}/media"),
            params={
                "limit": bounded,
                "fields": "id,caption,media_type,media_product_type,permalink,timestamp,like_count,comments_count",
            },
        )

    def _ig_wait_and_publish(
        self,
        ig_id: str,
        creation_id: str,
        *,
        max_wait_seconds: int = 180,
        poll_interval: int = 5,
    ) -> dict[str, Any]:
        deadline = time.time() + max(10, max_wait_seconds)
        status_code = "IN_PROGRESS"
        while time.time() < deadline:
            status = self._request(
                "GET",
                self._graph_url(creation_id),
                params={"fields": "status_code,status"},
            )
            status_code = str(status.get("status_code") or "").upper()
            if status_code == "FINISHED":
                break
            if status_code in {"ERROR", "EXPIRED"}:
                raise FacebookAPIError(f"فشل تجهيز منشور إنستجرام ({status_code}): {status}")
            time.sleep(poll_interval)
        if status_code != "FINISHED":
            return {
                "creation_id": creation_id,
                "status_code": status_code,
                "note": "الحاوية لسه بتتعالج على إنستجرام — افحص حالتها قبل ما تنشر تاني عشان ميتكررش.",
            }
        pub = self._request(
            "POST",
            self._graph_url(f"{ig_id}/media_publish"),
            data={"creation_id": creation_id},
        )
        return {**pub, "creation_id": creation_id, "status_code": "PUBLISHED"}

    def ig_publish_photo(self, image_url: str, *, caption: str | None = None) -> dict[str, Any]:
        """Publish a photo from a public URL to Instagram Business."""
        clean_url = validate_public_url(image_url)
        ig_id = self.resolve_instagram_id()
        data: dict[str, Any] = {"image_url": clean_url}
        if caption:
            data["caption"] = caption
        container = self._request("POST", self._graph_url(f"{ig_id}/media"), data=data)
        cid = str(container.get("id") or "")
        if not cid:
            raise FacebookAPIError(f"لم يرجع creation_id من إنستجرام: {container}")
        return self._ig_wait_and_publish(ig_id, cid, max_wait_seconds=90, poll_interval=3)

    def ig_publish_reel(
        self,
        video_url: str,
        *,
        caption: str | None = None,
        share_to_feed: bool = True,
        max_wait_seconds: int = 300,
    ) -> dict[str, Any]:
        """Publish a Reel from a public video URL to Instagram Business."""
        clean_url = validate_public_url(video_url, forbid_fbcdn=True)
        ig_id = self.resolve_instagram_id()
        data: dict[str, Any] = {
            "media_type": "REELS",
            "video_url": clean_url,
            "share_to_feed": _bool_str(share_to_feed),
        }
        if caption:
            data["caption"] = caption
        container = self._request("POST", self._graph_url(f"{ig_id}/media"), data=data)
        cid = str(container.get("id") or "")
        if not cid:
            raise FacebookAPIError(f"لم يرجع creation_id من إنستجرام: {container}")
        return self._ig_wait_and_publish(ig_id, cid, max_wait_seconds=max_wait_seconds, poll_interval=5)

