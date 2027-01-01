---
name: video-design-system
description: Smart creative director and style-routing skill for creating Islamic videos and Reels for الراسخون في العلم. Use whenever the user asks to plan, script, design, generate, edit, or montage a video/Reel/animation (using Google Flow credits, Nano Banana/generated images + FFmpeg motion montage, or a hybrid workflow). Selects the best visual style among the 6 reference styles in design_system/DESIGN_SYSTEM.md, picks sky mood, Arabic font pairing, color palette, and production track to optimize Google Flow monthly credits, references the saved style images for consistency, and prepares final Reels for Drive archiving and Facebook/Instagram publishing.
---

# Video Design System & Smart Style Router (الراسخون في العلم)

Before planning, generating images, writing prompts, or editing any video/Reel for **الراسخون في العلم**, read:
- `design_system/DESIGN_SYSTEM.md`
- `design_system/styles.json`

And inspect the matching reference image(s) inside `design_system/references/` so every visual matches our established identity.

> **Hard rule:** NEVER propose or generate whiteboard sketches, black-and-white stick figures, or empty plain white backgrounds. Always build colorful Islamic worlds with sky, architecture, warm lighting, and visual motion.

## Step 1 — Smart Style & Track Routing (Think First, Then Recommend)

Classify the user's video request by topic, emotion, format (`9:16` Reel default vs `16:9`), duration, and motion need, then pick the best option using this routing table:

| Video Type / Topic | Recommended Style | Sky Mood | Font Pairing | Recommended Production Track |
| :--- | :--- | :--- | :--- | :--- |
| Everyday moral story, family, neighbors, kindness | **01 — `storybook_2d`** | `sunset` / `day` | A (`Amiri`) | **Hybrid** (Flow hook + Nano Banana scenes) |
| Upbeat viral Reel, youth/family tips, practical habit | **02 — `soft_3d`** | `day` | B (`Noto Kufi`) | **Google Flow** (or **Hybrid** if conserving credits) |
| Reflection (tadabbur), simplified fiqh, special series | **03 — `papercut`** | `night` / `dawn` | A (`Amiri`) | **Nano Banana Motion Stills** (0 Flow credits) |
| Structured explainer, steps, fiqh rules, transactions | **04 — `isometric`** | `day` | B (`Noto Kufi`) | **Nano Banana Motion Stills** (0 Flow credits) |
| Seerah, Islamic history, scholar biography, deep sermon | **05 — `painterly_25d`** | `sunset` / `night` | A (`Amiri`) | **Hybrid** (1 Flow atmospheric shot + 2.5D stills) |
| Quran verses, adhkar, dua, Friday reflections | **06 — `golden_hour`** | `dawn` / `sunset` | C (`Lateef`) | **Nano Banana Motion Stills** (0 Flow credits) |

### Google Flow Credit Conservation Rules (Google AI Pro: 1,000/mo + 50/day)
- **Omni Flash 1.2 rates in Flow:** `720p` = **3 credits/sec** (up to 10s; e.g., `8s` = 24 credits, `10s` = 30 credits ≈ **33 clips/month**); `360p` draft = **1 credit/sec**.
- Ask/check whether the video genuinely needs **full character/world animation** (walking, hand gestures, splashing water, camera orbit).
  - If **NO** → recommend **Track B: Nano Banana / Motion Stills + FFmpeg Montage** (**0 Flow credits!**).
  - If **partially** (most daily Reels!) → recommend **Track C: Smart Hybrid** (1–2 short Flow clips for the 3–6s Hook / hero action ≈ 12–24 credits + Nano Banana Motion Stills for remaining scenes).
  - If **YES throughout** (flagship story Reel) → recommend **Track A: Google Flow** (break into ≤10s shots, estimate total credits, remind user they can test cheaply at `360p` first).
- Track credit estimates explicitly in every production proposal so the user can pace their 33-clip/month Pro allowance.

## Step 2 — Present a Compact Proposal Before Generating
Before generating scenes or final prompts, output a concise Arabic recommendation block covering:
1. **الأسلوب المقترح** (رقم + اسم من الـ ٦، مع سبب الاختيار، وذكر لو يُستحسن دمج أسلوب ثانٍ).
2. **جو السماء والإضاءة** (`فجر` / `نهار` / `غروب` / `ليل` — مرجع `sky_moods_4times.jpg`).
3. **الخط والباليت** (`أ` / `ب` / `ج` من `styles.json`).
4. **مسار الإنتاج وتكلفة كريديت Flow المتوقعة** (`Flow فقط` / `Nano Banana + مونتاج FFmpeg (0 كريديت)` / `هجين ذكي`).
5. **تقسيم المشاهد المختصر** (بإيقاع تغيير بصري كل ٣–٥ ثوانٍ).

Wait for user confirmation/tweaks when proposing a new concept or when spending Flow credits. If the user explicitly asked to proceed directly with a chosen style, execute right away.

## Step 3 — Use Saved References Strictly
- Always inspect and pass/mirror the exact reference image (`design_system/references/<slug>.jpg`, plus `character_motion_poses.jpg` for recurring characters and `sky_moods_4times.jpg` for time-of-day shifts).
- Reuse the style's `prompt_anchor` from `design_system/styles.json` across every scene so lighting, textures, and proportions stay cohesive.
- **Islamic & text safety:**
  - Modest everyday characters only; never depict Prophets' or Sahaba faces (use architecture, light, landscape, or back-view silhouettes for historical storytelling).
  - Always include `zero text, zero watermarks` in image/video prompts. **NEVER rely on AI-generated Arabic text inside images/video** — burn verified Quranic verses, hadith, and captions via `ffmpeg`/HTML overlay using real installed Arabic fonts (`Amiri`, `Noto Kufi Arabic`, `Lateef`, `Noto Sans Arabic`).

## Step 3.5 — Voiceover Script & Prompt Handoff (Mandatory — NEVER Generate Voiceover Yourself!)
> **Hard rule:** The agent **must NOT** generate, synthesize, or record the voiceover audio (no TTS generation). The user always generates/records the audio externally and sends back the audio file (`.mp3`, `.wav`, `.m4a`, etc.).

For **every** video (regardless of Track A, B, or C), always deliver a **single ready-to-copy Voiceover Prompt & Script block** structured as follows:
1. **وصف الصوت المطلوب (في بداية البرومبت مباشرة):** تحديد خامة الصوت (رجالي/نسائي، دافئ/وقور/حماسي/هادئ)، الفئة العمرية التقريبية، اللهجة أو الفصحى، النبرة والمشاعر، سرعة الإلقاء، وجود/عدم وجود موسيقى أو مؤثرات في التسجيل (عادة: `صوت صافٍ بدون موسيقى أو صدى مبالغ فيه`).
2. **مدة الريكورد المطلوبة:** المدة الإجمالية الدقيقة المستهدفة (مثلاً `30 ثانية ± 2ث`) مع توزيع زمني سريع لكل فقرة/مشهد ليتطابق مع المونتاج.
3. **الاسكريبت الكامل الجاهز للقراءة:** النص العربي مضبوطاً بالتشكيل عند الحاجة لتفادي أخطاء النطق، مع علامات الوقفات الطبيعية (`[وقفة 0.5ث]` / `[وقفة 1ث]`) ونبرة الكلمات المفتاحية.

Once the user sends back the audio file (in chat or via Drive), the agent inspects its exact duration (`ffprobe`), optionally trims silence / normalizes loudness (`loudnorm`), adjusts visual scene durations and RTL Arabic captions to match the real spoken timing, and merges the audio onto the final video via `ffmpeg`.

## Step 4 — Execution by Track

### Track A — Google Flow Production Pack
1. Give the user a numbered shot table (`Shot #`, `Duration`, `Aspect Ratio`, `Est. Credits @ 720p`, `Reference Image to upload`).
2. Provide clean copy-paste English prompts tailored for **Omni Flash 1.2** in Flow (mention `single continuous shot`, `no text`, `no dialogue` unless native speech is desired, and describe motion clearly: character, sky, lanterns/foliage, camera).
3. If helpful, generate matching **first-frame key images** here first so the user uploads exact style-locked starting frames into Flow.
4. Deliver the **Voiceover Prompt & Script block** (Step 3.5) so the user can generate the audio in parallel and return the audio file (`.mp3` / `.wav` / `.m4a`).
5. Ask the user to save the downloaded `.mp4` clips (and audio file, if large) into the Google Drive videos folder (`1i9xlqxE298nOrs446FY0qqJFQA5bvHB8`) or upload them into chat.
6. Once received, download from Drive (`gdrive readonly download`), stitch/edit with `ffmpeg`, attach/sync the user's voiceover file and safe-zone RTL Arabic captions, and archive the final `.mp4` to Drive.

### Track B — Nano Banana / Motion Stills + FFmpeg Montage (0 Flow Credits)
1. Deliver the **Voiceover Prompt & Script block** (Step 3.5) and wait for the user's audio file (or build the silent visual timeline ready to sync as soon as the audio arrives — **never generate TTS audio yourself**).
2. Generate cohesive scene images in the exact target aspect ratio (`9:16` for Reels, `16:9` for landscape) using the chosen reference image and `prompt_anchor`.
3. Verify `ffmpeg` and Arabic fonts (`fonts-noto-core`, `fonts-hosny-amiri`, `fonts-sil-lateef`) are installed before rendering.
4. Render smooth, lively motion — **never a raw frozen slideshow**:
   - Gentle Ken Burns zoom-in / zoom-out / horizontal pan (`3–5s` pacing per shot).
   - Smooth crossfades or warm light-transition dissolves between scenes.
   - Optional sky/lighting progression across scenes (e.g., Dawn → Day → Sunset → Night).
   - Clean, high-contrast RTL Arabic captions rendered sharply in the `9:16` safe zone (leaving bottom ~15–18% clear for Facebook/Instagram buttons), timed to the user's actual audio file.
   - Attach and sync the user-provided voiceover file (`mp3`/`wav`/`m4a`, normalized via `ffmpeg`).

### Track C — Smart Hybrid
Combine **Track A** (1–2 key Flow `.mp4` clips for the Hook or peak character action) with **Track B** (cohesive Nano Banana Motion Stills for supporting, reflective, or closing shots), matching color grading, frame rate (`24` or `30 fps`), and resolution (`720x1280` or `1080x1920`) seamlessly inside `ffmpeg`, timed to the user-provided voiceover file from Step 3.5.

## Step 5 — Archive & Publish
- Upload every completed final video to the shared Google Drive folder (`1i9xlqxE298nOrs446FY0qqJFQA5bvHB8`):
  `gdrive mutate upload /path/to/final.mp4 --parent 1i9xlqxE298nOrs446FY0qqJFQA5bvHB8`
- Delegate publishing/scheduling to the **`facebook-page-publisher`** skill (confirm with user before publishing live!).
