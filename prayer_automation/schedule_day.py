"""Daily Cairo prayer photo post generator and Facebook native scheduler.

Usage:
    # Preview / render all 5 prayer cards without posting:
    .venv/bin/python -m prayer_automation.schedule_day --date 2027-01-02 --dry-run --out-dir /tmp/prayer_preview

    # Schedule today's remaining Cairo prayers on Facebook (exact Adhan time):
    .venv/bin/python -m prayer_automation.schedule_day

    # Schedule specific prayer(s) only:
    .venv/bin/python -m prayer_automation.schedule_day --prayers isha
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import tempfile
from pathlib import Path
from typing import Any

# Ensure repo root is importable when run directly or as module
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from fb_client import FacebookAPIError, FacebookPageClient
from prayer_automation.card_renderer import render_prayer_card
from prayer_automation.prayer_times import (
    CAIRO_TZ,
    PRAYER_ORDER,
    PrayerSlot,
    calculate_cairo_prayer_times,
)

BANK_PATH = Path(__file__).resolve().parent / "content_bank.json"
MIN_SCHEDULE_LEAD_MINUTES = 12  # Meta Graph API requires >= 10 min in the future


def load_content_bank() -> dict[str, list[dict[str, Any]]]:
    return json.loads(BANK_PATH.read_text(encoding="utf-8"))


def pick_entry(
    bank: dict[str, list[dict[str, Any]]],
    slot: PrayerSlot,
    target_date: dt.date,
    recent_messages: list[str],
) -> dict[str, Any]:
    pool_key = slot.display_key if slot.display_key in bank else slot.key
    entries = bank[pool_key]
    if not entries:
        raise ValueError(f"Empty content bank pool for {pool_key}")

    # Deterministic rotation by calendar day (or week number for Fridays)
    if pool_key == "jumuah":
        start_idx = (target_date.toordinal() // 7) % len(entries)
    else:
        start_idx = target_date.toordinal() % len(entries)

    recent_blob = "\n".join(recent_messages)
    for offset in range(len(entries)):
        candidate = entries[(start_idx + offset) % len(entries)]
        quote_snippet = candidate["caption_quote"].strip()[:28]
        if quote_snippet and quote_snippet not in recent_blob:
            return candidate
    return entries[start_idx]


def build_caption(slot: PrayerSlot, entry: dict[str, Any]) -> str:
    tags = f"#الراسخون_في_العلم {slot.hashtag} {entry['topic_tag']}"
    return (
        f"{entry['caption_quote']}\n"
        f"{entry['reflection']}\n"
        f"{entry['nudge']}\n"
        f"{tags}"
    )


def _already_scheduled_timestamps(client: FacebookPageClient) -> list[int]:
    try:
        res = client.list_scheduled_posts(limit=50)
    except FacebookAPIError:
        return []
    stamps: list[int] = []
    for item in res.get("data", []):
        ts = item.get("scheduled_publish_time")
        if ts is not None:
            try:
                stamps.append(int(ts))
            except (TypeError, ValueError):
                pass
    return stamps


def _recent_published_messages(client: FacebookPageClient) -> list[str]:
    try:
        res = client.list_posts(limit=30)
    except FacebookAPIError:
        return []
    return [str(p.get("message") or "") for p in res.get("data", [])]


def run_schedule(
    *,
    target_date: dt.date,
    prayers: list[str],
    dry_run: bool = False,
    out_dir: Path | None = None,
) -> list[dict[str, Any]]:
    bank = load_content_bank()
    slots = calculate_cairo_prayer_times(target_date)
    now_cairo = dt.datetime.now(CAIRO_TZ)

    client: FacebookPageClient | None = None
    existing_scheduled: list[int] = []
    recent_messages: list[str] = []

    if not dry_run:
        client = FacebookPageClient()
        existing_scheduled = _already_scheduled_timestamps(client)
        recent_messages = _recent_published_messages(client)

    results: list[dict[str, Any]] = []
    tmp_ctx = tempfile.TemporaryDirectory(prefix="cairo_prayers_") if out_dir is None else None
    work_dir = out_dir if out_dir is not None else Path(tmp_ctx.name)  # type: ignore[union-attr]
    work_dir.mkdir(parents=True, exist_ok=True)

    try:
        for key in prayers:
            if key not in slots:
                raise ValueError(f"Unknown prayer key: {key}")
            slot = slots[key]
            entry = pick_entry(bank, slot, target_date, recent_messages)
            caption = build_caption(slot, entry)
            target_ts = int(slot.scheduled_dt.timestamp())
            iso_time = slot.scheduled_dt.isoformat()

            # Check past / too-soon window (skip in non-dry-run mode)
            minutes_until = (slot.scheduled_dt - now_cairo).total_seconds() / 60.0
            if not dry_run and minutes_until < MIN_SCHEDULE_LEAD_MINUTES:
                results.append(
                    {
                        "prayer": key,
                        "name_ar": slot.name_ar,
                        "scheduled_time": iso_time,
                        "status": "skipped_past_or_too_soon",
                        "minutes_until": round(minutes_until, 1),
                    }
                )
                continue

            # Idempotency check: skip if a post is already scheduled within +/- 15 minutes
            if not dry_run and any(abs(ts - target_ts) <= 900 for ts in existing_scheduled):
                results.append(
                    {
                        "prayer": key,
                        "name_ar": slot.name_ar,
                        "scheduled_time": iso_time,
                        "status": "skipped_already_scheduled",
                    }
                )
                continue

            img_path = work_dir / f"{target_date.isoformat()}_{key}.png"
            render_prayer_card(
                output_path=img_path,
                prayer_key=key,
                prayer_name_ar=slot.name_ar,
                time_12h_ar=slot.time_12h_ar,
                date_ar=slot.date_ar,
                kind=entry["kind"],
                card_text=entry["card_text"],
                source=entry["source"],
            )

            if dry_run:
                results.append(
                    {
                        "prayer": key,
                        "name_ar": slot.name_ar,
                        "time_ar": slot.time_12h_ar,
                        "scheduled_time": iso_time,
                        "entry_id": entry["id"],
                        "image_path": str(img_path),
                        "caption": caption,
                        "status": "dry_run_rendered",
                    }
                )
            else:
                assert client is not None
                api_res = client.create_photo_post(
                    [str(img_path)],
                    caption=caption,
                    scheduled_publish_time=iso_time,
                )
                existing_scheduled.append(target_ts)
                recent_messages.append(caption)
                results.append(
                    {
                        "prayer": key,
                        "name_ar": slot.name_ar,
                        "time_ar": slot.time_12h_ar,
                        "scheduled_time": iso_time,
                        "entry_id": entry["id"],
                        "post_id": api_res.get("id") or api_res.get("post_id"),
                        "status": "scheduled",
                    }
                )
    finally:
        if tmp_ctx is not None:
            tmp_ctx.cleanup()

    return results


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate and schedule daily Cairo prayer photo posts on Facebook."
    )
    parser.add_argument(
        "--date",
        help="Target date in YYYY-MM-DD (defaults to today in Africa/Cairo).",
    )
    parser.add_argument(
        "--prayers",
        default=",".join(PRAYER_ORDER),
        help="Comma-separated list of prayers (fajr,dhuhr,asr,maghrib,isha).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Render cards and print captions without calling Facebook API.",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=None,
        help="Optional directory to keep rendered PNG files.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.date:
        target_date = dt.date.fromisoformat(args.date)
    else:
        target_date = dt.datetime.now(CAIRO_TZ).date()

    prayers = [p.strip().lower() for p in args.prayers.split(",") if p.strip()]
    results = run_schedule(
        target_date=target_date,
        prayers=prayers,
        dry_run=args.dry_run,
        out_dir=args.out_dir,
    )
    print(json.dumps({"date": target_date.isoformat(), "results": results}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
