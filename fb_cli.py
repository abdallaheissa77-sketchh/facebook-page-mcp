"""Command-line interface for Facebook Page publishing, moderation, and insights.

Uses the exact same FacebookPageClient as server.py, so it works seamlessly inside
Antigravity cloud sessions (with FACEBOOK_PAGE_ACCESS_TOKEN injected securely via
credential card) as well as from scripts or cron jobs.
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from fb_client import FacebookAPIError, FacebookPageClient


def _print_json(data: Any) -> None:
    print(json.dumps(data, ensure_ascii=False, indent=2))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fb_cli.py",
        description="Manage a Facebook Page via Meta Graph API v27.0 (Videos, Reels, Photos, Posts, Stories).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # Read-only
    sub.add_parser("check", help="Verify connection and show Page info.")
    sub.add_parser("list-pages", help="List Pages accessible to a User token (no tokens printed).")

    p_posts = sub.add_parser("list-posts", help="List recent published posts.")
    p_posts.add_argument("--limit", type=int, default=20)

    p_sched = sub.add_parser("list-scheduled", help="List scheduled and draft posts.")
    p_sched.add_argument("--limit", type=int, default=20)

    p_vids = sub.add_parser("list-videos", help="List recent regular videos.")
    p_vids.add_argument("--limit", type=int, default=20)

    p_reels = sub.add_parser("list-reels", help="List recent Reels.")
    p_reels.add_argument("--limit", type=int, default=20)

    p_vstatus = sub.add_parser("video-status", help="Check status of a video or Reel ID.")
    p_vstatus.add_argument("video_id")

    p_comments = sub.add_parser("list-comments", help="List comments on a post or video.")
    p_comments.add_argument("object_id")
    p_comments.add_argument("--limit", type=int, default=25)

    p_pins = sub.add_parser("page-insights", help="Get 2026-compliant Page insights.")
    p_pins.add_argument("--metric", action="append", dest="metrics")
    p_pins.add_argument("--period", default="day")
    p_pins.add_argument("--since")
    p_pins.add_argument("--until")

    p_postins = sub.add_parser("post-insights", help="Get engagement summary and insights for a post.")
    p_postins.add_argument("post_id")
    p_postins.add_argument("--metric", action="append", dest="metrics")

    # Posts & Photos
    p_text = sub.add_parser("post-text", help="Create a text/link post (publish, draft, or schedule).")
    p_text.add_argument("--message", required=True)
    p_text.add_argument("--link")
    p_text.add_argument("--draft", action="store_true")
    p_text.add_argument("--schedule", dest="scheduled_publish_time", help="ISO-8601 with TZ or Unix timestamp")

    p_photo = sub.add_parser("post-photos", help="Publish or schedule 1..10 photos (local files or URLs).")
    p_photo.add_argument("--image", action="append", required=True, dest="images")
    p_photo.add_argument("--caption")
    p_photo.add_argument("--draft", action="store_true")
    p_photo.add_argument("--schedule", dest="scheduled_publish_time")

    p_pstory = sub.add_parser("story-photo", help="Publish a photo Story.")
    p_pstory.add_argument("--image", required=True)

    # Video & Reels
    p_vid = sub.add_parser("upload-video", help="Upload a regular video (any aspect ratio/length).")
    vg = p_vid.add_mutually_exclusive_group(required=True)
    vg.add_argument("--file", dest="file_path")
    vg.add_argument("--url", dest="file_url")
    p_vid.add_argument("--title")
    p_vid.add_argument("--description")
    p_vid.add_argument("--thumbnail", dest="thumbnail_path")
    p_vid.add_argument("--draft", action="store_true")
    p_vid.add_argument("--schedule", dest="scheduled_publish_time")

    p_reel = sub.add_parser("upload-reel", help="Upload a Facebook Page Reel (9:16, 3-90s, MP4).")
    rg = p_reel.add_mutually_exclusive_group(required=True)
    rg.add_argument("--file", dest="file_path")
    rg.add_argument("--url", dest="file_url")
    p_reel.add_argument("--description")
    p_reel.add_argument("--title")
    p_reel.add_argument("--state", dest="video_state", choices=["PUBLISHED", "DRAFT", "SCHEDULED"])
    p_reel.add_argument("--schedule", dest="scheduled_publish_time")
    p_reel.add_argument("--share-to-feed", action="store_true", default=None)

    p_vstory = sub.add_parser("story-video", help="Publish a video Story.")
    vsg = p_vstory.add_mutually_exclusive_group(required=True)
    vsg.add_argument("--file", dest="file_path")
    vsg.add_argument("--url", dest="file_url")

    # Editing / Publishing / Deleting / Comments
    p_upd = sub.add_parser("update-post", help="Update message on an existing post.")
    p_upd.add_argument("post_id")
    p_upd.add_argument("--message", required=True)

    p_pub = sub.add_parser("publish-draft", help="Publish a draft or scheduled post now.")
    p_pub.add_argument("post_id")

    p_del = sub.add_parser("delete-post", help="Permanently delete a post (requires --confirm).")
    p_del.add_argument("post_id")
    p_del.add_argument("--confirm", action="store_true")

    p_rep = sub.add_parser("reply-comment", help="Reply publicly to a comment.")
    p_rep.add_argument("comment_id")
    p_rep.add_argument("--message", required=True)

    p_hide = sub.add_parser("hide-comment", help="Hide or unhide a comment.")
    p_hide.add_argument("comment_id")
    p_hide.add_argument("--unhide", action="store_true")

    p_delc = sub.add_parser("delete-comment", help="Permanently delete a comment (requires --confirm).")
    p_delc.add_argument("comment_id")
    p_delc.add_argument("--confirm", action="store_true")

    # Instagram Business (linked)
    sub.add_parser("check-all", help="Verify both Facebook Page and linked Instagram Business account.")
    sub.add_parser("check-ig", help="Verify linked Instagram Business account info.")
    p_igm = sub.add_parser("ig-media", help="List recent Instagram Business media.")
    p_igm.add_argument("--limit", type=int, default=20)
    p_igp = sub.add_parser("ig-post-photo", help="Publish a photo (public URL) to Instagram Business.")
    p_igp.add_argument("--url", required=True)
    p_igp.add_argument("--caption")
    p_igr = sub.add_parser("ig-post-reel", help="Publish a Reel (public video URL) to Instagram Business.")
    p_igr.add_argument("--url", required=True)
    p_igr.add_argument("--caption")
    p_igr.add_argument("--no-feed", action="store_true")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    cmd = args.command

    try:
        client = FacebookPageClient()
        if cmd == "check":
            result = client.get_page_info()
        elif cmd == "check-all":
            result = client.check_all()
        elif cmd == "check-ig":
            result = client.get_instagram_info()
        elif cmd == "ig-media":
            result = client.ig_list_media(limit=args.limit)
        elif cmd == "ig-post-photo":
            result = client.ig_publish_photo(args.url, caption=args.caption)
        elif cmd == "ig-post-reel":
            result = client.ig_publish_reel(
                args.url,
                caption=args.caption,
                share_to_feed=not args.no_feed,
            )
        elif cmd == "list-pages":
            result = client.list_managed_pages()
        elif cmd == "list-posts":
            result = client.list_posts(limit=args.limit)
        elif cmd == "list-scheduled":
            result = client.list_scheduled_posts(limit=args.limit)
        elif cmd == "list-videos":
            result = client.list_videos(limit=args.limit)
        elif cmd == "list-reels":
            result = client.list_reels(limit=args.limit)
        elif cmd == "video-status":
            result = client.get_video_status(args.video_id)
        elif cmd == "list-comments":
            result = client.list_comments(args.object_id, limit=args.limit)
        elif cmd == "page-insights":
            result = client.get_page_insights(
                metrics=args.metrics, period=args.period, since=args.since, until=args.until
            )
        elif cmd == "post-insights":
            result = client.get_post_insights(args.post_id, metrics=args.metrics)
        elif cmd == "post-text":
            result = client.create_post(
                args.message,
                link=args.link,
                published=not args.draft,
                scheduled_publish_time=args.scheduled_publish_time,
            )
        elif cmd == "post-photos":
            result = client.create_photo_post(
                args.images,
                caption=args.caption,
                published=not args.draft,
                scheduled_publish_time=args.scheduled_publish_time,
            )
        elif cmd == "story-photo":
            result = client.create_photo_story(args.image)
        elif cmd == "upload-video":
            result = client.upload_video(
                file_path=args.file_path,
                file_url=args.file_url,
                title=args.title,
                description=args.description,
                published=not args.draft,
                scheduled_publish_time=args.scheduled_publish_time,
                thumbnail_path=args.thumbnail_path,
            )
        elif cmd == "upload-reel":
            result = client.upload_reel(
                file_path=args.file_path,
                file_url=args.file_url,
                description=args.description,
                title=args.title,
                video_state=args.video_state,
                scheduled_publish_time=args.scheduled_publish_time,
                share_to_feed=args.share_to_feed,
            )
        elif cmd == "story-video":
            result = client.create_video_story(file_path=args.file_path, file_url=args.file_url)
        elif cmd == "update-post":
            result = client.update_post(args.post_id, args.message)
        elif cmd == "publish-draft":
            result = client.publish_draft(args.post_id)
        elif cmd == "delete-post":
            if not args.confirm:
                raise ValueError("حذف البوست دائم — أضف --confirm للتأكيد.")
            result = client.delete_post(args.post_id)
        elif cmd == "reply-comment":
            result = client.reply_to_comment(args.comment_id, args.message)
        elif cmd == "hide-comment":
            result = client.hide_comment(args.comment_id, is_hidden=not args.unhide)
        elif cmd == "delete-comment":
            if not args.confirm:
                raise ValueError("حذف التعليق دائم — أضف --confirm للتأكيد.")
            result = client.delete_comment(args.comment_id)
        else:
            raise ValueError(f"أمر غير معروف: {cmd}")
    except FacebookAPIError as exc:
        _print_json(exc.to_dict())
        return 2
    except Exception as exc:
        _print_json({"error": str(exc)})
        return 1

    _print_json(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
