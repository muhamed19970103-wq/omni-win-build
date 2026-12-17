# فجوات التغطية — اللي مش بيتحقق آليًا، والسبب، وإيه اللي هيتطلبها

الملف ده مش قائمة عيوب. العيوب في `docs/OPEN-DEFECTS.md`. ده بيان بالفجوات:
تستات موجودة ومكتوبة صح، بس **بتتخطى في كل رن** لأن أداتها أو بيئتها مش موجودة في
مكنة البناء. الرقم الرسمي للسويت على ويندوز (`7657 passed · 99 skipped`) بيبقى
مفهوم غلط لو حد قراه على إنه تغطية كاملة.

القياس: رن `49999915305` جوب `Every skip on Windows, with its reason` (السويت
الرسمية بالحرف + `-rs`)، والجرد الكامل لكل سطر `SKIPPED` بسبب مكتوب.

---

## ١. موصلات قواعد البيانات — ٢٠ تست مش متحققة آليًا في أي مكان

| البند | التفصيل |
| --- | --- |
| الملف | `tests/test_connectors_integration.py` |
| العدد | **٢٠** تست (٥ مواضع × ٤ محركات: SQL Server · PostgreSQL · Oracle · MySQL) |
| السبب | كل تست بيتخطى برسالة `OMNI_DB_<ENGINE>_DSN is not exported, so there is no server to read` |
| يعني إيه | مسار الاتصال الحقيقي بأربع قواعد بيانات **ما اتشغّلش ولا مرة** في أي CI عندنا. اللي متحقَّق هو بناء الـSQL والتحويل، مش الاتصال والقراءة |
| إيه اللي هيتطلبها | أربع خدمات DB في الـCI (services في GitHub Actions أو مشغّل محلي) + بيانات اعتماد. قرار: مش هتبنيها دلوقتي |
| البديل المؤقت | مشروع محمد المحلي لو عنده أي قاعدة من الأربعة: تصدير الـDSN في البيئة وتشغيل الملف كامل |

## ٢. تصدير PDF (LibreOffice) — ١٧ تست مش متحققة آليًا

| البند | التفصيل |
| --- | --- |
| الملفات | `tests/test_reporting_export_defects.py` (١٢) · `tests/test_reporting_export.py` (٢) · `tests/test_ingest_corpus.py` (٢) · `tests/test_ingest_differential.py` (١) |
| العدد | **١٧** تست |
| السبب | `LibreOffice is not installed` / `no font matching here` / `legacy conversion unavailable` |
| يعني إيه | تحويل Word/Excel إلى PDF — المسار اللي بيستخدمه المحاسب كل يوم — **ما اتحققش آليًا**. الكود بيمر على `soffice` بـ`subprocess` (وكان فيه عيب الترميز `DF-261` اللي اتصلح بالقياس مش بالتست) |
| الحالة | **اتقاس**: الجوب `reporting-libreoffice` اشتغل وطلع أخضر — بس **٨٤ عدّت و١٩ اتخطت** بنفس سبب الغياب، يعني الأخضر كان كداب. القياس والإصلاح والحارس تحت |

**القياس (١٧ ديسمبر ٢٠٢٦).** الجوب `reporting-libreoffice` (`154144769367`) في رن `50006368411`:
`84 passed, 19 skipped in 10.15s` و`REPORTING EXIT CODE = 0` — أخضر، بس سطور `-rs` بتقول إن الـ١٩
كلهم بسبب المحوّل: **١٧** `LibreOffice is not installed` و**١** `LibreOffice recalculation unavailable`
و**١** `legacy conversion unavailable`. المحوّل كان متسطّب في نفس الجوب و`soffice.exe` موجود في مكانه،
بس `choco` ما بيضيفش `C:\Program Files\LibreOffice\program` للـ`PATH`، والتستات كلها بتلاقي المحوّل
بـ`shutil.which("soffice")` — فالأخضر مكانش دليل على أي حاجة.

**الإصلاح والحارس.** خطوة التسطيب بقت تضيف المجلد للـ`PATH` وبتفشل لو `shutil.which("soffice")` رجّع
فراغ؛ وخطوة التستات بقت تطبع `CONVERTER SKIPS = N` وتفشل لو `N > 0` أو لو كود الخروج مش صفر. يعني
الحالة دي مستحيل تطلع خضرا تاني.

**ومحاولة أولى للإصلاح فشلت واتصلحت.** أول ما ضفت المجلد بـ`GITHUB_PATH` (رن `50009560623`) الجوب وقع
في خطوة التسطيب: الـrunner بيحط مدخلات `GITHUB_PATH` **في الأول**، ومجلد LibreOffice جواه `python.exe`
بتاعه، فـ`python` بقى بتاع LibreOffice و`pip install -e .[dev]` مات بـ
`ERROR: Could not install packages due to an OSError: [WinError 5] Access is denied` وهو بيحاول يكتب في
`C:\Program Files\LibreOffice\program\python-core-3.13.18`. دلوقتي المجلد بيتحط في **آخر** الـ`PATH`
عن طريق `GITHUB_ENV`، وخطوة التسطيب بتفشل برسالة صريحة لو `(Get-Command python).Source` جواه
`LibreOffice`.

**الدليل المرجعي.** نفس الأربع ملفات على مكنة فيها المحوّل على الـ`PATH`: `103 passed in 49.47s`
و**صفر سكيب** — يعني الـ١٩ اللي اتخطوا في الـCI بيعدّوا فعلًا لما المحوّل يتلاقى.

## ٣. الـdedup المُجمَّع (Rust) — ١ تست مش متحققة

| البند | التفصيل |
| --- | --- |
| الملف | `tests/test_analysis_dedup.py:89` |
| العدد | **١** تست |
| السبب | `the compiled pair backend is not installed on this machine, so both calls would take the same Python path and the comparison would be empty` |
| يعني إيه | المقارنة بين المسار المُجمَّع ومسار بايثون **فاضية**: التست بيعدّي من غير ما يقارن حاجة |
| إيه اللي هيتطلبها | بناء `rust/omni_dedup` (maturin) على المكنة. على لينكس الـtoolchain متاح ببلاش — قرار: تتغطى هناك، وتتكتب هنا إنها مش مغطاة على ويندوز |

---

## اللي **مش** فجوة (سكيب شرعي، للتوضيح)

- **١٨ تست فحص هيستوري** بتتخطى في مستودع البناء لأنه شجرة واحدة بلا تاريخ. بتشتغل في المستودع الحقيقي.
- **١١ تست آليات POSIX** (`resource` · `/proc` · SIGKILL · modes الملفات) — المنصة مش بتوفرها، والتست بيقولها.
- **٦ تستات حدود إضافات POSIX** (`DF-42`) — ويندوز بيفرض حدود تانية (address space + job objects) ودي متغطاة بتستاتها.
- **٦ تستات Tesseract** (بيانات عربي/إنجليزي ناقصة على المكنة) · **٤ تستات fixture الـ١٠ مليون صف** · **١ plotly** · **١ شكل مسار ويندوز** (`test_x4`، بقرار المالك).
