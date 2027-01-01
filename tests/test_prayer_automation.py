"""Unit tests for Cairo prayer time calculation and daily scheduler logic."""

from __future__ import annotations

import datetime as dt
import unittest

from prayer_automation.prayer_times import (
    PRAYER_ORDER,
    calculate_cairo_prayer_times,
    format_time_12h_ar,
    to_arabic_digits,
)
from prayer_automation.schedule_day import build_caption, load_content_bank, pick_entry


class PrayerTimesTests(unittest.TestCase):
    def test_cairo_jan_1_2027_matches_dar_al_ifta(self) -> None:
        slots = calculate_cairo_prayer_times(dt.date(2027, 1, 1))
        self.assertEqual(slots["fajr"].time_24h, "05:18")
        self.assertEqual(slots["dhuhr"].time_24h, "11:58")
        self.assertEqual(slots["asr"].time_24h, "14:47")
        self.assertEqual(slots["maghrib"].time_24h, "17:06")
        self.assertEqual(slots["isha"].time_24h, "18:29")
        # Jan 1, 2027 is a Friday -> Dhuhr becomes Jumuah
        self.assertEqual(slots["dhuhr"].display_key, "jumuah")
        self.assertEqual(slots["dhuhr"].name_ar, "صلاة الجمعة")
        self.assertEqual(slots["dhuhr"].hashtag, "#صلاة_الجمعة")
        self.assertEqual(slots["isha"].scheduled_dt.strftime("%z"), "+0200")

    def test_cairo_saturday_uses_dhuhr_label(self) -> None:
        slots = calculate_cairo_prayer_times(dt.date(2027, 1, 2))
        self.assertEqual(slots["dhuhr"].display_key, "dhuhr")
        self.assertEqual(slots["dhuhr"].name_ar, "صلاة الظهر")
        self.assertEqual(slots["dhuhr"].hashtag, "#صلاة_الظهر")
        self.assertEqual(slots["isha"].time_24h, "18:30")

    def test_cairo_summer_dst_offset(self) -> None:
        slots = calculate_cairo_prayer_times(dt.date(2027, 6, 15))
        self.assertEqual(slots["fajr"].scheduled_dt.strftime("%z"), "+0300")
        self.assertEqual(slots["isha"].scheduled_dt.strftime("%z"), "+0300")

    def test_arabic_digits_and_time_formatting(self) -> None:
        self.assertEqual(to_arabic_digits("06:29"), "٠٦:٢٩")
        slots = calculate_cairo_prayer_times(dt.date(2027, 1, 1))
        self.assertEqual(format_time_12h_ar(slots["isha"].scheduled_dt), "٦:٢٩ م")
        self.assertEqual(format_time_12h_ar(slots["fajr"].scheduled_dt), "٥:١٨ ص")


class ContentBankTests(unittest.TestCase):
    def test_content_bank_structure_and_anti_repeat(self) -> None:
        bank = load_content_bank()
        for pool in (*PRAYER_ORDER, "jumuah"):
            self.assertIn(pool, bank)
            self.assertGreaterEqual(len(bank[pool]), 6)
            for item in bank[pool]:
                for field in ("id", "kind", "card_text", "source", "caption_quote", "reflection", "nudge", "topic_tag"):
                    self.assertTrue(item.get(field), f"Missing {field} in {item.get('id')}")
                self.assertIn(item["kind"], ("quran", "hadith"))

        slots = calculate_cairo_prayer_times(dt.date(2027, 1, 1))
        first = pick_entry(bank, slots["isha"], dt.date(2027, 1, 1), [])
        second = pick_entry(bank, slots["isha"], dt.date(2027, 1, 1), [first["caption_quote"]])
        self.assertNotEqual(first["id"], second["id"])

        caption = build_caption(slots["isha"], first)
        self.assertIn("#الراسخون_في_العلم", caption)
        self.assertIn("#صلاة_العشاء", caption)


if __name__ == "__main__":
    unittest.main()
