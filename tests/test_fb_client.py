"""Unit tests for FacebookPageClient (mocked HTTP, no live tokens needed)."""

from __future__ import annotations

import json
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import fb_client
from fb_client import (
    FacebookAPIError,
    FacebookPageClient,
    parse_schedule_time,
    redact_secrets,
    validate_public_url,
)


def _mock_response(status_code: int = 200, payload: dict | str | None = None) -> MagicMock:
    resp = MagicMock()
    resp.status_code = status_code
    if isinstance(payload, dict):
        resp.json.return_value = payload
        resp.text = json.dumps(payload)
    else:
        resp.json.side_effect = ValueError("not json")
        resp.text = payload or ""
    return resp


class TestHelpers(unittest.TestCase):
    def test_redact_secrets(self) -> None:
        self.assertEqual(
            redact_secrets("bad token SECRET_XYZ here", "SECRET_XYZ"),
            "bad token [REDACTED] here",
        )

    def test_validate_public_url(self) -> None:
        self.assertEqual(
            validate_public_url("https://example.com/video.mp4", forbid_fbcdn=True),
            "https://example.com/video.mp4",
        )
        with self.assertRaises(ValueError):
            validate_public_url("ftp://example.com/a.mp4")
        with self.assertRaises(ValueError):
            validate_public_url("https://scontent.fbcdn.net/v/video.mp4", forbid_fbcdn=True)

    def test_parse_schedule_time(self) -> None:
        now = 1_800_000_000
        # Valid: +1 hour
        self.assertEqual(parse_schedule_time(now + 3600, max_days=29, now_ts=now), now + 3600)
        # Too soon (<10 min)
        with self.assertRaises(ValueError):
            parse_schedule_time(now + 300, max_days=29, now_ts=now)
        # Too far (>29 days for Reels)
        with self.assertRaises(ValueError):
            parse_schedule_time(now + 30 * 86400, max_days=29, now_ts=now)
        # Naive ISO rejected
        with self.assertRaises(ValueError):
            parse_schedule_time("2027-01-10T12:00:00", max_days=75, now_ts=now)


class TestFacebookPageClient(unittest.TestCase):
    def setUp(self) -> None:
        self.session = MagicMock()
        self.token = "EAATESTTOKEN12345"
        self.client = FacebookPageClient(
            access_token=self.token,
            page_id="123456789",
            graph_version="v27.0",
            session=self.session,
        )

    def test_auto_resolve_page_id_and_bearer_header(self) -> None:
        orig_loader = fb_client._load_page_config
        fb_client._load_page_config = lambda: {}
        try:
            client = FacebookPageClient(
                access_token=self.token,
                graph_version="v27.0",
                session=self.session,
            )
        finally:
            fb_client._load_page_config = orig_loader
        self.session.request.side_effect = [
            _mock_response(200, {"id": "999", "name": "My Page"}),
            _mock_response(200, {"id": "999", "name": "My Page", "followers_count": 50}),
        ]
        info = client.get_page_info()
        self.assertEqual(info["id"], "999")
        first_call = self.session.request.call_args_list[0].kwargs
        self.assertEqual(first_call["headers"]["Authorization"], f"Bearer {self.token}")
        self.assertNotIn("access_token", str(first_call.get("params") or ""))

    def test_check_all_facebook_and_instagram(self) -> None:
        client = FacebookPageClient(
            access_token=self.token,
            page_id="1490958460767294",
            instagram_account_id="17841435638181602",
            graph_version="v27.0",
            session=self.session,
        )
        self.session.request.side_effect = [
            _mock_response(200, {"id": "1490958460767294", "name": "الراسخون في العلم"}),
            _mock_response(200, {"id": "17841435638181602", "username": "rasek.hon"}),
        ]
        res = client.check_all()
        self.assertEqual(res["facebook_page"]["id"], "1490958460767294")
        self.assertTrue(res["instagram"]["connected"])
        self.assertEqual(res["instagram"]["account"]["username"], "rasek.hon")

    def test_create_post_scheduled(self) -> None:
        future_ts = int(time.time()) + 3600
        self.session.request.return_value = _mock_response(200, {"id": "123456789_111"})
        res = self.client.create_post(
            "Hello world",
            link="https://example.com",
            scheduled_publish_time=future_ts,
        )
        self.assertEqual(res["mode"], "scheduled")
        call = self.session.request.call_args.kwargs
        self.assertEqual(call["url"], "https://graph.facebook.com/v27.0/123456789/feed")
        self.assertEqual(call["data"]["published"], "false")
        self.assertEqual(call["data"]["scheduled_publish_time"], str(future_ts))

    def test_create_multi_photo_post(self) -> None:
        self.session.request.side_effect = [
            _mock_response(200, {"id": "p1"}),
            _mock_response(200, {"id": "p2"}),
            _mock_response(200, {"id": "123456789_222"}),
        ]
        res = self.client.create_photo_post(
            ["https://example.com/1.jpg", "https://example.com/2.png"],
            caption="Album",
        )
        self.assertEqual(res["photo_count"], 2)
        self.assertEqual(res["attached_photo_ids"], ["p1", "p2"])
        feed_call = self.session.request.call_args_list[2].kwargs
        self.assertEqual(feed_call["url"], "https://graph.facebook.com/v27.0/123456789/feed")
        attached = json.loads(feed_call["data"]["attached_media"])
        self.assertEqual(attached, [{"media_fbid": "p1"}, {"media_fbid": "p2"}])

    def test_upload_video_resumable_chunked(self) -> None:
        orig_threshold = fb_client.DIRECT_VIDEO_THRESHOLD_BYTES
        fb_client.DIRECT_VIDEO_THRESHOLD_BYTES = 10  # Force chunked path
        try:
            with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tf:
                tf.write(b"0123456789ABCDEF")  # 16 bytes
                tmp_path = tf.name
            try:
                self.session.request.side_effect = [
                    _mock_response(
                        200,
                        {
                            "upload_session_id": "sess_1",
                            "video_id": "vid_99",
                            "start_offset": "0",
                            "end_offset": "8",
                        },
                    ),
                    _mock_response(200, {"start_offset": "8", "end_offset": "16"}),
                    _mock_response(200, {"start_offset": "16", "end_offset": "16"}),
                    _mock_response(200, {"success": True}),
                ]
                res = self.client.upload_video(
                    file_path=tmp_path,
                    title="Demo",
                    description="Desc",
                )
                self.assertEqual(res["video_id"], "vid_99")
                self.assertEqual(self.session.request.call_count, 4)
                for c in self.session.request.call_args_list:
                    self.assertTrue(
                        c.kwargs["url"].startswith("https://graph-video.facebook.com/v27.0/123456789/videos")
                    )
                    self.assertEqual(c.kwargs["headers"]["Authorization"], f"Bearer {self.token}")
            finally:
                Path(tmp_path).unlink(missing_ok=True)
        finally:
            fb_client.DIRECT_VIDEO_THRESHOLD_BYTES = orig_threshold

    def test_upload_reel_uses_oauth_on_rupload(self) -> None:
        with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tf:
            tf.write(b"FAKEVIDEO")
            tmp_path = tf.name
        try:
            self.session.request.side_effect = [
                _mock_response(
                    200,
                    {
                        "video_id": "reel_42",
                        "upload_url": "https://rupload.facebook.com/video-upload/v27.0/reel_42",
                    },
                ),
                _mock_response(200, {"success": True}),
                _mock_response(200, {"success": True}),
            ]
            res = self.client.upload_reel(
                file_path=tmp_path,
                description="My Reel #egypt",
            )
            self.assertEqual(res["video_id"], "reel_42")
            self.assertEqual(res["video_state"], "PUBLISHED")
            phase1 = self.session.request.call_args_list[0].kwargs
            phase2 = self.session.request.call_args_list[1].kwargs
            phase3 = self.session.request.call_args_list[2].kwargs
            self.assertEqual(phase1["headers"]["Authorization"], f"Bearer {self.token}")
            self.assertEqual(phase2["url"], "https://rupload.facebook.com/video-upload/v27.0/reel_42")
            self.assertEqual(phase2["headers"]["Authorization"], f"OAuth {self.token}")
            self.assertEqual(phase2["headers"]["offset"], "0")
            self.assertEqual(phase2["headers"]["file_size"], "9")
            self.assertEqual(phase3["headers"]["Authorization"], f"Bearer {self.token}")
            self.assertEqual(phase3["data"]["video_state"], "PUBLISHED")
        finally:
            Path(tmp_path).unlink(missing_ok=True)

    def test_rupload_url_ignores_untrusted_host(self) -> None:
        safe = self.client._rupload_url("reel_42", "https://evil.example.com/steal")
        self.assertEqual(safe, "https://rupload.facebook.com/video-upload/v27.0/reel_42")

    def test_error_redacts_token_and_adds_hint(self) -> None:
        self.session.request.return_value = _mock_response(
            401,
            {
                "error": {
                    "message": f"Invalid OAuth token {self.token}",
                    "code": 190,
                    "fbtrace_id": "TRACE1",
                }
            },
        )
        with self.assertRaises(FacebookAPIError) as ctx:
            self.client.get_page_info()
        err_text = str(ctx.exception)
        self.assertNotIn(self.token, err_text)
        self.assertIn("[REDACTED]", err_text)
        self.assertIn("code=190", err_text)


if __name__ == "__main__":
    unittest.main()
