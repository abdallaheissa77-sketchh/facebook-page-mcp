# نظام التصميم البصري والأنيميشن — الراسخون في العلم

هذا المستند هو **المرجع الرسمي الوحيد (Single Source of Truth)** لكل فيديوهات وريلز مشروع **الراسخون في العلم**.
بدلاً من الاعتماد على شكل واحد جامد أو أسلوب السبورة البيضاء، يضم النظام **٦ أساليب بصرية كاملة** مع صورها المرجعية، لكي يختار الـ Agent تلقائياً الأسلوب الأنسب لموضوع كل فيديو (أو يدمج بين أسلوبين) ويعرض ترشيحه للمستخدم قبل الإنتاج.

> **قاعدة ثابتة:** لا نستخدم أسلوب السبورة البيضاء أو الرسومات الخطية الصامتة. كل فيديو يجب أن يحمل **عالماً ملوّناً، سماء وإضاءة، بيئة إسلامية، وحركة بصرية مستمرة**.

---

## ١. المراجع البصرية المحفوظة (`design_system/references/`)

| الملف | الوصف | الاستخدام |
| :--- | :--- | :--- |
| [`01_storybook_2d.jpg`](references/01_storybook_2d.jpg) | كرتون 2D قصصي دافئ | مرجع أسلوب القصص والمواقف اليومية |
| [`02_soft_3d.jpg`](references/02_soft_3d.jpg) | عالم ثلاثي الأبعاد ناعم (3D) | مرجع ريلز الانتشار السريع والمواقف المبهجة |
| [`03_papercut.jpg`](references/03_papercut.jpg) | الطبقات الورقية البارزة (Parallax) | مرجع الهوية الفنية الفريدة والتدبّر |
| [`04_isometric.jpg`](references/04_isometric.jpg) | موشن جرافيك أيزومتريك معاصر | مرجع الشروحات، الفقه، والسلاسل التعليمية |
| [`05_painterly_25d.jpg`](references/05_painterly_25d.jpg) | لوحات سينمائية متحركة (2.5D) | مرجع السيرة والتاريخ الإسلامي والمواعظ |
| [`06_golden_hour.jpg`](references/06_golden_hour.jpg) | أجواء الفجر والغروب الروحانية | مرجع الآيات والأذكار والرقائق والخواطر |
| [`sky_moods_4times.jpg`](references/sky_moods_4times.jpg) | نفس الشارع في ٤ أوقات (فجر / نهار / غروب / ليل) | مرجع تغيير السماء والإضاءة لإعادة استخدام البيئات |
| [`character_motion_poses.jpg`](references/character_motion_poses.jpg) | ٤ وضعيات حركة لنفس الشخصية | مرجع تناسق الشخصية (ترحيب، مشي، شرح، تأمل) |
| [`reel_storyboard_example.jpg`](references/reel_storyboard_example.jpg) | ستوري بورد ريلز عمودي `9:16` من ٤ لقطات | مرجع تتابع القصة ومناطق الكابشن الآمنة |
| [`cover_brand_art.jpg`](references/cover_brand_art.jpg) | خلفية الغلاف والهوية (زمردي وذهبي) | مرجع البطاقات والأغلفة والعروض التقديمية |

---

## ٢. كتالوج الأساليب الستة + قوالب الـ Prompt

### ٠١ — كرتون 2D قصصي دافئ (`storybook_2d`)
- **المرجع:** `design_system/references/01_storybook_2d.jpg`
- **الأنسب لـ:** القصص الاجتماعية، المواقف الحياتية اليومية، بر الوالدين، الجيرة، الأخلاق.
- **الألوان الأساسية:** `#E9A95B` • `#2B747E` • `#D59B68` • `#263E5B` • `#F6E6CB`
- **المسار الافتراضي:** الهجين الذكي (`hybrid`) أو Google Flow للقطات البطلة.
- **الحركة:** شخصية تتنفس وترمش وتلوّح وتمشي بين البيوت + سحب وطيور + فوانيس ونخيل تهتز + Zoom/Pan ناعم.
- **الخط المقترح:** **(أ)** `Amiri` + `Noto Sans Arabic`.
- **Prompt Anchor (لـ Nano Banana / Google Flow):**
  > `Warm vibrant 2D cel-shaded storybook animated film still with rich Islamic architecture aesthetic, carved mashrabiya wooden balconies, sand-colored plaster houses, turquoise arched doors, hanging brass lanterns, warm golden lighting, expressive modestly dressed everyday Muslim character, soft drifting clouds, gentle floating dust motes, zero text, zero watermarks.`

### ٠٢ — عالم ثلاثي الأبعاد ناعم (`soft_3d`)
- **المرجع:** `design_system/references/02_soft_3d.jpg`
- **الأنسب لـ:** الريلز الشبابية والعائلية ذات الانتشار الواسع، النصائح العملية المبهجة، المحتوى الخاطف للعين.
- **الألوان الأساسية:** `#56A9D6` • `#F0CAA1` • `#347D6C` • `#C25C89` • `#849668`
- **المسار الافتراضي:** Google Flow (`google_flow`) للقطة الـ Hook والمشي، مع صور Nano Banana مساندة عند الحاجة.
- **الحركة:** مشي كامل (Walk Cycle)، تعابير وجه حيوية، تدفّق النافورة، سحب ثلاثية الأبعاد، ودوران كاميرا Orbit.
- **الخط المقترح:** **(ب)** `Noto Kufi Arabic` + `Noto Sans Arabic`.
- **Prompt Anchor:**
  > `Stylized soft 3D animated film still (tactile matte clay and smooth painted textures, global illumination), sunlit Islamic courtyard street with pastel-sand houses, glazed emerald and cobalt tile arches, olive and palm trees, octagonal stone fountain, puffy 3D clouds in vibrant azure sky, friendly modestly dressed everyday Muslim character gesturing cheerfully, shallow cinematic depth of field, zero text, zero watermarks.`

### ٠٣ — فن الطبقات الورقية البارزة (`papercut`)
- **المرجع:** `design_system/references/03_papercut.jpg`
- **الأنسب لـ:** التدبّر، الفقه المبسّط، سلاسل رمضان والمواسم الخاصة، وبناء هوية بصرية نادرة لا تشبه أحداً.
- **الألوان الأساسية:** `#173E63` • `#D8AF52` • `#2C7A8C` • `#E5CDA0` • `#F3A947`
- **المسار الافتراضي:** Nano Banana Motion Stills (`nano_banana_motion`) مع طبقات Zoom/Parallax، ويمكن تطعيم الافتتاحية بلقطة Flow قصيرة.
- **الحركة:** عمق بين الطبقات (Parallax)، إضاءة الشبابيك تدريجياً، هلال وفانوس متوهج، وانتقال كصفحات كتاب مجسّم.
- **الخط المقترح:** **(أ)** `Amiri` + `Noto Sans Arabic`.
- **Prompt Anchor:**
  > `Multi-layered cut-paper craft diorama art with realistic soft directional drop shadows between textured cardstock layers, deep twilight indigo sky with star perforations and gold foil crescent moon, scalloped Islamic arches, stacked desert town houses with glowing warm amber cut-out windows, date palm silhouettes, modest traveler silhouette holding a glowing lantern on a curved footpath, royal blue teal gold and cream cardstock palette, zero text, zero watermarks.`

### ٠٤ — موشن جرافيك أيزومتريك معاصر (`isometric`)
- **المرجع:** `design_system/references/04_isometric.jpg`
- **الأنسب لـ:** شرح الأحكام والفقه، الخطوات العملية (٣ خطوات / ٥ قواعد)، المعاملات، المفاهيم المنظّمة.
- **الألوان الأساسية:** `#3BA9A4` • `#90D1D3` • `#DC7F4D` • `#F2DFBB` • `#CFA44D`
- **المسار الافتراضي:** Nano Banana Motion Stills (`nano_banana_motion`) مع تقريب ذكي بين مناطق الحيّ (البيت ← المسجد ← السوق).
- **الحركة:** ظهور وتقريب سلس بين المباني، شخصيات صغيرة على الممرات، ونجوم هندسية/أيقونات توضيحية.
- **الخط المقترح:** **(ب)** `Noto Kufi Arabic` + `Noto Sans Arabic`.
- **Prompt Anchor:**
  > `Ultra-crisp colorful modern isometric vector illustration cutaway block of a vibrant Islamic neighborhood: turquoise-domed small mosque and slim minaret, cream courtyard houses with terracotta roofs, tiled fountain pool, cypress and palm trees, shaded market stall with spice baskets, cheerful daylight sky gradient cyan to pale apricot with minimal geometric clouds and subtle golden eight-pointed stars, tiny clean stylized characters walking and talking, zero text, zero watermarks.`

### ٠٥ — لوحات سينمائية متحركة (`painterly_25d`)
- **المرجع:** `design_system/references/05_painterly_25d.jpg`
- **الأنسب لـ:** قصص السيرة، التاريخ والحضارة الإسلامية، سير العلماء، المواعظ العاطفية المؤثرة.
- **الألوان الأساسية:** `#2A385C` • `#E68E4A` • `#B98A5B` • `#8E3B36` • `#F0BC60`
- **المسار الافتراضي:** الهجين الذكي (`hybrid`) — لقطة أو اثنتان بـ Flow للحركة والنسيم + لوحات 2.5D ممنتجة.
- **الحركة:** كاميرا مهيبة بطيئة نحو الأفق، رفرفة الشال مع الهواء (من الخلف أو الجانب احتراماً للشخصيات التاريخية)، وميض فوانيس وبخور خفيف.
- **الخط المقترح:** **(أ)** `Amiri` + `Noto Sans Arabic`.
- **Prompt Anchor:**
  > `Rich digital painterly cinematic matte painting (2.5D documentary animation style), historic Islamic city avenue with tall carved sandstone arches, glowing amber hanging lanterns, woven silk canopies, majestic illuminated domed mosque rising against a sweeping indigo-violet and burnt-orange dusk sky with emerging stars, dignified cloaked traveler viewed respectfully from three-quarter back/side angle, warm rim lighting, drifting incense/dust motes, zero text, zero watermarks.`

### ٠٦ — أجواء الفجر والغروب الروحانية (`golden_hour`)
- **المرجع:** `design_system/references/06_golden_hour.jpg`
- **الأنسب لـ:** الآيات القرآنية، أذكار الصباح والمساء، الأدعية، الخواطر، ورقائق الجمعة.
- **الألوان الأساسية:** `#F2B98A` • `#B5A1BF` • `#6C96A0` • `#F6E9CE` • `#C9953F`
- **المسار الافتراضي:** Nano Banana Motion Stills (`nano_banana_motion`) — صفر استهلاك لكريديت Flow!
- **الحركة:** تدرّج نور الفجر، حركة كاميرا حالمة بطيئة، طيور بعيدة وتوهّج فانوس، وظهور الخط العربي بانسيابية.
- **الخط المقترح:** **(ج)** `Lateef` + `Noto Naskh Arabic`.
- **Prompt Anchor:**
  > `Serene spiritual atmospheric stylized illustration, dawn golden-hour mood viewed from an ornate carved marble and brass arched terrace overlooking a peaceful hillside Islamic town of ivory domes and slender minarets bathed in soft mist, glowing rose-gold apricot lavender and soft turquoise morning sky, hanging openwork brass lantern casting warm bokeh light, white birds gliding in distance, wooden Quran stand near jasmine vines, zero text, zero watermarks.`

---

## ٣. السماء والإضاءة (٤ أوقات ومشاعر)
المرجع: [`sky_moods_4times.jpg`](references/sky_moods_4times.jpg) — نفس الشارع والبيوت يمكن إعادة استخدامه مع تغيير وقت السماء فقط:
1. **الفجر (`dawn`):** وردي وضباب ناعم ← أذكار الصباح، التوبة، الأمل والفرج.
2. **النهار (`day`):** فيروزي مشرق وسحب بيضاء ← المواقف اليومية، المعاملات، العلم.
3. **الغروب (`sunset`):** عنبر ومرجان وظلال طويلة ← القصص المؤثرة، بر الوالدين، التأمل.
4. **الليل (`night`):** كحلي مرصّع بالنجوم وهلال وفوانيس ← قيام الليل، الرقائق، المناجاة.

---

## ٤. الخطوط العربية وباليتات الهوية
- **تنسيق الخطوط (كلها مثبّتة في بيئات Linux عبر `fonts-noto-core` و`fonts-hosny-amiri` و`fonts-sil-lateef`):**
  - **(أ) كلاسيكي فخم:** `Amiri` للعناوين/الآيات + `Noto Sans Arabic` للنصوص.
  - **(ب) عصري واضح للريلز:** `Noto Kufi Arabic Bold` للعناوين والكابشن + `Noto Sans Arabic`.
  - **(ج) روحاني ودافئ:** `Lateef Bold` + `Noto Naskh Arabic`.
- **باليتات الألوان الإضافية:**
  - **(أ) ليالي قرطبة:** `#0F2744` • `#1C6B74` • `#D8A24A` • `#F6ECD8`
  - **(ب) نسيم الحارة الدافئة:** `#C96A44` • `#E8C18B` • `#5F7A5A` • `#3C8DC5`
  - **(ج) روض الزمرد (الهوية الرسمية):** `#0E3B34` • `#2B7A69` • `#C8963E` • `#FAF4E6`
  - **(د) فجر المدينة:** `#52567A` • `#D98C84` • `#EFC28F` • `#FAF6EE`

---

## ٥. استراتيجية الإنتاج المزدوجة (توفير كريديت Google Flow!)

بما أن اشتراك **Google AI Pro** يمنح **١,٠٠٠ كريديت شهرياً على Google Flow** (+ **٥٠ كريديت يومياً مجاناً**):
- **تكلفة Omni Flash 1.2 في Flow:** `720p` = **٣ كريديت/ثانية** (حتى ١٠ ثوانٍ؛ يعني مقطع ٨ث = ٢٤ كريديت، و١٠ث = ٣٠ كريديت ≈ **٣٣ مقطع شهرياً** من الرصيد الشهري فقط!)، ومسودات `360p` = **١ كريديت/ثانية**.

لذلك نعمل بـ **٣ مسارات إنتاج ذكية** لاستهلاك الكريديت فقط في اللقطات التي تستحقه فعلاً:

| المسار | الطريقة | كريديت Flow | متى نختاره؟ |
| :--- | :--- | :--- | :--- |
| **أ) Google Flow** | المستخدم يولّد مقاطع متحركة حقيقية من Flow بالبرومبتات والصور المرجعية التي نجهزها، ثم نسحبها ونمنتجها بـ `ffmpeg`. | كامل (~٢٤–٦٠ كريديت للريل) | فيديوهات قصصية قوية تعتمد على مشي وحركة شخصية حقيقية (خصوصاً **٠١** و**٠٢**). |
| **ب) Nano Banana / Motion Stills** | توليد صور متناسقة هنا (`generate_image` / Nano Banana) + مونتاج `ffmpeg` متحرك (Zoom/Pan ناعم، Crossfade، تدرج إضاءة، كابشن عربي حركي، وصوت). | **صفر (0)!** | الآيات، الأذكار، الخواطر، الفجر (**٠٦**)، الورقي (**٠٣**)، والأيزومتريك (**٠٤**) — عدد غير محدود شهرياً! |
| **ج) الهجين الذكي *(الافتراضي الموصى به)*** | ١–٢ لقطة **Google Flow** (عادة أول ٤–٦ ثوانٍ Hook + لحظة الحركة الأهم = ~١٢–٢٤ كريديت) + باقي اللقطات **Nano Banana Motion Stills** مدمجة معاً بسلاسة بـ `ffmpeg`. | منخفض (~١٢–٢٤ كريديت) | يضاعف إنتاجك من ~٣٣ لقطة إلى **٥٠–٨٠+ ريل احترافي شهرياً** بنفس الاشتراك! |

---

## ٦. قواعد الإيقاع والحركة + المناطق الآمنة للريلز `9:16`
- **طبقات الحركة الأربع:** (١) حركة الشخصية، (٢) حركة البيئة والبيوت، (٣) حركة السماء والضوء، (٤) حركة الكاميرا والانتقالات.
- **قاعدة الإيقاع:** تغيير بصري أو حركة كاميرا أو لقطة جديدة كل **٣ إلى ٥ ثوانٍ** لمنع الملل.
- **المناطق الآمنة لـ `9:16` (كما في [`reel_storyboard_example.jpg`](references/reel_storyboard_example.jpg)):**
  - الأعلى: شريط آمن بعيد عن حافة الشاشة للعنوان القصير (إن وجد).
  - المنتصف: الشخصية + البيوت + السماء (قلب المشهد).
  - الأسفل (فوق أزرار فيسبوك/إنستجرام بمسافة كافية — لا يقل عن ~15%–18% من الارتفاع): الكابشن العربي بتباين واضح وخلفية داكنة شفافة ناعمة.

---

## ٧. الضوابط الأخلاقية والإسلامية
- **تمثيل الشخصيات:** شخصيات قصصية عادية بملابس محتشمة وتصميم وقور؛ ويُحظر تجسيد وجوه الأنبياء أو الصحابة (يمكن استخدام لقطات خلفية/ظلال أو عمارة وضوء فقط في مواضع السيرة والتاريخ).
- **بساطة الزخارف:** الزخرفة تخدم المشهد ولا تزاحم النص أو القصة.
- **دقة النصوص الشرعية:** تُضاف الآيات والأحاديث دائماً **كمونتاج نصي/كابشن** بخط عربي حقيقي (`Amiri` / `Noto`) بعد المراجعة، ولا يُعتمد أبداً على توليد الذكاء الاصطناعي للخط العربي داخل الصور أو الفيديو لتفادي الأخطاء الإملائية.

---

## ٨. قالب تسليم حزمة Google Flow (عند اختيار مسار أ أو ج)
لكل لقطة تتطلب Flow، يقدّم الـ Agent:
1. رقم اللقطة، المدة (مثلاً `4s` أو `6s` أو `8s`)، والأبعاد (`9:16` للريلز أو `16:9`).
2. **الصورة المرجعية المطلوب رفعها** في Flow (من `design_system/references/` أو الصورة الأساسية التي ولّدناها بـ Nano Banana).
3. **البرومبت الإنجليزي الجاهز للنسخ** (مضمّن فيه: `no text, no dialogue, single continuous shot` عند الحاجة).
4. **تكلفة الكريديت التقديرية** (مثلاً `8s × 3 = 24 credits @ 720p`).
5. **طريقة التسليم للمونتاج:** حفظ المقاطع في فولدر Drive الفيديوهات (`1i9xlqxE298nOrs446FY0qqJFQA5bvHB8`) أو رفعها هنا في المحادثة ليتولى الـ Agent الدمج، الصوت، الكابشن العربي، ثم التصدير النهائي والرفع لـ Drive والنشر/الجدولة بعد التأكيد.

---

## ٩. قاعدة الصوت والاسكريبت (التعليق الصوتي خارجي دائماً)

**قاعدة ثابتة لا تُكسر:** الـ Agent **لا يولّد الصوت/التعليق الصوتي بنفسه أبداً** (لا TTS تلقائي).

في كل فيديو جديد (سواء مسار أ أو ب أو ج)، يسلّم الـ Agent للمستخدم **برومبت + اسكريبت كامل جاهز للنسخ** يبدأ بـ:
1. **وصف الصوت المطلوب في البداية:** خامة الصوت، النبرة، المشاعر، اللهجة/الفصحى، سرعة الإلقاء، وصفاء التسجيل (بدون موسيقى أو صدى مبالغ فيه).
2. **مدة الريكورد المطلوبة:** المدة الإجمالية بالثواني + تقسيم تقريبي لكل مشهد.
3. **الاسكريبت الكامل:** الكلام العربي مضبوطاً بالتشكيل عند اللزوم، مع علامات الوقفات الطبيعية (`[وقفة 0.5ث]` / `[وقفة 1ث]`) ونبرة الإلقاء.

**قالب التسليم للمستخدم:**
```text
[وصف الصوت المطلوب]
- الخامة والشخصية: ...
- النبرة والإحساس: ...
- اللغة / اللهجة: ...
- السرعة والإيقاع: ...
- الجودة: تسجيل صوتي صافٍ بدون موسيقى خلفية أو صدى

[مدة التسجيل المطلوبة]
- المدة الإجمالية: ~XX ثانية (مثلاً: 28–32 ثانية)
- التوزيع: (المشهد 1: 0–5ث | المشهد 2: 5–12ث | ...)

[الاسكريبت الكامل]
...
```

بعدها يولّد المستخدم الصوت أو يسجّله ويبعث الملف (`MP3` / `WAV` / `M4A` إلخ)، فيتولى الـ Agent فحص مدته، ضبط مستوى الصوت، مزامنة المشاهد والكابشن العربي على توقيت الكلام الفعلي، ودمجه على الفيديو النهائي عبر `ffmpeg`.

