"""Render 1080x1080 Arabic prayer cards with 5 dynamic sky-mood themes.

Uses bundled local Arabic fonts (Amiri, Noto Kufi Arabic, Noto Sans Arabic) and
headless Google Chrome so Arabic ligatures and Quranic tashkeel render cleanly
with zero network dependency.
"""

from __future__ import annotations

import html
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
FONTS_DIR = BASE_DIR / "fonts"

# 5 distinct sky-mood palettes matching each prayer time of day
THEMES: dict[str, dict[str, Any]] = {
    "fajr": {
        "bg": "linear-gradient(175deg, #13193B 0%, #2F2C58 34%, #6D4468 68%, #BA7674 90%, #DFA482 100%)",
        "radial_glow": "radial-gradient(ellipse 85% 42% at 50% 96%, rgba(255, 200, 152, 0.34) 0%, rgba(255, 200, 152, 0) 70%)",
        "card_veil": "rgba(18, 22, 52, 0.30)",
        "border": "#E9C78F",
        "accent": "#F7D9A2",
        "accent_soft": "#F3DFBA",
        "pill_bg": "rgba(255, 232, 198, 0.14)",
        "pill_border": "rgba(247, 217, 162, 0.45)",
        "text_main": "#FFFDF9",
        "text_shadow": "0 3px 18px rgba(15, 16, 40, 0.55)",
        "silhouette": "rgba(18, 18, 42, 0.32)",
        "stars": True,
        "stars_opacity": 0.55,
        "motif": "dawn",
    },
    "dhuhr": {
        "bg": "linear-gradient(175deg, #09354C 0%, #0F5370 40%, #197490 74%, #2B93AA 100%)",
        "radial_glow": "radial-gradient(circle 420px at 50% 10%, rgba(255, 233, 165, 0.24) 0%, rgba(255, 233, 165, 0) 72%)",
        "card_veil": "rgba(7, 36, 52, 0.24)",
        "border": "#ECCF80",
        "accent": "#F9DF92",
        "accent_soft": "#F5E5B8",
        "pill_bg": "rgba(255, 240, 190, 0.14)",
        "pill_border": "rgba(249, 223, 146, 0.45)",
        "text_main": "#FFFFFF",
        "text_shadow": "0 3px 16px rgba(6, 30, 44, 0.48)",
        "silhouette": "rgba(6, 34, 49, 0.28)",
        "stars": False,
        "stars_opacity": 0.0,
        "motif": "midday",
    },
    "asr": {
        "bg": "linear-gradient(175deg, #321E18 0%, #5B3321 36%, #8F522B 70%, #C47F3B 92%, #DDA156 100%)",
        "radial_glow": "radial-gradient(circle 460px at 80% 18%, rgba(255, 212, 130, 0.28) 0%, rgba(255, 212, 130, 0) 70%)",
        "card_veil": "rgba(42, 22, 14, 0.26)",
        "border": "#F0CB82",
        "accent": "#FCE09E",
        "accent_soft": "#F7E5BC",
        "pill_bg": "rgba(255, 230, 170, 0.15)",
        "pill_border": "rgba(252, 224, 158, 0.46)",
        "text_main": "#FFFDF8",
        "text_shadow": "0 3px 18px rgba(34, 16, 9, 0.55)",
        "silhouette": "rgba(38, 19, 12, 0.34)",
        "stars": False,
        "stars_opacity": 0.0,
        "motif": "afternoon",
    },
    "maghrib": {
        "bg": "linear-gradient(175deg, #16132E 0%, #3E1F3F 34%, #823640 66%, #C3603D 88%, #E1904C 100%)",
        "radial_glow": "radial-gradient(ellipse 90% 42% at 50% 96%, rgba(255, 170, 96, 0.36) 0%, rgba(255, 170, 96, 0) 70%)",
        "card_veil": "rgba(20, 14, 38, 0.28)",
        "border": "#ECC47B",
        "accent": "#F8D58E",
        "accent_soft": "#F5DFB6",
        "pill_bg": "rgba(255, 220, 160, 0.14)",
        "pill_border": "rgba(248, 213, 142, 0.45)",
        "text_main": "#FFFDF9",
        "text_shadow": "0 3px 18px rgba(18, 11, 30, 0.58)",
        "silhouette": "rgba(19, 11, 32, 0.38)",
        "stars": True,
        "stars_opacity": 0.38,
        "motif": "sunset",
    },
    "isha": {
        "bg": "linear-gradient(175deg, #071022 0%, #0D1C38 45%, #162B50 85%, #1C355E 100%)",
        "radial_glow": "radial-gradient(circle 340px at 22% 24%, rgba(242, 181, 88, 0.20) 0%, rgba(242, 181, 88, 0) 70%)",
        "card_veil": "rgba(8, 16, 34, 0.18)",
        "border": "#D9B96B",
        "accent": "#EED07E",
        "accent_soft": "#E9D9AA",
        "pill_bg": "rgba(238, 208, 126, 0.12)",
        "pill_border": "rgba(238, 208, 126, 0.42)",
        "text_main": "#FCFBF7",
        "text_shadow": "0 3px 18px rgba(4, 10, 24, 0.65)",
        "silhouette": "rgba(5, 11, 24, 0.40)",
        "stars": True,
        "stars_opacity": 0.78,
        "motif": "night",
    },
}


def _choose_font_size(text: str) -> tuple[int, float]:
    n = len(text)
    if n <= 36:
        return 62, 1.95
    if n <= 62:
        return 54, 1.95
    if n <= 92:
        return 48, 1.95
    if n <= 125:
        return 43, 1.92
    return 39, 1.88


def _stars_svg(opacity: float) -> str:
    if opacity <= 0:
        return ""
    coords = [
        (110, 120, 2.0), (190, 95, 1.4), (270, 165, 1.8), (340, 105, 1.2),
        (430, 140, 1.5), (560, 95, 1.7), (645, 130, 1.2), (735, 92, 2.1),
        (825, 145, 1.5), (925, 112, 1.9), (960, 195, 1.4), (145, 255, 1.3),
        (290, 280, 1.2), (790, 260, 1.6), (915, 290, 1.3), (125, 420, 1.2),
        (950, 440, 1.4), (165, 620, 1.1), (920, 610, 1.2), (485, 115, 1.3),
        (600, 175, 1.1), (380, 220, 1.4), (880, 215, 1.8), (225, 195, 1.5),
    ]
    circles = "".join(
        f'<circle cx="{x}" cy="{y}" r="{r}" fill="#FFF7DF" opacity="{min(1.0, opacity * (0.65 + (i % 4) * 0.12)):.2f}"/>'
        for i, (x, y, r) in enumerate(coords)
    )
    return f'<svg class="bg-stars" viewBox="0 0 1080 1080" xmlns="http://www.w3.org/2000/svg">{circles}</svg>'


def _lantern_svg(accent: str) -> str:
    return f"""
    <svg class="lantern-svg" viewBox="0 0 150 265" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <radialGradient id="lglow" cx="50%" cy="62%" r="50%">
          <stop offset="0%" stop-color="#FFD479" stop-opacity="0.58"/>
          <stop offset="55%" stop-color="#F2A44D" stop-opacity="0.22"/>
          <stop offset="100%" stop-color="#F2A44D" stop-opacity="0"/>
        </radialGradient>
        <linearGradient id="lbody" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#F9D98C"/>
          <stop offset="55%" stop-color="#E59B49"/>
          <stop offset="100%" stop-color="#BE6933"/>
        </linearGradient>
      </defs>
      <circle cx="75" cy="168" r="74" fill="url(#lglow)"/>
      <line x1="75" y1="0" x2="75" y2="62" stroke="{accent}" stroke-width="3"/>
      <circle cx="75" cy="69" r="8" fill="none" stroke="{accent}" stroke-width="3"/>
      <path d="M52 96 C52 81, 98 81, 98 96 Z" fill="{accent}"/>
      <path d="M40 108 C40 93, 110 93, 110 108 Z" fill="url(#lbody)" stroke="{accent}" stroke-width="1.8"/>
      <polygon points="40,108 110,108 102,208 48,208" fill="url(#lbody)" stroke="{accent}" stroke-width="2"/>
      <line x1="60" y1="112" x2="62" y2="204" stroke="#FFF4D0" stroke-opacity="0.52" stroke-width="1.8"/>
      <line x1="90" y1="112" x2="88" y2="204" stroke="#FFF4D0" stroke-opacity="0.52" stroke-width="1.8"/>
      <polygon points="48,208 102,208 94,224 56,224" fill="#B55F2C" stroke="{accent}" stroke-width="1.6"/>
      <line x1="75" y1="224" x2="75" y2="236" stroke="{accent}" stroke-width="2.5"/>
      <circle cx="75" cy="240" r="5" fill="{accent}"/>
    </svg>
    """


def _crescent_svg(accent: str) -> str:
    return f"""
    <svg class="celestial-svg" viewBox="0 0 130 130" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <linearGradient id="cgrad" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#FFF2C2"/>
          <stop offset="100%" stop-color="{accent}"/>
        </linearGradient>
      </defs>
      <path d="M74 16 C43 18, 22 44, 24 75 C26 105, 52 125, 84 121 C97 119, 108 113, 115 104 C99 109, 82 104, 71 91 C57 74, 59 47, 74 30 C79 25, 85 20, 91 17 C85 16, 80 16, 74 16 Z" fill="url(#cgrad)"/>
      <path d="M101 34 L103.5 41.5 L111 44 L103.5 46.5 L101 54 L98.5 46.5 L91 44 L98.5 41.5 Z" fill="#FFF4CC" opacity="0.9"/>
    </svg>
    """


def _sun_rosette_svg(accent: str, warm: bool = False) -> str:
    core = "#FFE49E" if not warm else "#FFD07B"
    return f"""
    <svg class="celestial-svg sun-svg" viewBox="0 0 140 140" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <radialGradient id="sglow" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stop-color="{core}" stop-opacity="0.55"/>
          <stop offset="65%" stop-color="{accent}" stop-opacity="0.16"/>
          <stop offset="100%" stop-color="{accent}" stop-opacity="0"/>
        </radialGradient>
      </defs>
      <circle cx="70" cy="70" r="66" fill="url(#sglow)"/>
      <g transform="translate(70,70)" fill="none" stroke="{accent}" stroke-width="2">
        <rect x="-26" y="-26" width="52" height="52" rx="3" opacity="0.85"/>
        <rect x="-26" y="-26" width="52" height="52" rx="3" transform="rotate(45)" opacity="0.85"/>
        <circle r="19" fill="{core}" fill-opacity="0.92" stroke="{accent}" stroke-width="2"/>
        <circle r="39" stroke-dasharray="3 7" opacity="0.6"/>
      </g>
    </svg>
    """


def _mosque_silhouette_svg(fill_color: str) -> str:
    return f"""
    <svg class="mosque-bg" viewBox="0 0 1080 185" preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg">
      <path d="
        M0,185 L0,145 L45,145 L45,120 Q72,96 99,120 L99,145
        L140,145 L140,78 L149,54 L158,78 L158,145
        L195,145 L195,130 Q245,86 295,130 L295,145
        L355,145 L355,122 Q415,62 475,122 L475,145
        L515,145 L515,112 Q540,90 565,112 L565,145
        L605,145 L605,122 Q665,62 725,122 L725,145
        L785,145 L785,130 Q835,86 885,130 L885,145
        L922,145 L922,78 L931,54 L940,78 L940,145
        L981,145 L981,120 Q1008,96 1035,120 L1035,145
        L1080,145 L1080,185 Z"
        fill="{fill_color}"/>
    </svg>
    """


def _build_html(
    *,
    prayer_key: str,
    prayer_name_ar: str,
    time_12h_ar: str,
    date_ar: str,
    kind: str,
    card_text: str,
    source: str,
) -> str:
    theme = THEMES.get(prayer_key, THEMES["isha"])
    font_size, line_height = _choose_font_size(card_text)

    # Keep Quranic waqf signs attached to the preceding word so they never orphan at line edges
    safe_text = html.escape(card_text).replace(" ۖ", "\u00A0ۖ").replace(" ۚ", "\u00A0ۚ")
    if kind == "quran":
        quote_html = f'<span class="orn-bracket">﴿</span> {safe_text} <span class="orn-bracket">﴾</span>'
        body_font = "'Amiri', serif"
    else:
        quote_html = f'<span class="orn-bracket">«</span> {safe_text} <span class="orn-bracket">»</span>'
        body_font = "'Amiri', serif"

    left_decor = _lantern_svg(theme["accent"])
    if theme["motif"] in ("midday", "afternoon"):
        right_decor = _sun_rosette_svg(theme["accent"], warm=(theme["motif"] == "afternoon"))
    else:
        right_decor = _crescent_svg(theme["accent"])

    amiri_reg = (FONTS_DIR / "Amiri-Regular.ttf").as_uri()
    amiri_bold = (FONTS_DIR / "Amiri-Bold.ttf").as_uri()
    kufi_reg = (FONTS_DIR / "NotoKufiArabic-Regular.ttf").as_uri()
    kufi_bold = (FONTS_DIR / "NotoKufiArabic-Bold.ttf").as_uri()
    sans_reg = (FONTS_DIR / "NotoSansArabic-Regular.ttf").as_uri()

    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8"/>
<style>
  @font-face {{
    font-family: 'Amiri';
    src: url('{amiri_reg}') format('truetype');
    font-weight: 400;
  }}
  @font-face {{
    font-family: 'Amiri';
    src: url('{amiri_bold}') format('truetype');
    font-weight: 700;
  }}
  @font-face {{
    font-family: 'Noto Kufi Arabic';
    src: url('{kufi_reg}') format('truetype');
    font-weight: 400;
  }}
  @font-face {{
    font-family: 'Noto Kufi Arabic';
    src: url('{kufi_bold}') format('truetype');
    font-weight: 700;
  }}
  @font-face {{
    font-family: 'Noto Sans Arabic';
    src: url('{sans_reg}') format('truetype');
    font-weight: 400;
  }}

  * {{
    box-sizing: border-box;
    margin: 0;
    padding: 0;
  }}

  html, body {{
    width: 1080px;
    height: 1080px;
    overflow: hidden;
    background: {theme['bg']};
    font-family: 'Noto Sans Arabic', sans-serif;
  }}

  .canvas {{
    position: relative;
    width: 1080px;
    height: 1080px;
    background: {theme['radial_glow']}, {theme['bg']};
    overflow: hidden;
  }}

  .bg-stars {{
    position: absolute;
    inset: 0;
    width: 1080px;
    height: 1080px;
    pointer-events: none;
  }}

  .mosque-bg {{
    position: absolute;
    left: 44px;
    right: 44px;
    bottom: 44px;
    width: 992px;
    height: 170px;
    pointer-events: none;
    border-radius: 0 0 28px 28px;
  }}

  /* Subtle geometric watermark */
  .geo-watermark {{
    position: absolute;
    inset: 0;
    opacity: 0.055;
    background-image:
      radial-gradient(circle at 50% 50%, transparent 52%, {theme['accent']} 53%, transparent 55%),
      radial-gradient(circle at 0% 0%, transparent 52%, {theme['accent']} 53%, transparent 55%);
    background-size: 120px 120px;
    pointer-events: none;
  }}

  .outer-frame {{
    position: absolute;
    inset: 42px;
    border: 2.2px solid {theme['border']};
    border-radius: 30px;
    background: {theme['card_veil']};
    box-shadow: inset 0 0 60px rgba(0, 0, 0, 0.14);
  }}

  .inner-frame {{
    position: absolute;
    inset: 54px;
    border: 1px solid {theme['border']};
    border-radius: 22px;
    opacity: 0.42;
    pointer-events: none;
  }}

  .lantern-svg {{
    position: absolute;
    top: 42px;
    left: 112px;
    width: 138px;
    height: 245px;
    z-index: 4;
  }}

  .celestial-svg {{
    position: absolute;
    top: 86px;
    right: 112px;
    width: 122px;
    height: 122px;
    z-index: 4;
  }}

  .celestial-svg.sun-svg {{
    top: 78px;
    right: 102px;
    width: 138px;
    height: 138px;
  }}

  .content {{
    position: relative;
    z-index: 5;
    width: 100%;
    height: 100%;
    padding: 96px 104px 76px 104px;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: space-between;
    text-align: center;
  }}

  .header {{
    display: flex;
    flex-direction: column;
    align-items: center;
    width: 100%;
    padding-top: 22px;
  }}

  .prayer-title {{
    font-family: 'Noto Kufi Arabic', sans-serif;
    font-weight: 700;
    font-size: 64px;
    line-height: 1.3;
    color: {theme['accent']};
    text-shadow: 0 4px 20px rgba(0, 0, 0, 0.32);
    letter-spacing: 0.3px;
  }}

  .time-pill {{
    margin-top: 16px;
    display: inline-flex;
    align-items: center;
    gap: 14px;
    padding: 8px 30px;
    border-radius: 999px;
    background: {theme['pill_bg']};
    border: 1.4px solid {theme['pill_border']};
    font-family: 'Noto Kufi Arabic', sans-serif;
    font-size: 26px;
    font-weight: 400;
    color: {theme['text_main']};
  }}

  .time-pill .time-strong {{
    font-weight: 700;
    color: {theme['accent']};
    font-size: 30px;
  }}

  .time-pill .dot {{
    color: {theme['accent']};
    opacity: 0.8;
  }}

  .divider {{
    margin-top: 26px;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 14px;
    width: 420px;
  }}

  .divider .line {{
    flex: 1;
    height: 1.5px;
    background: linear-gradient(90deg, transparent, {theme['border']}, transparent);
  }}

  .divider .diamond {{
    width: 11px;
    height: 11px;
    border: 2px solid {theme['accent']};
    transform: rotate(45deg);
  }}

  .body-zone {{
    flex: 1;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    width: 100%;
    padding: 18px 18px 10px 18px;
  }}

  .quote {{
    font-family: {body_font};
    font-weight: 700;
    font-size: {font_size}px;
    line-height: {line_height};
    color: {theme['text_main']};
    text-shadow: {theme['text_shadow']};
    max-width: 850px;
    word-spacing: 2px;
  }}

  .orn-bracket {{
    color: {theme['accent']};
    font-weight: 400;
  }}

  .source-wrap {{
    margin-top: 26px;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 10px;
  }}

  .source-line {{
    width: 96px;
    height: 1.5px;
    background: {theme['border']};
    opacity: 0.72;
  }}

  .source-text {{
    font-family: 'Noto Sans Arabic', sans-serif;
    font-size: 27px;
    color: {theme['accent_soft']};
    opacity: 0.94;
  }}

  .footer {{
    width: 100%;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 14px;
    padding-bottom: 4px;
  }}

  .footer-line {{
    width: 560px;
    height: 1.4px;
    background: linear-gradient(90deg, transparent, {theme['border']}, transparent);
    opacity: 0.85;
  }}

  .footer-row {{
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 18px;
    font-family: 'Noto Kufi Arabic', sans-serif;
  }}

  .brand {{
    font-size: 31px;
    font-weight: 700;
    color: {theme['accent']};
    text-shadow: 0 2px 10px rgba(0, 0, 0, 0.35);
  }}

  .date-sep {{
    color: {theme['accent']};
    opacity: 0.65;
    font-size: 22px;
  }}

  .date-label {{
    font-size: 21px;
    color: {theme['accent_soft']};
    opacity: 0.9;
  }}
</style>
</head>
<body>
  <div class="canvas">
    <div class="geo-watermark"></div>
    {_stars_svg(theme['stars_opacity'])}
    {_mosque_silhouette_svg(theme['silhouette'])}
    <div class="outer-frame"></div>
    <div class="inner-frame"></div>
    {left_decor}
    {right_decor}

    <div class="content">
      <div class="header">
        <div class="prayer-title">{html.escape(prayer_name_ar)}</div>
        <div class="time-pill">
          <span class="time-strong">{html.escape(time_12h_ar)}</span>
          <span class="dot">•</span>
          <span>بتوقيت القاهرة</span>
        </div>
        <div class="divider">
          <div class="line"></div>
          <div class="diamond"></div>
          <div class="line"></div>
        </div>
      </div>

      <div class="body-zone">
        <div class="quote">{quote_html}</div>
        <div class="source-wrap">
          <div class="source-line"></div>
          <div class="source-text">{html.escape(source)}</div>
        </div>
      </div>

      <div class="footer">
        <div class="footer-line"></div>
        <div class="footer-row">
          <span class="brand">الراسخون في العلم</span>
          <span class="date-sep">|</span>
          <span class="date-label">{html.escape(date_ar)}</span>
        </div>
      </div>
    </div>
  </div>
</body>
</html>
"""


def _find_chrome() -> str:
    for candidate in ("google-chrome", "chromium", "chromium-browser"):
        found = shutil.which(candidate)
        if found:
            return found
    raise RuntimeError("No Chrome/Chromium binary found on PATH to render prayer cards.")


def render_prayer_card(
    *,
    output_path: str | Path,
    prayer_key: str,
    prayer_name_ar: str,
    time_12h_ar: str,
    date_ar: str,
    kind: str,
    card_text: str,
    source: str,
) -> Path:
    """Render a 1080x1080 prayer card PNG to output_path."""
    out = Path(output_path).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    html_str = _build_html(
        prayer_key=prayer_key,
        prayer_name_ar=prayer_name_ar,
        time_12h_ar=time_12h_ar,
        date_ar=date_ar,
        kind=kind,
        card_text=card_text,
        source=source,
    )
    chrome = _find_chrome()
    with tempfile.TemporaryDirectory(prefix="prayer_card_") as tmpdir:
        html_file = Path(tmpdir) / "card.html"
        html_file.write_text(html_str, encoding="utf-8")
        cmd = [
            chrome,
            "--headless=new",
            "--no-sandbox",
            "--disable-gpu",
            "--disable-dev-shm-usage",
            "--hide-scrollbars",
            "--force-device-scale-factor=1",
            "--window-size=1080,1080",
            f"--screenshot={out}",
            html_file.as_uri(),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if res.returncode != 0 or not out.exists():
            raise RuntimeError(
                f"Chrome failed to render card (code {res.returncode}): {res.stderr.strip()}"
            )
    return out
