# CHANGELOG

## 0.1.13 — أيقونات الضلع في الثيم الفاتح، والتحذير في آخر الملف (18 ديسمبر 2026)

- **أيقونات التنقل بانت في الثيم الفاتح**: الليبل (`QLabel#NavIcon`) مكنش ليه لون في
  `omnianalyzer-b-light.qss`، فورث لون النص الغامق ورسم على خلفية الضلع الكحلي — يعني
  الأيقونة كانت موجودة في الشجرة ومش موجودة على الشاشة. اللون بقى **أبيض صريح في
  الثيمين**، وحارس بيقرا اللونين من الـqss ويحسب تباين WCAG (الحد 4.5) لكل ثيم.
- **سطر تحذير العينة في الـCSV بقى آخر صف** بعد سطر فاضي، والعناوين أول صف زي أي
  CSV. قبل كده كان بيقعد قبل العناوين، فإكسل كان بيحط العناوين في الصف التاني وأي
  أداة بتقرا الملف كانت بتاخده صف بيانات.
- **حارس مفاتيح**: `.gitignore` بقت بتتجاهل `*.key` · `*.pem` · `*.pfx` · `*.p12` ·
  `*.secret` و`*licence*key*` و`secrets/`، وتست بيتأكد بـ`git check-ignore` (مش بقراية
  نص) إن الملفات دي بتتجاهَل، وإن مفيش ملف متتبَّع شكله مفتاح خاص، وإن المفتاح **العام**
  لسه متتبَّع، وإن `scripts/new_licence_key.py` بيرفض أي مسار جوه الشجرة.
- **رقم واحد للنسخة**: `BUILD-RECORD.md` جوه الشجرة بيتكلم بنفس كوميت الريلز اللي
  GitHub بيوريه، مش بكوميت الشجرة الداخلية — رقمين لنسخة واحدة بيلخبط أي مراجعة بعد كده.

## 0.1.12 — المحرّكات بتقرا الرقم الحقيقي، والضلع بيدخل في الشاشة (18 ديسمبر 2026)

- **المحرّكات بقت بتقرا القيمة الخام من الملف** بدل نص العرض: تبويب «المحرّكات»
  كان بياخد الخلية بعد التنسيق (خانتين عشريتين) ويحوّلها رقم تاني، فالمجموع كان
  بيطلع على رقم مقرّب مش على اللي في الملف. المحرّكات السبعة (spc · kpi ·
  aggregate · regression · timeseries · baseline · pii) كلهم اتأثروا، والتصدير
  كان بيرجّع نتيجة المحرك بدقة كاملة على مدخل مقرّب.
- **مفيش عينة صامتة**: المحرك بيشتغل على الجدول كله لحد حد معروف، وفوقه بيقول
  على الشاشة (وفي ملف التصدير) إن النتيجة على أول كام صف من إجمالي كام.
- **`baseline` بقبل `test_fraction` كـfloat** بدل ما يرمي استثناء على قيمة عادية،
  و`nan`/`inf` لسه مرفوضين برسالة مفهومة.
- **التخطيط على 1366×768**: أيقونات الضلع كانت واخدة حافة النافذة بالحرف فبتبان
  مقطوعة؛ بقت جوه الشريط بهامش من مقاسات الثيم، ومفيش شريط تمرير أفقي على
  1366×768 و1440×900 (حارس في `tests/test_layout_at_a_laptop_screen.py`).
- **سجل البناء في الشجرة اتظبط** على آخر بناء حقيقي، و`CHANGELOG` بقى فيه قسم
  للنسخة (كان ناقص).

## 0.1.11 — التراخيص ومفتاح التوقيع والمثبت العربي (18 ديسمبر 2026)

- **التزامات Qt/LGPL**: إشعار عربي بيسمّي Qt/PySide6 وpython-bidi، ونص LGPL-3.0
  وGPL-3.0 كاملين، وشاشة «التراخيص» جوه البرنامج، وملف `THIRD-PARTY-NOTICES.txt`
  بيتولّد من الحزم المثبتة فعلًا.
- **مفتاح توقيع التراخيص**: زوج Ed25519، المفتاح العام بيشحن جوه البرنامج
  والخاص بره الشجرة على درايف (عمره ما يدخل الريبو).
- **الذاكرة**: `psutil` معلنة، ونقصها بقى **تحذير واضح مع اختيار «افتح على
  مسؤوليتي»** مش رفض.
- **المثبت العربي**: صفحات MUI2 بالعربي، وسكشن الإزالة بقى الاسم المحجوز
  (`Section "Uninstall"`) بعد ما كان نص لغة بيتقري كسكشن تثبيت تاني فبيمسح
  الملفات بعد نسخها.
- **DF-100 (استبدال PyMuPDF)**: الطبقة الحرة كاملة و٤ ملفات اتحوّلوا؛ ٤ ملفات
  لسه محتاجة قياس تكافؤ للتخطيط — البند **مفتوح** ومجدول 0.1.12 وما بعده.

## 0.1.8 — طبقة الضريبة وشاشتها (13 ديسمبر 2026)

- **طبقة ضريبية كاملة**: 16 بندًا (خصم وإضافة · توزيعات · تصرف في العقارات · وعاء
  مقطوع · أشخاص طبيعيين واعتباريين · ض.ق.م. · إهلاك) كلهم بيقروا حزم مخزّنة
  بمصادرها وبصماتها، وكل نتيجة بتطلع بمصدرها ومادتها وحالتها (`computed` /
  `provisional` / `not_computed`).
- **شاشة الضريبة**: تاب جديد في النافذة (التبويبات بقت **14**)، بتعرض المدخلات
  حسب نوع البند، والنتيجة والملاحظات والمصدر، وتصدّر وورد وإكسل و`-request.json`.
- **تقرير ضريبي للعميل**: النسبة بعلامة **٪** والمبلغ بعملته **EGP** على الورق
  وفي خلايا إكسل، مش رقم سايب.
- **قاعدة الحجب**: توكن مبلغ بيخلط أرقام عربية ولاتينية مرفوض، والحجب على
  `reason == "glyph_dropped"` مش على `uncertain` كله.
- **قارئ الأرقام مطفي افتراضيًا** (`ExtractOptions.numerals = False`) لحد ما
  يحل تلات حالات مسجلة في `docs/OPEN-DEFECTS.md` (DF-08b).
- **بوابة `--tax-check`** على الـexe المبني: بتقرا حزمة ضريبية وتحسب حالة معروفة.

## 0.1.7 — قبل طبقة الضريبة

- نسخة المثبّت اللي قبل طبقة الضريبة: التصدير وورد/إكسل/HTML/PDF، وشاشات
  التحليل والفحص والتقارير، بدون تاب الضريبة (13 تبويبًا).


## Report value axis now uses the dashboard ladder (DF-09)

The exported report's value axis for column and bar charts changed on purpose: its
ticks now come from `omni/viz/axis.py`, the same ladder the dashboard uses, so one
series reads the same in the app and on the page handed to a client. The golden image
`tests/golden/viz/column-rtl.png` was regenerated for that reason (old axis 0/50/.../300,
new axis 0/100/.../400) and is the only golden touched. Approved by the user's
representative on 2026-12-10. `tests/test_viz_axis_surfaces.py` compares both surfaces.

## Design colours measured from the mock

Every value below was read from the dashboard mock's own pixels (light:
`OmniAnalyzer-UI-dashboards-911a84cd.png`, dark: `-4fe9c35b.png`) and written
into `src/omni/ui/assets/theme/tokens.json` and `tokens.final.json`. The
generated sheets in `assets/theme/screens/` were rebuilt from the tokens with
the designer's generator, so no sheet carries a hand-typed colour.

| Token | Before | After | Where it came from |
| --- | --- | --- | --- |
| `color.light.bg_sidebar` | `#0F2C49` | `#0C243E` | mock pixels, sidebar in light mode |
| `color.dark.bg_sidebar` | `#0F2C49` (no separate dark key) | `#0B2136` | mock pixels, sidebar in dark mode |
| `color.light.bg_topbar` | absent | `#07192B` | mock pixels, top strip in light mode |
| `color.dark.bg_topbar` | absent | `#07192B` | mock pixels, top strip in dark mode |

`tests/test_theme_tokens_applied.py` fails if a sheet and its token disagree.
