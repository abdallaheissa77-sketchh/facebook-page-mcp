"""Daily and multi-day Cairo prayer photo post generator and Facebook native scheduler.

Usage:
    # Preview / render all 5 prayer cards without posting:
    .venv/bin/python -m prayer_automation.schedule_day --date 2027-01-02 --dry-run --out-dir /tmp/prayer_preview

    # Schedule today's remaining Cairo prayers on Facebook (exact Adhan time):
    .venv/bin/python -m prayer_automation.schedule_day

    # Schedule 29 days ahead (idempotent — automatically skips already-scheduled slots):
    .venv/bin/python -m prayer_automation.schedule_day --date 2027-01-01 --days 30
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import datetime as dt
import json
import sys
import tempfile
import time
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

    # Only check the most recent entries (less than pool size) so cycling stays smooth over multi-week runs
    window = max(1, len(entries) - 2)
    recent_blob = "\n".join(recent_messages[-window * 5 :])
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
    """Fetch ALL scheduled post timestamps across paginated Graph API responses."""
    stamps: list[int] = []
    try:
        res = client.list_scheduled_posts(limit=100)
    except FacebookAPIError:
        return stamps

    pages_seen = 0
    while isinstance(res, dict) and pages_seen < 20:
        pages_seen += 1
        for item in res.get("data", []):
            ts = item.get("scheduled_publish_time")
            if ts is not None:
                try:
                    stamps.append(int(ts))
                except (TypeError, ValueError):
                    pass
        next_url = (res.get("paging") or {}).get("next")
        if not next_url:
            break
        try:
            res = client._request("GET", next_url)
        except FacebookAPIError:
            break
    return stamps


def _recent_published_messages(client: FacebookPageClient) -> list[str]:
    try:
        res = client.list_posts(limit=30)
    except FacebookAPIError:
        return []
    return [str(p.get("message") or "") for p in res.get("data", [])]


def _render_job(task: dict[str, Any]) -> dict[str, Any]:
    slot: PrayerSlot = task["slot"]
    entry: dict[str, Any] = task["entry"]
    render_prayer_card(
        output_path=task["img_path"],
        prayer_key=slot.key,
        prayer_name_ar=slot.name_ar,
        time_12h_ar=slot.time_12h_ar,
        date_ar=slot.date_ar,
        kind=entry["kind"],
        card_text=entry["card_text"],
        source=entry["source"],
    )
    return task


def run_schedule(
    *,
    target_date: dt.date,
    prayers: list[str],
    days: int = 1,
    dry_run: bool = False,
    out_dir: Path | None = None,
    render_workers: int = 4,
    upload_delay_sec: float = 0.35,
    verbose: bool = False,
) -> list[dict[str, Any]]:
    bank = load_content_bank()
    now_cairo = dt.datetime.now(CAIRO_TZ)

    client: FacebookPageClient | None = None
    existing_scheduled: list[int] = []
    recent_messages: list[str] = []

    if not dry_run:
        client = FacebookPageClient()
        existing_scheduled = _already_scheduled_timestamps(client)
        recent_messages = _recent_published_messages(client)
        if verbose:
            print(
                f"[init] Found {len(existing_scheduled)} existing scheduled posts on Facebook.",
                file=sys.stderr,
                flush=True,
            )

    results: list[dict[str, Any]] = []
    pending_tasks: list[dict[str, Any]] = []

    tmp_ctx = tempfile.TemporaryDirectory(prefix="cairo_prayers_") if out_dir is None else None
    work_dir = out_dir if out_dir is not None else Path(tmp_ctx.name)  # type: ignore[union-attr]
    work_dir.mkdir(parents=True, exist_ok=True)

    try:
        # Phase 1: Plan all slots across the requested date range
        for day_offset in range(max(1, days)):
            cur_date = target_date + dt.timedelta(days=day_offset)
            slots = calculate_cairo_prayer_times(cur_date)
            for key in prayers:
                if key not in slots:
                    raise ValueError(f"Unknown prayer key: {key}")
                slot = slots[key]
                entry = pick_entry(bank, slot, cur_date, recent_messages)
                caption = build_caption(slot, entry)
                target_ts = int(slot.scheduled_dt.timestamp())
                iso_time = slot.scheduled_dt.isoformat()

                minutes_until = (slot.scheduled_dt - now_cairo).total_seconds() / 60.0
                if not dry_run and minutes_until < MIN_SCHEDULE_LEAD_MINUTES:
                    results.append(
                        {
                            "date": cur_date.isoformat(),
                            "prayer": key,
                            "name_ar": slot.name_ar,
                            "scheduled_time": iso_time,
                            "status": "skipped_past_or_too_soon",
                            "minutes_until": round(minutes_until, 1),
                        }
                    )
                    continue

                # Meta Graph API /photos rejects scheduled_publish_time > 29 days ahead
                if not dry_run and minutes_until > (29 * 24 * 60 - 5):
                    results.append(
                        {
                            "date": cur_date.isoformat(),
                            "prayer": key,
                            "name_ar": slot.name_ar,
                            "scheduled_time": iso_time,
                            "status": "skipped_beyond_29d_horizon",
                        }
                    )
                    continue

                if not dry_run and any(abs(ts - target_ts) <= 900 for ts in existing_scheduled):
                    results.append(
                        {
                            "date": cur_date.isoformat(),
                            "prayer": key,
                            "name_ar": slot.name_ar,
                            "scheduled_time": iso_time,
                            "status": "skipped_already_scheduled",
                        }
                    )
                    continue

                img_path = work_dir / f"{cur_date.isoformat()}_{key}.png"
                pending_tasks.append(
                    {
                        "date": cur_date.isoformat(),
                        "slot": slot,
                        "entry": entry,
                        "caption": caption,
                        "target_ts": target_ts,
                        "iso_time": iso_time,
                        "img_path": img_path,
                    }
                )
                recent_messages.append(caption)

        if not pending_tasks:
            return results

        # Phase 2: Render all PNG cards in parallel via headless Chrome
        if verbose:
            print(
                f"[render] Rendering {len(pending_tasks)} cards with {render_workers} workers...",
                file=sys.stderr,
                flush=True,
            )
        workers = max(1, min(render_workers, len(pending_tasks)))
        if workers == 1:
            for t in pending_tasks:
                _render_job(t)
        else:
            with ThreadPoolExecutor(max_workers=workers) as pool:
                futs = [pool.submit(_render_job, t) for t in pending_tasks]
                done_count = 0
                for fut in as_completed(futs):
                    fut.result()
                    done_count += 1
                    if verbose and (done_count % 20 == 0 or done_count == len(pending_tasks)):
                        print(
                            f"[render] {done_count}/{len(pending_tasks)} cards ready",
                            file=sys.stderr,
                            flush=True,
                        )

        # Phase 3: Upload & schedule sequentially with gentle pacing and retry
        for idx, task in enumerate(pending_tasks, start=1):
            slot = task["slot"]
            entry = task["entry"]
            if dry_run:
                results.append(
                    {
                        "date": task["date"],
                        "prayer": slot.key,
                        "name_ar": slot.name_ar,
                        "time_ar": slot.time_12h_ar,
                        "scheduled_time": task["iso_time"],
                        "entry_id": entry["id"],
                        "image_path": str(task["img_path"]),
                        "caption": task["caption"],
                        "status": "dry_run_rendered",
                    }
                )
                continue

            assert client is not None
            api_res: dict[str, Any] | None = None
            last_err: Exception | None = None
            for attempt in range(3):
                try:
                    api_res = client.create_photo_post(
                        [str(task["img_path"])],
                        caption=task["caption"],
                        scheduled_publish_time=task["iso_time"],
                    )
                    break
                except FacebookAPIError as exc:
                    last_err = exc
                    # Do not retry policy throttle (368) or invalid auth (190)
                    if exc.code in (190, 368):
                        raise
                    time.sleep(2.0 * (attempt + 1))

            if api_res is None:
                raise RuntimeError(f"Failed scheduling {task['date']} {slot.key}: {last_err}")

            existing_scheduled.append(task["target_ts"])
            results.append(
                {
                    "date": task["date"],
                    "prayer": slot.key,
                    "name_ar": slot.name_ar,
                    "time_ar": slot.time_12h_ar,
                    "scheduled_time": task["iso_time"],
                    "entry_id": entry["id"],
                    "post_id": api_res.get("id") or api_res.get("post_id"),
                    "status": "scheduled",
                }
            )
            if verbose and (idx % 10 == 0 or idx == len(pending_tasks)):
                print(
                    f"[upload] Scheduled {idx}/{len(pending_tasks)} ({task['date']} {slot.key} @ {slot.time_24h})",
                    file=sys.stderr,
                    flush=True,
                )
            if upload_delay_sec > 0 and idx < len(pending_tasks):
                time.sleep(upload_delay_sec)
    finally:
        if tmp_ctx is not None:
            tmp_ctx.cleanup()

    return results


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate and schedule daily or multi-day Cairo prayer photo posts on Facebook."
    )
    parser.add_argument(
        "--date",
        help="Start date in YYYY-MM-DD (defaults to today in Africa/Cairo).",
    )
    parser.add_argument(
        "--days",
        type=int,
        default=1,
        help="Number of consecutive days to schedule starting from --date (default: 1).",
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
    parser.add_argument(
        "--workers",
        type=int,
        default=4,
        help="Parallel headless Chrome workers for rendering cards (default: 4).",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Print progress updates to stderr.",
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
        days=args.days,
        dry_run=args.dry_run,
        out_dir=args.out_dir,
        render_workers=args.workers,
        verbose=args.verbose,
    )
    summary = {
        "start_date": target_date.isoformat(),
        "days": args.days,
        "scheduled_count": sum(1 for r in results if r["status"] == "scheduled"),
        "skipped_already_scheduled": sum(1 for r in results if r["status"] == "skipped_already_scheduled"),
        "skipped_past_or_too_soon": sum(1 for r in results if r["status"] == "skipped_past_or_too_soon"),
        "dry_run_count": sum(1 for r in results if r["status"] == "dry_run_rendered"),
        "results": results,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
