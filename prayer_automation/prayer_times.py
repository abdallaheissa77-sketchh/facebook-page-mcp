"""Exact Cairo prayer time calculator (Egyptian General Authority of Survey).

Pure-Python offline astronomical implementation matching the official
الهيئة المصرية العامة للمساحة (Egyptian General Authority of Survey):
- Cairo reference coordinates: 30.0444° N, 31.2357° E
- Fajr depression angle: 19.5°
- Isha depression angle: 17.5°
- Asr juristic method: Shafi'i / Jumhur (shadow factor = 1)
- Timezone: Africa/Cairo (automatically handles Egypt EET +02:00 and EEST +03:00 DST)
"""

from __future__ import annotations

import datetime as dt
import math
from dataclasses import dataclass
from zoneinfo import ZoneInfo

CAIRO_TZ = ZoneInfo("Africa/Cairo")
CAIRO_LAT = 30.0444
CAIRO_LNG = 31.2357

# Egyptian General Authority of Survey parameters
FAJR_ANGLE = 19.5
ISHA_ANGLE = 17.5
SUNRISE_SUNSET_ANGLE = 0.833  # atmospheric refraction + solar semi-diameter

ARABIC_DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")

PRAYER_ORDER = ("fajr", "dhuhr", "asr", "maghrib", "isha")

PRAYER_NAMES_AR = {
    "fajr": "صلاة الفجر",
    "dhuhr": "صلاة الظهر",
    "jumuah": "صلاة الجمعة",
    "asr": "صلاة العصر",
    "maghrib": "صلاة المغرب",
    "isha": "صلاة العشاء",
}

PRAYER_HASHTAGS = {
    "fajr": "#صلاة_الفجر",
    "dhuhr": "#صلاة_الظهر",
    "jumuah": "#صلاة_الجمعة",
    "asr": "#صلاة_العصر",
    "maghrib": "#صلاة_المغرب",
    "isha": "#صلاة_العشاء",
}

ARABIC_MONTHS = {
    1: "يناير",
    2: "فبراير",
    3: "مارس",
    4: "أبريل",
    5: "مايو",
    6: "يونيو",
    7: "يوليو",
    8: "أغسطس",
    9: "سبتمبر",
    10: "أكتوبر",
    11: "نوفمبر",
    12: "ديسمبر",
}

ARABIC_WEEKDAYS = {
    0: "الإثنين",
    1: "الثلاثاء",
    2: "الأربعاء",
    3: "الخميس",
    4: "الجمعة",
    5: "السبت",
    6: "الأحد",
}


def to_arabic_digits(text: str) -> str:
    return text.translate(ARABIC_DIGITS)


def _dtr(deg: float) -> float:
    return math.radians(deg)


def _rtd(rad: float) -> float:
    return math.degrees(rad)


def _fix_angle(a: float) -> float:
    return a - 360.0 * math.floor(a / 360.0)


def _fix_hour(h: float) -> float:
    return h - 24.0 * math.floor(h / 24.0)


def _julian_date(year: int, month: int, day: int) -> float:
    if month <= 2:
        year -= 1
        month += 12
    a = math.floor(year / 100)
    b = 2 - a + math.floor(a / 4)
    return math.floor(365.25 * (year + 4716)) + math.floor(30.6001 * (month + 1)) + day + b - 1524.5


def _sun_position(jd: float) -> tuple[float, float]:
    """Return (solar declination in degrees, equation of time in hours)."""
    d = jd - 2451545.0
    g = _fix_angle(357.529 + 0.98560028 * d)
    q = _fix_angle(280.459 + 0.98564736 * d)
    l = _fix_angle(q + 1.915 * math.sin(_dtr(g)) + 0.020 * math.sin(_dtr(2 * g)))
    e = 23.439 - 0.00000036 * d
    ra = _rtd(math.atan2(math.cos(_dtr(e)) * math.sin(_dtr(l)), math.cos(_dtr(l)))) / 15.0
    ra = _fix_hour(ra)
    decl = _rtd(math.asin(math.sin(_dtr(e)) * math.sin(_dtr(l))))
    eqt = q / 15.0 - ra
    return decl, eqt


def _mid_day(jd: float, day_fraction: float) -> float:
    _, eqt = _sun_position(jd + day_fraction)
    return _fix_hour(12.0 - eqt)


def _sun_angle_time(jd: float, angle: float, day_fraction: float, lat: float, ccw: bool) -> float:
    decl, _ = _sun_position(jd + day_fraction)
    noon = _mid_day(jd, day_fraction)
    num = -math.sin(_dtr(angle)) - math.sin(_dtr(decl)) * math.sin(_dtr(lat))
    den = math.cos(_dtr(decl)) * math.cos(_dtr(lat))
    val = max(-1.0, min(1.0, num / den))
    t = _rtd(math.acos(val)) / 15.0
    return noon - t if ccw else noon + t


def _asr_time(jd: float, factor: int, day_fraction: float, lat: float) -> float:
    decl, _ = _sun_position(jd + day_fraction)
    angle = -_rtd(math.atan(1.0 / (factor + math.tan(abs(_dtr(lat - decl))))))
    return _sun_angle_time(jd, angle, day_fraction, lat, ccw=False)


def _hours_to_cairo_dt(target_date: dt.date, hours_local: float, tz: ZoneInfo = CAIRO_TZ) -> dt.datetime:
    total_minutes = int(round(hours_local * 60))
    hour = (total_minutes // 60) % 24
    minute = total_minutes % 60
    return dt.datetime(target_date.year, target_date.month, target_date.day, hour, minute, 0, tzinfo=tz)


@dataclass(frozen=True)
class PrayerSlot:
    key: str  # fajr | dhuhr | asr | maghrib | isha
    display_key: str  # same as key, or "jumuah" on Fridays for dhuhr
    name_ar: str
    hashtag: str
    scheduled_dt: dt.datetime
    time_12h_ar: str  # e.g. "٦:٢٩ م"
    time_24h: str  # e.g. "18:29"
    date_ar: str  # e.g. "الجمعة ١ يناير ٢٠٢٧"


def format_time_12h_ar(when: dt.datetime) -> str:
    hour = when.hour
    suffix = "ص" if hour < 12 else "م"
    hour12 = hour % 12
    if hour12 == 0:
        hour12 = 12
    return to_arabic_digits(f"{hour12}:{when.minute:02d}") + f" {suffix}"


def format_date_ar(target_date: dt.date) -> str:
    weekday = ARABIC_WEEKDAYS[target_date.weekday()]
    month = ARABIC_MONTHS[target_date.month]
    return f"{weekday} {to_arabic_digits(str(target_date.day))} {month} {to_arabic_digits(str(target_date.year))}"


def calculate_cairo_prayer_times(
    target_date: dt.date,
    lat: float = CAIRO_LAT,
    lng: float = CAIRO_LNG,
) -> dict[str, PrayerSlot]:
    """Calculate the 5 daily Cairo prayer times using the Egyptian General Authority of Survey method."""
    noon_cairo = dt.datetime(target_date.year, target_date.month, target_date.day, 12, 0, tzinfo=CAIRO_TZ)
    tz_offset_hours = (noon_cairo.utcoffset() or dt.timedelta(hours=2)).total_seconds() / 3600.0

    jd = _julian_date(target_date.year, target_date.month, target_date.day) - lng / (15.0 * 24.0)

    # Initial approximations (in hours) then refine once (standard PrayTimes iterative refinement)
    times = {
        "fajr": 5.0 / 24.0,
        "dhuhr": 12.0 / 24.0,
        "asr": 15.0 / 24.0,
        "maghrib": 18.0 / 24.0,
        "isha": 19.0 / 24.0,
    }
    for _ in range(2):
        fajr = _sun_angle_time(jd, FAJR_ANGLE, times["fajr"], lat, ccw=True)
        dhuhr = _mid_day(jd, times["dhuhr"])
        asr = _asr_time(jd, 1, times["asr"], lat)
        maghrib = _sun_angle_time(jd, SUNRISE_SUNSET_ANGLE, times["maghrib"], lat, ccw=False)
        isha = _sun_angle_time(jd, ISHA_ANGLE, times["isha"], lat, ccw=False)
        times = {
            "fajr": fajr / 24.0,
            "dhuhr": dhuhr / 24.0,
            "asr": asr / 24.0,
            "maghrib": maghrib / 24.0,
            "isha": isha / 24.0,
        }

    # Adjust from solar time to local Cairo civil time
    offset = tz_offset_hours - lng / 15.0
    local_hours = {
        "fajr": fajr + offset,
        "dhuhr": dhuhr + offset,
        "asr": asr + offset,
        "maghrib": maghrib + offset,
        "isha": isha + offset,
    }

    is_friday = target_date.weekday() == 4
    date_ar = format_date_ar(target_date)
    slots: dict[str, PrayerSlot] = {}
    for key in PRAYER_ORDER:
        when = _hours_to_cairo_dt(target_date, local_hours[key])
        display_key = "jumuah" if (key == "dhuhr" and is_friday) else key
        slots[key] = PrayerSlot(
            key=key,
            display_key=display_key,
            name_ar=PRAYER_NAMES_AR[display_key],
            hashtag=PRAYER_HASHTAGS[display_key],
            scheduled_dt=when,
            time_12h_ar=format_time_12h_ar(when),
            time_24h=when.strftime("%H:%M"),
            date_ar=date_ar,
        )
    return slots


if __name__ == "__main__":
    for d in (dt.date(2027, 1, 1), dt.date(2027, 1, 2), dt.date(2027, 1, 10), dt.date(2027, 6, 15)):
        slots = calculate_cairo_prayer_times(d)
        line = " | ".join(f"{k}: {slots[k].time_24h} ({slots[k].time_12h_ar})" for k in PRAYER_ORDER)
        print(f"{d} ({slots['dhuhr'].scheduled_dt.strftime('%z')}): {line}")
