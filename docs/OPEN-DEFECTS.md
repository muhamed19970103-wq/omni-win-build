# Open defects

Defects the product ships with today. Each entry names where it lives, what it
does, and what "fixed" means.

**The rule, as it is now:** the test arrives with the fix — red before, green
after — and a fixed entry **stays in this file** carrying `الحالة: اتصلح` with the
commit and the test that prove it. It used to say a defect *leaves* the file when
the fix lands, and that reading never matched the file: 24 entries carry their
fix and their proof. Keeping them is the record of what was wrong and what made
it right; deleting them loses the only account of it. An entry that says
`الحالة: مفتوح` is open, and nothing else in it may claim otherwise.

**قاعدة الإثبات (٢٥ ديسمبر ٢٠٢٦):** أي بند مكتوب عليه `الحالة: اتصلح` لازم يسمّي
**تست بيمشي على مسار المستخدم** — بيضغط الزرار أو الإجراء الحقيقي على ملف حقيقي
ويتأكد إن النتيجة ظاهرة على الشاشة. تست بينادي الدالة مباشرة (`screen.show_rules(...)`)
أو صورة من هارنس مش إثبات: بيثبتوا إن الدالة شغالة، مش إن المستخدم يقدر يوصلها.
DF-21 اتقفل مرة على الإثبات الغلط ده، وده اللي فتحه تاني.

This is not the fuzz registries. `OPEN_DEFECTS` in
`tests/fuzz/test_fuzz_hypothesis.py` and `KNOWN_DEFECTS` in
`tests/fuzz/test_fuzz_parsers.py` are keyed by reader and cover hostile-input
readers only.

---

## DEC-01 — نص المستخدم بيترسم زي ما كتبه: اللي بنحوّله لاتيني هو اللي البرنامج بيولّده

The charts and the tables show latin digits (`2026`, `1,250.00`). That change is
to what **the program generates**: axis labels, value labels, legends, the source
line, counters, the table footer, table cells.

Text the user writes is his, and it is drawn exactly as he wrote it. A chart title
he typed with `٢٠٢٦` keeps `٢٠٢٦`. Folding his characters would be the same mistake
as rewriting his words inside a message.

**Consequence:** `tests/test_no_arabic_indic_digits_in_charts.py` reads the text the
renderer puts on the canvas for marks built from the app's own fixtures. It does not
police a title the user typed, and it must not be extended to: a red there has to
mean the program's own formatting, not the user's words.

**Decided:** 11 December 2026: «ماتغيّرش نص
المستخدم... اللي بيتحوّل للاتيني هو اللي البرنامج بيولّده».

---

## Gate numbers: the number, the command, the tool version, the date

Every number quoted in a comment or a record in this repository appears here with
the command that produced it. A number without those three is a claim someone has
to reproduce from memory. The rule came from DF-20, where 117 and 44 were the same
debt under two versions of the same tool.

One row per step of `.github/workflows/pr-checks.yml`, in the order the runner runs
them, with the last real number each step produced. "Last green" means the most
recent run in which that step actually executed; a step skipped because an earlier
one failed has no number from that run, and saying it does would be the false green
this table exists to prevent.

| Step | Last real result | Command | Tool | Date and run |
| --- | --- | --- | --- | --- |
| 1. Set up job | success | runner | ubuntu-latest | 2026-12-11, 48671687573 (مصدره اتلاشى في إعادة تكوين الريبو ١١ ديسمبر) |
| 2. actions/checkout@v4 | success | `checkout` with `fetch-depth: 0` | action v4 | 2026-12-11, 48671687573 (مصدره اتلاشى في إعادة تكوين الريبو ١١ ديسمبر) |
| 3. actions/setup-python@v5 | success | Python 3.12 | action v5 | 2026-12-11, 48671687573 (مصدره اتلاشى في إعادة تكوين الريبو ١١ ديسمبر) |
| 4. Install | success, 42 s | `pip install -e .[dev]` plus the pinned tool set | pip | 2026-12-11, 48671687573 (مصدره اتلاشى في إعادة تكوين الريبو ١١ ديسمبر) |
| 5. System libraries Qt loads when it imports | success, 14 s | `apt-get install` the Qt runtime libraries | apt | 2026-12-11, 48671687573 (مصدره اتلاشى في إعادة تكوين الريبو ١١ ديسمبر) |
| 6. Lint (ruff) | All checks passed | `python -m ruff check src tests scripts` | ruff 0.17.6 (pinned in `pyproject.toml`) | 2026-12-11, 48671687573 (مصدره اتلاشى في إعادة تكوين الريبو ١١ ديسمبر) |
| 7. Format check (ruff, changed files only) | **failed** on `dcea7fb` and `a272cbb`; fixed in `bcd16fc`, run 48672439011 | `python -m ruff format --check <changed files>` | ruff 0.17.6 | 2026-12-11 (مصدره اتلاشى في إعادة تكوين الريبو ١١ ديسمبر) — من الهيستوري القديم قبل إعادة تكوين الريبو ١١ ديسمبر — مش قابل للتحقق من الشجرة الحالية |
| 8. Types (mypy strict, changed source files only) | `Success: no issues found in 63 source files` | `python -m mypy --follow-imports=silent <changed src files>` | mypy 2.4.1 (pinned) | 2026-12-11, 48668131657 (مصدره اتلاشى في إعادة تكوين الريبو ١١ ديسمبر) |
| 9. Architecture and design tokens | 415 tests passed (that run's tree) | `python -m pytest -q tests/test_architecture.py tests/test_theme_contract.py` | pytest, PySide6 6.12.1 | 2026-12-11, 48671054795 (مصدره اتلاشى في إعادة تكوين الريبو ١١ ديسمبر) |
| 10. Tests (bounded) | `1 failed, 5245 passed, 50 skipped, 9 deselected, 1 xfailed in 1338.19s (0:22:18)`, one worker, before xdist | `python -m pytest -q -n auto tests` | pytest with pytest-xdist on ubuntu-latest | 2026-12-10, 48663022501 (`0809c63`) (مصدره اتلاشى في إعادة تكوين الريبو ١١ ديسمبر) — من الهيستوري القديم قبل إعادة تكوين الريبو ١١ ديسمبر — مش قابل للتحقق من الشجرة الحالية |
| 10. Tests, with `-n auto` | not measured yet: the runs that reached this step were cancelled at 153 s or stopped at step 7 before it ran | `python -m pytest -q -n auto tests` | pytest + pytest-xdist | 2026-12-11 |
| 19. Post actions/setup-python@v5 | skipped | post step | action v5 | 2026-12-11, 48671687573 (مصدره اتلاشى في إعادة تكوين الريبو ١١ ديسمبر) |
| 20. Post actions/checkout@v4 | success | post step | action v4 | 2026-12-11, 48671687573 (مصدره اتلاشى في إعادة تكوين الريبو ١١ ديسمبر) |

Numbers that are not a workflow step, kept here because the same rule applies:

| What | Number | Command | Tool | Date |
| --- | --- | --- | --- | --- |
| Type errors, whole tree (DF-20) | الدين الحالي **44** error في 16 ملف (437 ملف مفحوص) — من `python -m mypy` ومن `scripts/check_mypy_baseline.py` الاتنين · السقف المسجّل **44/16** (`ci/mypy-baseline.txt`، سطره التاني `# total 44`، اتخفض من 66/19 بعد إصلاحات 0.1.37) | `python -m mypy` · `python scripts/check_mypy_baseline.py` · `sed -n 2p ci/mypy-baseline.txt` | mypy 2.4.1 | 2026-12-25, this box |
| Arabic OCR read-back (DF-08) | 2 of 12 numbers (0.167) at 300 dpi | `tesseract ara+eng` on page 4 of `docs/sources/eg-income-tax-law-151-2026-ar.pdf` | tesseract with ara+eng data | 2026-12-10 |
| Arabic OCR read-back (DF-08), tesseract matrix | 3 of 13 numbers (0.231) psm 6 · 0.000 psm 7 · 0.231 psm 11 · 0.231 psm 12 · 0.000 psm 13 · 0.154 psm 6+whitelist · 0.154 psm 6+bln+whitelist · 0.000 psm 7+bln+whitelist · 0.231 upscale×2+median+threshold · 0.077 upscale+threshold+bln+whitelist | same page and the same 13 numbers, run through `scripts` probes on this box | tesseract 5, ara+eng, 300 dpi | 2026-12-22, this box |
| Arabic OCR read-back (DF-08), EasyOCR | 3 of 13 numbers (0.231) — نفس نتيجة tesseract psm 6، مفيش تحسّن | `tests/test_ocr_engine_measure.py` on the same page and the same 13 numbers, `easyocr.Reader(["ar","en"])`, 300 dpi | EasyOCR on Windows Server 2022, run 51079881908 | 2026-12-22, run 51079881908 |
| Dashboards screen memory (DF-18) | +0.0 MB with the deferred-delete flush, 0 of 200 screens alive | the probe recorded in the DF-18 entry | PySide6 6.12.1, `QT_QPA_PLATFORM=offscreen` | 2026-12-11, this 2 GB box |
| Windows suite, `windows.yml` | 7254 passed · 71 skipped · 6 xfailed in 1388.88s · 7331 cases · ui 0 of 8 failing · build success | the Suite / Build / UI jobs of the run named beside it | Python 3.12 on Windows Server 2022 | 2026-12-12, run 48972178579 (BUILD-RECORD:60) — **الكوميت اللي اتقاس عليه مش في الريبو بعد إعادة تكوين الهيستوري ١١ ديسمبر** |
| Windows suite, `windows.yml` | 7318 passed · 71 skipped · 6 xfailed in 1212.54s · 7395 cases · ui 0 of 8 failing | same jobs | Python 3.12 on Windows Server 2022 | 2026-12-13, run 49030949409 — الكوميت مش في الريبو لنفس السبب |
| Windows suite, `windows.yml` | 7318 passed · 71 skipped · 6 xfailed in 1549.63s · 7395 cases · ui 0 of 8 failing | same jobs | Python 3.12 on Windows Server 2022 | 2026-12-13, run 49037220096 — الكوميت مش في الريبو لنفس السبب (الوقت أطول بـ337 ثانية لأن تأكيدات ساعة الحائط أعادت القياس مرة تانية) |

---

## DEC-02 — المبالغ المالية بتقيّد لخانتين عند المدخل، والحساب كله على المقيّد

**القرار (13 ديسمبر 2026، محمد):** أي مبلغ مالي بيتقيّد لخانتين عشريتين
(`ROUND_HALF_UP`) **قبل** أي حساب، والضريبة بتتحسب على المبلغ المقيّد.

**السبب:** المدخل نفسه مش مبلغ مالي — 2,869.497 مش رقم بيتدفع. قبل القرار كان
الحساب بياخد المدخل الخام ويقرّب الضريبة لوحدها، فـ22 حالة من 1,366 (1.6%)
بيطلع فيها «الأساس المطبوع × النسبة ≠ الضريبة المطبوعة»: 2,869.497 → الأساس
المطبوع 2,869.50 × 3% = 86.09، والمطبوع 86.08. تقرير بيتسلّم لعميل ومش بيثبت
حسابه بنفسه عيب، مش تفصيلة.

**النتيجة المطلوبة والمتحققة:** الأساس المطبوع × النسبة = الضريبة المطبوعة في
كل الحالات. القياس: 900 حالة عشوائية (600 خصم وإضافة · 300 ض.ق.م.) بعد القرار
= **صفر فرق**. التست: `tests/test_tax_layer.py::test_the_printed_base_times_the_rate_is_the_printed_tax`.

**الموضع:** `MONEY_QUANTUM` و`_amount` في `src/omni/fiscal/taxcase.py` — نقطة
واحدة كل المبالغ بتعدي عليها.

## ACC-01 — Part-period depreciation is not defined, so the engine refuses it

**Where:** `config/packs/accounting-eg-2026.json` (`open_questions_ar`) and
`src/omni/fiscal/depreciation.py` (`depreciate` takes one full tax period).

**What it does:** article 25 of Income Tax Law 91 of 2005 says each rate applies
"for each tax period". The stored text (the Ministry of Finance English
translation) has no rule for an asset held part of a period, so the pack has no
time-apportioned figure and the engine offers no part-period call. A user with a
mid-year purchase or disposal gets no computed number, not a guessed one.

**What "fixed" means:** an official text (the Arabic law or the executive
regulations, neither stored) states the part-period rule; it is stored with its
hash, added to the pack as a dated field with its source, and a test computes a
mid-year asset against that text. Until then the item stays «لم يُختبر».

**Also not tested (same entry):** the article 25-27 figures are tested against
arithmetic on the pack's own rates. The stored law gives no worked examples
(checked 2026-12-10: no example in articles 23-27), so there is no reference
asset from the text to test against; every result on a real client's assets is
«لم يُختبر».

**Update, 30 December 2026:** the job that ran the suite on Windows moved to
`ubuntu-latest` (`79bb88b2`), and LibreOffice is installed there
(`sudo apt-get install --no-install-recommends libreoffice`, in a step capped at
12 minutes). So the PDF path is measured on Linux only now, and on Windows no
suite runs at all: the four `skipif` markers below still hold, but the reason is
that the platform has no suite rather than that it has no converter.

**Recorded:** 2026-12-10. Target: v0.1.6.

## DF-285 — ترتيب الشريط بيتحرك تحت إيد المستخدم لما يفتح ملف

- **الحالة: اتصلح — ٢٦ ديسمبر ٢٠٢٦.**
- الادعاء (الوالد، ٢٦ ديسمبر ٢٠٢٦): «`build_window(['--file','xlsx'])` → ١٧، بس الترتيب بيتغيّر: التحليل بيطلع أول تاب، ولوحات بتسبق فحص الجدول، والضريبة بتقرب من الآخر. ده مش مقصود، وده عيب.»
- **السبب بالكود:** ثلاث حلقات `moveTab` — واحدة في `apply_content_kind` بتعيد ترتيب الشاشات على نوع الملف، وواحدة في `promote_tab`، وواحدة في `apply_document_tab` بتنقل تاب نوع المستند لأول الشريط على كل فتح.
- **الإصلاح:** الترتيب ثابت. `apply_content_kind` بتحدد التاب اللي بيفتح (`setCurrentWidget`) بدل ما تنقل، و`promote_tab`/`apply_document_tab` بقوا يفتحوا التاب من غير `moveTab`. القاعدة اللي فضلت: «مفيش تاب بيتشال، ومفيش تاب بيتنقل؛ اللي بيتغيّر هو التحديد».
- **الترتيب النهائي الثابت (١٧):** الرئيسية · القوالب · استيراد · البيانات · التصميم · المحرّكات · جداول المستند · لوحات · التحليل · قرارات الصفوف · فحص الجدول · كشف البنك والمطابقة · مقارنة المصادر · الخبراء المعتمدون · قفل الشهر · الضريبة · PDF → إكسل — ونفسه في الدليل.
- **التست:** `tests/test_the_tab_order_stays_put_when_a_file_opens.py` — ٢: ملف CSV حقيقي بيتفتح في نافذة حقيقية والترتيب قبل/بعد متطابق والتاب النشط هو تاب نوع المستند · كل الأنواع الخمسة بتتغيّر من غير ما تاب يتحرك. **الضابط السالب:** بالكود القديم الاتنين سقطوا (`reordered itself: … لوحات → التحليل`).
- **الأثر على الدليل:** سطر التابات اتحدّث للترتيب الثابت، وحارس الدليل (`test_the_guide_names_only_what_exists`) بيقارن الترتيب بالـQTabBar نفسها.

## DF-295 [CI-9 · اللقطات] — صورتين من اللي بيسحبها جوب اللقطات مش بتصوّر الحالة اللي اسمها عليها
- الموضع: `scripts/screen_states.py` (مولّد اللقطات، مش كود المنتج).
- القياس (٢٨ ديسمبر ٢٠٢٦، رن `52243052356`، أرتيفاكت `ui-screenshots` ٢٤ صورة):
  1. **`state-analysis-after-import.png` بتتصوّر والاستيراد لسه شغال:** الصورة فيها «مفيش ملف مفتوح» و«لا صفوف لعرضها»، ومركز المهام جنبها بيقول «ledger-sample — جار… 5%». يعني الاسم بيقول «بعد الاستيراد» والصورة بتقول «أثناءه».
  2. **`state-refused-file.png` مفيهاش الإشعار خالص:** لقطة الشاشة طلعت **٨٠٠×٨٠٠** وجوّاها النافذة مقطوعة، وسطر الرفض مش ظاهر في أي صورة من الـ٢٤.
- الأثر: الصور نفسها لسه مفيدة (١٨ تاب كلهم صح)، بس صورتين منهم بتدّعي حاجة مش حقيقية. وده بالظبط اللي بيخلّي «صورة» تبقى دليل مضلّل بدل ما تبقى دليل.
- **مش عيب منتج:** الاتنين عيب في المولّد.
- **اتصلح ٢٨ ديسمبر ٢٠٢٦** — `scripts/screen_states.py` اتعاد بناؤه على قاعدة واحدة: **كل لقطة بتستنى شرط نهايتها**، ومفيش `sleep` بدل الشرط، ومفيش صورة بتتاخد قبل ما الشرط يتحقق:
  - التحليل بعد الاستيراد: الشرط = الخيط وقف **و** `load_state["facts"]` اتكتبت فيها صفوف **و** الجدول فيه صفوف **و** العدد اتغيّر عن اللي كان قبل الاستيراد (النافذة بتفتح على إطار فيه صفوف، فالعدد لوحده مكانش دليل).
  - مركز المهام فاضي: الشرط = مفيش صفوف **و** سطر «مفيش مهام شغالة دلوقتي» ظاهر **و** زرار الإلغاء مقفول — وبتتاخد **قبل** أي مهمة، لأن المركز بيسيب المهمة الخلصت في القايمة فمش بيفضى بعدها.
  - سطر الملف المرفوض: الشرط = لوحة التنبيهات ظاهرة **و** القايمة فيها سطر واحد على الأقل، واللقطة من اللوحة نفسها (النافذة كلها كمان).
  - حوار كلمة السر: تايمر جوّه حلقة الحوار بيسأل لحد ما Qt يقول فيه حوار مودال، مش ٤٠٠ مللي ثانية.
  - وأي حالة ما اتحققتش: **مفيش صورة**، وسطر `::warning` في اللوج، وسطر `FAILED <الاسم>` في `_states.txt` اللي بيتحط مع الصور في الأرتيفاكت.
- القياس بعد التصليح (تشغيل محلي offscreen، `/tmp/states_new`): التحليل بقى ٣٦ صف · ٥ أعمدة · مهمة «تم ١٠٠٪» · إجمالي ٢٬٣١٢٬٥٠٨٫٠١ (استنى ٠٫٣ ثانية)؛ مركز المهام فاضي وسطر الإشعار ظاهر في اللوحة (٢٦٤×٢٤٩) وفي النافذة؛ الحوار ظهر واتصوّر واتقفل.
- الحالة: اتصلح — ٢٨ ديسمبر ٢٠٢٦
- التست: `tests/test_screen_states.py::test_a_state_whose_condition_never_comes_writes_no_image` · `tests/test_screen_states.py::test_a_state_is_grabbed_only_after_its_condition_holds` · `tests/test_screen_states.py::test_the_manifest_names_every_failed_state`

## DF-297 [UI · تخطيط] — تلات حاجات تخطيط مؤجّلة (وظائف الأول)
- الموضع: تاب الضريبة · مركز المهام.
- التفاصيل: (١) زرار «احسب» في تاب الضريبة واخد عرض الشاشة كلها. (٢) حقلّا «المبلغ المدفوع» و«المبلغ» مش بنفس العرض. (٣) سطر «مفيش مهام شغالة دلوقتي» قاعد تحت الشجرة الفاضية مش جوّاها، فبيسيب مساحة بيضا كبيرة فوقه.
- الأثر: شكلي بحت — كل الوظائف شغالة. الوالد قرّر إنه يتأجل لبعد ما الوظايف تخلص، ومسجّل برقم عشان ما يضيعش.
- الحالة: open — مؤجّل بقرار الوالد ٢٨ ديسمبر ٢٠٢٦
- التغطية: مفيش تست — تستات تخطيط تتكتب مع التصليح.

## DF-298 [CI-9 · اللقطات] — شريحة «البيانات» الطايرة في صف الأدوات: عيب مولّد، مقفول
- الموضع: `scripts/screen_states.py` (مولّد اللقطات)، مش كود المنتج.
- العرض: في `state-analysis-after-import.png` ظهرت شريحة بيضا مكتوب عليها «البيانات» في صف الأدوات (~x ٣٢٠–٤٢٠) جنب شريط «وضع العرض التجريبي»، فوق صف التابات.
- السبب المؤكَّد: دي **زرار breadcrumb** المنتج بيطلبه للحذف (`deleteLater`) ولسه معلّق، لأن حلقة اللقطات (offscreen) مابتوصّلش حدث `DeferredDelete`. القياس: قبل الفلاش فيه `QPushButton` بـ`text="البيانات"` و`objectName="Current"` على **بالظبط (319,114) 100×30** = مكان الشريحة؛ بعد `sendPostedEvents(DeferredDelete)` اختفى، ومفيش أي widget بالاسم ده غير `ribbonTab` الصح في (749,144).
- التصليح: `_wait_for` في المولّد بقى يبعت `DeferredDelete` في كل لفة زي `_pump`. **المنتج ما اتلمسش** — `deleteLater` سلوك صح.
- الحالة: اتصلح — ٢٨ ديسمبر ٢٠٢٦ (عيب مولّد، مقفول)
- التغطية: دليل بصري — اللقطة بعد التصليح مافيهاش الشريحة.

## DF-299 [UI · مركز المهام] — «إلغاء المهمة» مرسوم مفعّل وهو مقفول
- الموضع: `src/omni/ui/components/qss.py` (ستايل `QPushButton[kind="danger"]`).
- العرض: مع مهمة حالتها «تم | ١٠٠٪» الزرار باين بإطار أحمر زي المفعّل، فبيقرا كزرار شغّال مفيش حاجة يتلغى بيها.
- القياس قبل: المنطق سليم (`isEnabled()` = **False** مع مهمة «تم» حتى لو الصف مختار، و**True** مع مهمة «جارٍ» مختارة)، والناقص إن `QPushButton[kind="danger"]` كان **مفيهوش حالة `:disabled`** (الـprimary فيه)، فالقاعدة العامة الأخف مكانتش بتتطبق: إطار `#b3261e` في الحالتين.
- بعد: المقفول إطار `#d6dce4` وخلفية `#f5f7fa`، والمفعّل فضل `#b3261e`.
- الحالة: اتصلح — ٢٨ ديسمبر ٢٠٢٦
- التست: `tests/test_ui_shell.py::test_a_disabled_danger_button_does_not_look_like_an_enabled_one`

## DF-309 [CI · أرقام START-HERE] — «ملفات منسّقة» اتنشرت ٠ والرقم الحقيقي ~١٢٤٨
- الموضع: `scripts/start_here_numbers.py` (`_formatted_files`) + خطوة القياس في `.github/workflows/public-build.yml`.
- العرض: الرن `52455515346` (0.1.50) كتب في `START-HERE.md` عند الـtag `ملفات منسّقة | 0`. الرقم الحقيقي ~١٢٤٨ (0.1.49 قالت 1250 · 0.1.48 قالت 1252). اللوج بيقول بالحرف: `measured: 717 files, 1071 fuzz tests, 0 formatted`.
- السبب: الدالة كانت بتقرا سطر حصيلة واحد (`N files already formatted`) وترجع **0** لما السطر يتغيّر شكله على ويندوز. والحارس الجديد `--check --from` بيقارن البلوك بنفس الأرقام المقيسة، فـ0 = 0 عدّى — الحارس بيمنع التناقض مش الرقم الغلط.
- التصليح: العدّ من الملفات المتتبَّعة ناقص اللي ruff قال عليها «محتاجة تنسيق» (علامتين: `Would reformat: ` و`unformatted: `، أو جملة الحصيلة)، وأي فشل بيرفع خطأ بدل ما يرجع 0. وخطوة القياس في جوب السويت بتفشل لو أي رقم طلع صفر.
- التست: `tests/test_the_published_numbers_cannot_be_zero.py` (٧ تستات؛ الضابط السالب: رجّع الدالة القديمة ← ٦ سقطوا).
- الحالة: اتصلح — ٢٩ ديسمبر ٢٠٢٦ (0.1.51)

## DF-308 [CI · جوب النشر] — الـtag كان بيتحط على شجرة عمرها ما هي الشجرة اللي اتستت
- الموضع: `.github/workflows/public-build.yml` (جوب `release`) + `scripts/start_here_numbers.py`.
- العرض: جوب النشر بيكتب `BUILD-RECORD.md` **بعد** السويت، و`docs/START-HERE.md` بياخد صف رأسه من السجل، فكتابة السجل بتخلي البلوك قديم. الـtag بيتحط على كوميت السجل — يعني عند الـtag: السجل بيقول 0.1.49 و`START-HERE` لسه بيوصف 0.1.48. المراجعين قالوها بالحرف: «الشجرة اللي بتتسلّم عمرها ما هي الشجرة اللي اتستت».
- المطلوب: الشجرة عند الـtag تعدّي حارسها هي، والحارس يتشغّل قبل الـtag مش بعده.
- التصليح: جوب السويت بيقيس `start_here_numbers.py` على نفس الشجرة ويسلّمه كـ`start-here-numbers.json`؛ `start_here_numbers.py --from` بياخد الأرقام المقيسة (اللي محتاجة pytest/ruff/`omni --version` — مش موجودين في جوب النشر) ويحسب الرأس من السجل والكوميتات من الهيستوري؛ جوب النشر بينده `--write --from` ثم `--check --from` **قبل** `gh release create`، والـcheckout بقى `fetch-depth: 0` عشان الحارس يقرا التاريخ بدل ما يتخطاه.
- التست: `tests/test_the_tag_is_guarded_by_its_own_tree.py` (الضابط السلبي: رجّع الوركفلو القديم ← ٤ تستات بتسقط) و`tests/test_build_record.py::test_a_commit_after_the_tag_is_explained_in_the_record`.
- الحالة: اتصلح — ٢٩ ديسمبر ٢٠٢٦ (0.1.50)

## DF-307 [UI · كشف البنك] — سطر «تفاصيل الحساب» بيسيب رقم حساب الكشف اللي قبله بعد رفض
- الموضع: `src/omni/ui/shell/bank_screen.py` — `open_statement` (فرع الـ`except`).
- العرض: كشف CAMT سليم → السطر بيقول `EG38…002 · 5,000.00`. بعدها ملف مش كشف من نفس الزرار → الشاشة بتقول «الكشف مرفوض» والسطر لسه شايل رقم الحساب القديم. رقم حساب مستند مش اللي على الشاشة — وده بالظبط اللي السطر اتبنى عشان يمنعه.
- السبب: الرفض كان مكتوب مرتين. `_refuse_statement` (سطر ٥٨٣) و`_fail` (٥٦٤) بينادوا `_show_details()`، وفرع الـ`except` في `open_statement` (٥٩٠–٦٠٧) كان بينده كل حاجة إلا هو.
- التصليح: فرع الـ`except` بينده `self._refuse_statement(error)` — نسخة واحدة من الرفض.
- التست: `tests/test_ui_bank_screen.py::test_the_open_button_clears_the_account_line_when_the_next_file_is_refused` (الزرار الحقيقي «افتح كشف» على ملفين حقيقيين) و`test_a_refused_file_clears_the_account_line_of_the_statement_before_it` (الضابط السلبي: بترجيع الكود القديم بيسقط).
- الحالة: اتصلح — ٢٩ ديسمبر ٢٠٢٦ (0.1.50)

## DF-306 [UI · كشف البنك] — رقم الحساب مش متسجّل من مسار PDF ولا مسار إكسل/CSV
- الموضع: `src/omni/imports/pdf_statement.py` و`src/omni/analysis/bank_statement.py` (مسار الجدول).
- العرض: سطر «تفاصيل الحساب» بيظهر برقم الحساب في OFX وMT940 وCAMT (التلاتة بيقروا `statement.account`)، وبيظهر بالرصيد الافتتاحي بس في مسار PDF وإكسل/CSV لأن محدش بيقرا رقم الحساب منهم.
- المطلوب: قارئ لرقم الحساب من ترويسة PDF ومن رأس الجدول، وعيّنة ملف حقيقية لكل صيغة، وتست إن الخانة تفضل مخفية لما الملف مفيهوش رقم.
- السبب المسجَّل (قرار ٢٨ ديسمبر ٢٠٢٦): **رقم الحساب اللي بيتقري غلط أسوأ من إنه ما يظهرش — ده رقم بيحدد كشف مين ده.** عشان كده الاستخراج اتأجل لبند لوحده بدل تخمين.
- التصليح (٢٩ ديسمبر ٢٠٢٦): `src/omni/imports/account_number.py` — قواعد صارمة: الترويسة بس (قبل أول سطر رأس جدول) · لافتة من قايمة مكتوبة (`رقم الحساب` · `الحساب` · `Account No` · `IBAN` · `ACCTID` …) · والقيمة لازم تكون رقم حساب صحيح الشكل (IBAN مصري ٢٩ خانة، أو ٨–٢٠ رقمًا) · رقمين مختلفين = `None` مش اختيار · تاريخ مش رقم حساب. مسار PDF بيقرا الصفحة الأولى عبر `_pdf_account_number`، والرقم بيظهر في سطر «تفاصيل الحساب».
- التست: `tests/test_the_statement_account_number_is_read_or_refused.py` — ٩ تستات: مفيش رقم · أرقام مرجعية في الترويسة (None) · رقم بلافتة (يظهر) · IBAN مصري · رقمين مختلفين (None) · رقم في صف حركة مش بيتقري · قيمة قصيرة/بحروف (None) · **PDF حقيقي** فيه رقم في الترويسة (يقراه) · **PDF حقيقي** فيه مرجع بس (None). والتست القديم `test_a_pdf_statement_carries_its_account_number` اتشال: كان بيقيس `read_statement_details`، ودي مسار CAMT/OFX ومش هتقرا PDF أبدًا.
- **الحالة: متصلّح، غير متحقّق على كشف حقيقي — مفتوح.** الشجرة مفيهاش ولا كشف PDF حقيقي من بنك، والتستات على نصوص ترويسة وملفات مولّدة. البند يتقفل لما عيّنة حقيقية (الصفحة الأولى من كشف محمد) تجرّبه. مسار إكسل/CSV لسه مش موصول: بنية التصدير الحقيقية مش معروفة، والتخمين فيها هو اللي القرار منعُه.

## DF-305 [UI · كشف البنك] — سطر الملخص بيقول «من 0.00 إلى 0.00» لما مفيش عمود رصيد
- الموضع: سطر الملخص في `src/omni/ui/shell/bank_screen.py` (`_summary`) من `movements_sentence`.
- العرض: كشف من غير عمود رصيد — الشاشة بتقول «من 0.00 إلى 0.00». ده صفر مخترع: الحقيقة «مفيش رصيد»، مش «الرصيد صفر». نفس عيلة DF-296 في سطر تاني على نفس الشاشة.
- المطلوب: السطر يقول «مفيش عمود رصيد» أو يتشال ويسيب مكانه لسطر الحالة اللي بيقول كده أصلًا.
- القياس: لقطة `bank-nobalance-1100.png` (٢٩ ديسمبر ٢٠٢٦).
- التصليح: `movements_sentence` بقت تسأل `self.checked` (فيه عمود رصيد؟) قبل ما تكتب «من كام لكام». لو مفيش عمود رصيد، السطر بيقول «مفيش عمود رصيد في الملف، فمفيش «من كام لكام»» بدل «من 0.00 إلى 0.00».
- التست: `tests/test_ui_bank_screen.py::test_the_summary_never_invents_a_zero_balance` (اتشال عنه الـxfail) و`test_a_statement_with_a_balance_column_still_says_the_range` (الطرف التاني: لما فيه عمود رصيد «من كام لكام» بيفضل موجود). الضابط السلبي: شيل فرع `checked` ← التست الأول بيسقط.
- الحالة: اتصلح — ٢٩ ديسمبر ٢٠٢٦ (0.1.52)

## DF-304 [P18-02 · المثبت] — نص المثبّت العربي تالف في الملف النهائي
- الموضع: `packaging/installer.nsi` + كل مكان بينده makensis.
- العرض: اللوج بيقول `Processing script file: "packaging\installer.nsi" (ACP)`. الملف محفوظ UTF-8 بلا BOM، وmakensis بيقراه بكوپة ويندوز، فكل بايت عربي بيتحول لحرف لاتيني. الرن `52357485091` كتب الوصف في «البرامج والمميزات» بايتات مقلوبة بدل العربي.
- الأهم: **التحذيرات كانت صفر** والجدولين موجودين — يعني بوابة التحذيرات عمرها ما كانت هتمسك ده.
- الأثر: 0.1.44 و0.1.45 و0.1.46 اتنشروا بمثبّت نصه العربي تالف.
- التصليح: `/INPUTCHARSET UTF8` على كل نداء makensis (`public-build.yml` · `build-windows.yml` · `packaging/build-win.ps1`). و`packaging/WINDOWS-BUILD-STEPS.md` بقى بيكتب الأمر الصح ويقرا الإصدار من الشجرة بدل ما يكتبه بالإيد (كان لسه بيقول `0.1.8`).
- الحالة: اتصلح — ٢٨ ديسمبر ٢٠٢٦ (0.1.47) · الوثيقة والوركفلو التاني ٢٩ ديسمبر (0.1.48)
- الدليل: رن `52377064536` — `Processing script file: "packaging\installer.nsi" (UTF8)` و`Comments after /LANG=1025: [منصة تحليل بيانات للمحاسبين والمحللين]`.
- التست: `tests/test_installer_speaks_arabic.py::test_the_compiler_is_told_the_script_is_utf8` و`test_every_documented_makensis_command_carries_the_charset` (الضابط السلبي: شيل الخيار من `build-windows.yml` ← بيسقط) و`test_the_build_steps_do_not_hardcode_an_old_version`.

## DF-303 [CI · فحص المثبت] — فحص آلي غير مكتمل: كان بيسأل NSIS عن خيار مش موجود
- الموضع: `.github/workflows/public-build.yml` (خطوة إثبات النص العربي).
- العرض: الرن `52312471978` سقط على `Cannot find path 'HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\OmniAnalyzer'` — الفحص كان بيقرا فيو الريجستري الـ64-بت، ومثبّت NSIS 32-بت بيكتب تحت `WOW6432Node`. وبعد ما اتصلح ده، الرن `52334415844` طبع الوصف الإنجليزي لتثبيت «عربي»، لأن `/LANG=` **مش خيار NSIS أصلًا** (الرسمي `/NCRC` و`/S` و`/D` وبس) — المثبّت رماه ومشي بلغة ويندوز.
- الأثر: تلات رنات كاملة ضاعت (كل واحد ~١٠٠ دقيقة سويت) على سطر فحص، والمنتج ما كانش فيه عيب في الحالتين.
- التصليح (٢٩ ديسمبر ٢٠٢٦): الفحص بيقرا الفيوين وبيشيل التثبيت في `finally` · المثبّت بقى يقرا `/LANG=` بنفسه في `.onInit` (1025/ar · 1033/en) · الفحص بقى في اتجاهين — تثبيت عربي لازم يطلع وصف فيه حروف عربية، وتثبيت إنجليزي لازم ما يطلعش عربي.
- الحالة: اتصلح — ٢٩ ديسمبر ٢٠٢٦
- الدليل: رن `52377064536` — `Comments after /LANG=1025: [منصة تحليل بيانات للمحاسبين والمحللين]` و`Comments after /LANG=1033: [A data analysis platform for accountants and analysts]`.
- التست: `tests/test_packaging_wix.py::test_the_installer_speaks_arabic_and_english` (بيشترط قراية `/LANG=` في السكربت).

## DF-302 [P18-02 · المثبت] — شاشة اختيار اللغة بتتبني قبل ما اللغات تتحمّل
- الموضع: `packaging/installer.nsi` (`Function .onInit` مع `MUI_LANGDLL_DISPLAY` قبل `MUI_LANGUAGE`).
- العرض: في 0.1.45 و0.1.46 الـmakensis طبع تحذيرين في كل رن:
  `warning: !warning: MUI_LANGDLL_DISPLAY should only be used after inserting the MUI_LANGUAGE macro(s)` و`warning 6000: unknown variable/constant "{MUI_LANGDLL_LANGUAGES_CP}" detected, ignoring`.
  يعني شاشة اختيار اللغة — اللي P18-02 بيوعد بيها — بتتبني بقايمة لغات فاضية، والجوبين عدّوا أخضر.
- السبب: نفس عيلة DF-301 — الترتيب. `MUI_LANGDLL_DISPLAY` بيقرا قايمة اللغات اللي `MUI_LANGUAGE` بيبنيها، فلازم يتعرف بعديها.
- التصليح (٢٨ ديسمبر ٢٠٢٦): `Function .onInit` اتنقلت بعد `!insertmacro MUI_LANGUAGE "Arabic"/"English"`.
- حراسة أقوى: الحراسة القديمة كانت بتسقط على `warning 7025` بس، فالتنين دول عدّوا. دلوقتي كل مكان بينده makensis (`public-build.yml` · `build-windows.yml` · `packaging/build-win.ps1`) بيسقط على **أي** سطر تحذير من makensis.
- التست: `tests/test_packaging_wix.py::test_the_installer_speaks_arabic_and_english` بقى يشترط إن `.onInit` تيجي بعد تحميل اللغات. الكونترول السلبي: نقل `.onInit` فوق `MUI_LANGUAGE` ← التست سقط، ورجّعته عدّى.
- الحالة: اتصلح — ٢٨ ديسمبر ٢٠٢٦ · **اتأكد في رن `52377064536`: صفر سطر تحذير من makensis**
- التست: `tests/test_packaging_wix.py::test_the_installer_speaks_arabic_and_english`

## DF-301 [P18-02 · المثبت] — المثبت «بلغتين» ونصوصه المخصّصة إنجليزي بس
- الموضع: `packaging/installer.nsi` (ترتيب `LangString` قبل `MUI_LANGUAGE`).
- العرض: في 0.1.45 (رن `52257851305`) الـmakensis طبع تلات تحذيرات:
  `warning 7025: "${LANG_ARABIC}" is not a valid language id, using language id 1033!` على السطور ٢١–٢٣.
  يعني التلات نصوص المخصّصة (اسم قسم التثبيت · اسم الإزالة · وصف البرنامج) اتحطّوا على **الإنجليزية (1033)** بدل العربي، والنص العربي ما دخلش الملف أصلًا. والجوب طلع **أخضر** لأن makensis بيعتبره تحذير مش خطأ، والمثبت اتكتب واتنشر.
- السبب: `LangString` لازم تكون **بعد** ما اللغة تتحمّل بـ`MUI_LANGUAGE`. الملف كان بيعلن التلات نصوص في أول الملف (قبل `!include MUI2.nsh` أصلًا)، فـmakensis رفض اللغة ورجع للإنجليزية.
- التصليح (٢٨ ديسمبر ٢٠٢٦): النصوص اتنقلت بعد `!include "MUI2.nsh"` و`!insertmacro MUI_LANGUAGE "Arabic"/"English"`.
- حراسة على مستوى البناء: كل مكان بينده makensis (`public-build.yml` · `build-windows.yml` · `packaging/build-win.ps1`) بقى يمسك اللوج و**يسقط** لو فيه `warning 7025` — رن أخضر بمثبت نصه لغة واحدة مش هيعدّي تاني.
- حراسة على مستوى الشجرة: `tests/test_packaging_wix.py::test_the_installer_speaks_arabic_and_english` بقى يشترط إن كل `LangString` تيجي بعد تحميل اللغة. الكونترول السلبي: نقل سطر واحد فوق `MUI_LANGUAGE` ← التست سقط، ورجّعه عدّى.
- الحالة: اتصلح — ٢٨ ديسمبر ٢٠٢٦ · **اتأكد في رن `52377064536`: صفر تحذير 7025 وصفر تحذير من أي نوع**
- التست: `tests/test_packaging_wix.py::test_the_installer_speaks_arabic_and_english`

## DF-300 [UI · مركز المهام] — مستطيل التركيز حوالين نص الصف بيخلي صف جدول يبان زرار
- الموضع: شجرة مركز المهام (`src/omni/ui/shell/jobs_center.py`).
- العرض: Qt بيرسم مستطيل تركيز حوالين نص الصف الحالي لما الشجرة تاخد التركيز (بعد ما المستخدم يدوس صف)، فالصف بيبان كأنه زرار.
- القياس: مفيش widget بيرسمه (الـdelegate بيرسمه)، وبيفضل بعد فلش `DeferredDelete` — وبيختفي لما الشجرة تفقد التركيز.
- التصليح: `_NoFocusBox` (delegate بيشيل `State_HasFocus` قبل الرسم) + التركيز للكيبورد بقى حد أزرق على الجدول (`QTreeView#jobsTree:focus`). القياس بعد التصليح: نفس الصف بنفس التحديد، بعلامة التركيز ومن غيرها = **نفس البكسل**.
- الحالة: اتصلح — ٢٨ ديسمبر ٢٠٢٦
- التست: `tests/test_ui_shell.py::test_a_job_row_paints_the_same_with_and_without_keyboard_focus`

## DF-296 [CI-9 · اللقطات] — سطر الإشعار بيتقص في عمود التنبيهات: مفيش لف ومفيش تمرير أفقي
- الموضع: عمود التنبيهات الشمال (`NotificationCenter` جوّه `shellDock-notificationCenter`) في نافذة ١٤٤٠.
- القياس (٢٨ ديسمبر ٢٠٢٦، نافذة ١٤٤٠×٩٠٠، `QT_QPA_PLATFORM=offscreen`): عرض الحاوية **١٨٨** · عرض القايمة **١٠٠** · عرض النص اللي `sizeHintForColumn` بيطلبه **٢٤٩** · `horizontalScrollBar().maximum()` = **٠**. يعني السطر الأطول من ١٠٠ بكسل بيتقص آخره، ومفيش أي طريقة تقرا باقيه — لا لف ولا تمرير.
- الأثر: سطر زي «ما فتحناش فاتورة-مقفولة.pdf — محتاج كلمة السر» بيتقص في نصّه في النافذة العادية. الصورة اللي بتوضّحه: `state-refused-file-window.png` (السطر بيتقص من نهايته) مقابل `state-refused-file.png` (اللوحة لوحدها بعرض ٢٦٤ فالسطر كامل).
- **ملاحظة أمانة:** ده مش عيب في المولّد — اللقطة بتصوّر اللي النافذة بترسمه فعلًا. عيب في تخطيط العمود.
- **اتصلح في 0.1.45 (٢٨ ديسمبر ٢٠٢٦):** السطر بقى بيلفّ — `NotificationCenter._fit_rows` بيحسب لكل سطر ارتفاعه من عرض القايمة (`QFontMetrics.boundingRect` + `TextWordWrap`) وبيعيد الحساب في `resizeEvent`، مع `setWordWrap(True)` و`ElideNone` والتمرير الأفقي سايب كاحتياط.
- القياس بعد التصليح (نافذة ١٤٤٠×٩٠٠): القايمة ١٨٠ · ارتفاع الصف **٤٠** بكسل (سطرين) بدل ١٧ · النص كامل «ما فتحناش فاتورة-مقفولة.pdf — محتاج كلمة السر».
- الحالة: اتصلح — ٢٨ ديسمبر ٢٠٢٦
- التست: `tests/test_ui_shell.py::test_a_notice_line_stays_readable_in_the_narrow_column`

## DF-294 [AR-34 · عربي] — التشكيل بيتشال من طبقة النص: البحث بكلمة مشكَّلة ما بيلاقيهاش
- الموضع: `src/omni/reporting/pdf_arabic.py` `_letters_cmap` (خريطة الـ`ToUnicode`).
- القياس (٢٨ ديسمبر ٢٠٢٦، على 0.1.44): تقرير فيه «اتسلّم فعلًا المرحلة» و«اتسلم فعلا المرحلة» — نص الصفحة رجّع **الاتنين «اتسلم فعلا»**، والكلمة المشكَّلة مش موجودة في الطبقة. يعني البحث والنسخ بيرجّعوا الكلمة بلا تشكيل، واللي بيدوّر على «اتسلّم» ما بيلاقيهاش.
- السبب: الخريطة بتمشي على `NFKC` لكل جليف، و`NFKC` لأشكال العرض بيرجّع الحرف الأساسي من غير علامات التشكيل اللي الكاتب كتبها.
- الخطورة: منخفضة — الناس بتكتب من غير تشكيل في الأغلب، والكلمة بترجع مقروءة. بس اللي بيكتب مشكَّل بيدوّر وما بيلاقيش.
- **تصحيح السبب (٢٨ ديسمبر ٢٠٢٦):** المشكلة **مش** في `NFKC` ولا في خريطة الـ`ToUnicode` — العلامات ما بتوصلش للصفحة أصلًا. `arabic_reshaper.reshape` بيمسح التشكيل افتراضيًا (`delete_harakat`)، فـ«اتسلّم» بتخرج من الشيبِر `[0xfe8d, 0xfe97, 0xfeb4, 0xfee0, 0xfee2]` — خمسة جليفات بلا شدة ولا فتحة. يعني مفيش جليف نربطه بالعلامة، مش إننا بنربطه غلط.
- **قياس الخيار الوحيد اللي بيصلّحه (٢٨ ديسمبر ٢٠٢٦):** تشغيل الشيبِر بـ`{'delete_harakat': False}` على نفس التقرير: «اتسلّم» بقت **موجودة** في نص الصفحة ✅، لكن **«فعلًا» لسه مش موجودة** (التنوين على ليجة لام-ألف بيضيع)، والصفحة بتتغيّر: **١٥٠ بكسل من ٦٬٥٣٠٬١٤٢ (٠٫٠٠٢٪)** عند ١٥٠ dpi — العلامات بقت مرسومة.
- **ليه مش اتعمل دلوقتي:** (١) بيغيّر الشكل البصري، وقاعدة التسليم «من غير ولا بكسل»، (٢) وبيصلّح جزء من الحالات مش كلها. **الطريق النضيف** هو `/ActualText` على marked content — النص المنطقي جنب الرسم — وده **مش موجود في ReportLab** (`beginMarkedContentSequence` مش في الـCanvas، ومفيش `ActualText` في `pdfdoc`)، فتنفيذه معناه تلاعب في content streams بعد التوليد. القرار: يتسيب مفتوح بالحد المكتوب، أو يتعمل الخيار (أ) لو محمد قبل إن العلامات تترسم.
- التست: `tests/test_reporting_pdf_arabic.py::test_the_text_layer_keeps_the_marks_the_writer_typed` — `xfail(strict=True)` بالقياس ده، فبيسقّط السويت لو حد صلّحه من غير ما يشيل العلامة.
- الحالة: open — مسجّل 2026-12-28
- التغطية: التست اللي فوق (xfail مقاس).

## DF-293 [SRV-4 · الخدمة] — رفض من غير قراية الجسم: ويندوز بيعمل reset فالعميل ما بيشوفش الـ403
- الموضع: `src/omni/service/server.py` `Handler.do_POST` · `tests/test_df16_rbac_enforced.py`
- اللي بيحصل (٢٧ ديسمبر ٢٠٢٦، رن `52109804206`): توكن بلا أدوار بيروح على `/v1/chart`، السيرفر بيرد 403 (اللوغ سجّل `"POST /v1/chart HTTP/1.1" 403`)، بس العميل وقع بـ`ConnectionAbortedError: [WinError 10053]` وهو بيقرا سطر الحالة — يعني الرد اتبعت واتفقد في الطريق. السبب: الرفض بيحصل **قبل** ما الجسم يتقرا، والسوكيت بيتقفل وفيه بايتات مش مقروءة، وويندوز بيجاوب ده بـRST بدل إغلاق هادي (لينكس بيسامح، فالتست كان بيعدي على مكنة التطوير).
- الإصلاح: الجسم بيتقرا مرة واحدة في أول `do_POST` (بالسقف `MAX_BODY_BYTES`)، والرفض بعد كده — فمفيش بايتات بتفضل في السوكيت. الترتيب اللي اتغيّر: جسم تالف مع توكن غلط بقى 400 قبل 401.
- الدليل: التستات المحلية `tests/test_service.py` + `tests/test_df16_rbac_enforced.py` → 17 passed. **والحكم الحقيقي من رن ويندوز** — الإصلاح مش قابل للإثبات على لينكس لأن الـreset مش بيحصل هناك.
- الحالة: fixed (٢٧ ديسمبر ٢٠٢٦) — مسجّل 2026-12-27
- التغطية: `tests/test_df16_rbac_enforced.py::test_df16_a_token_with_no_roles_is_refused`

## DF-292 [تسليم · الدرايف] — حزمة النسخة القديمة بتتمسح من درايف لأن الملفات بتتحدّث في نفس الـID

- الموضع: طريقة تحديث فولدر الدرايف (مش كود في الشجرة).
- اللي بيحصل (٢٧ ديسمبر ٢٠٢٦): فولدر «OmniAnalyzer 0.1.40» (‏`1xCjJtGvyM3WR7O7MKcFFCyc_xI6FYnvf`) اتحطت فيه ملفات 0.1.41
  بتحديث في نفس الـID، فالملفات بتاعة 0.1.40 مابقالهاش وجود، وأي لينك اتبعت لمحمد امبارح بقى بيفتح ملفات نسخة تانية.
  وكمان اسم الفولدر فضل «0.1.40» واللي جواه 0.1.41 — اتصلح الاسم لـ«OmniAnalyzer — أحدث نسخة كاملة» (اسم مش متغير مع النسخ).
- ليه عيب: التسليم بيتحوّل لشيء مش ثابت. اللي وصله امبارح مش اللي هيلاقيه النهاردة، ومش عارف حزمة النسخة اللي اتكلم عنها.
- الحالة: مركون — قرار الوالد (٢٧ ديسمبر ٢٠٢٦، ٣:٤٢ص) — مش عيب منتج، قرار تسليم.** الفولدر الواحد «أحدث نسخة كاملة» شغّال ومش بيضيّع حاجة،
  والنسخ القديمة في «النسخ» زي ما هي. **مفيش تغيير في بنية درايف، ومفيش سؤال اتحط لمحمد عن الموضوع ده** — الرسالة الوحيدة
  في الصباح سؤال مصادر الـ٧ قواعد. القرار يرجع لما تبقى فيه لحظة طبيعية، وبعدها ينفّذ: فولدر لكل نسخة + فولدر عام بيتحدّث.
- **مش متجرب:** مفيش تنفيذ — والبنية الحالية مقصودة لحد إشعار تاني.

## DF-291 [CI · البوابة] — جوب «Every skip on Windows» بيتقطع عند ٦٠ دقيقة والسويت بتاخد ٩١

- الموضع: `.github/workflows/goldens-windows.yml` — جوب `skips` (`timeout-minutes: 60`).
- القياس (٢٧ ديسمبر ٢٠٢٦): رن `52022797274`، الجوب بدأ ٢٣:٠٩:٢١ و«اتلغى» ٠٠:٠٩:٢٧ — **٦٠ دقيقة بالظبط**، والخطوة اللي سقطت
  هي «The whole suite with -rs, so every skip prints its reason». نفس الحكاية في الرن `52022572670`. والسويت الكاملة على
  مكنة البناء في 0.1.41 أخدت `5581.99s` = **١:٣٣:٠١** (رن `52002784585`).
- ليه عيب: المهلة أقصر من الشغل اللي المفروض يتعمل، فالجوب بيتقطع **دايمًا**، والرن كله بيتقفل `cancelled` — يعني بوابة
  بتقول «اتلغى» على شغل سليم، وده نفس عيلة «الحارس اللي بيكدب». جوب المقارنة نفسه (دليل P18-04) كان ناجح في نفس الرن.
- **الحالة: اتصلح — ٢٧ ديسمبر ٢٠٢٦.** المهلة بقت `120` دقيقة، وسبب الرقم مكتوب جنبها في الوركفلو.
- **اتحقق — ٢٧ ديسمبر ٢٠٢٦ (رن `52038030818` على `wb22:e82622ea`، بعد ما الـpreflight عدّى):** الجوب «Every skip on Windows»
  بدأ `01:27:41Z` وخلص `02:29:59Z` = **٦٢ دقيقة و١٨ ثانية**، `conclusion: success`، والسويت `8547 passed, 116 skipped, 2 xfailed
  in 3382.06s (0:56:22)`. يعني الجوب كان بيتقطع عند ٦٠ دقيقة **قبل** ما يخلص بالسويت نفسها + خطوات التثبيت — الرقم ده هو الدليل
  على إن المشكلة كانت المهلة مش الشغل. والرن كله اتقفل **completed success** (٣/٣ jobs)، وده أول رن للوركفلو يخلص `success`.

## DF-290 [UI-5 · الواجهة] — إلغاء حوار كلمة السر مابيقولش إن الملف ما اتفتحش

- الموضع: `src/omni/ui/shell/controller.py` — `ask_for_password_here`.
- القياس (٢٧ ديسمبر ٢٠٢٦، من الزرار الحقيقي في الشاشة الرئيسية على `locked.pdf`): المستخدم بيقفل حوار كلمة السر،
  واللي بيفضل على الشاشة «locked.pdf مقفول بكلمة سر. اكتبها هنا ونفتحه.» — جملة حالة، مش جملة نتيجة.
  مفيش حاجة بتقول إن العملية اتلغت وإن الملف ما اتفتحش.
- ليه عيب: نفس عيلة DF-289 بس على الطرف التاني. القارئ بيسيب الحوار ومش عارف إذا كان اتلغى ولا لسه مستني.
- **الحالة: اتصلح — ٢٧ ديسمبر ٢٠٢٦.** الإلغاء بقى سطره: «ما فتحناش locked.pdf — محتاج كلمة السر»
  (مفتاح كتالوج جديد `shell.controller.open_cancelled` في `ar.json` و`en.json`). الحالة «مقفول بكلمة سر» فضلت
  للي مش قدامه حوار (مسار بلا نافذة ظاهرة).
- التست: `tests/test_the_open_button_explains_every_refused_file.py::test_a_locked_pdf_asks_instead_of_going_silent`.
  **الضابط السالب:** رجّعت رسالة الحالة القديمة ← التست سقط؛ رجّعته ← ٤ passed (مع `test_pdf_password_field.py`: ٩ passed).
- **مش متجرب:** لـ0.1.42 — مفيش دسباتش ولا بناء منشور فيه التغيير ده.

## DF-289 [UI-5 · الواجهة] — PDF مقفول بكلمة سر بيسكت تمامًا من مسار «افتح ملف»

- الموضع: `src/omni/ui/shell/controller.py` — `load_path` (فرع كلمة السر).
- القياس (مسار المستخدم، الزرار الحقيقي في الشاشة الرئيسية، ٢٦ ديسمبر ٢٠٢٦): `locked.pdf` (PDF حقيقي مشفّر AES-256 بكلمة سر مستخدم)
  ← **مفيش حوار، مفيش رسالة، مفيش حقل كلمة سر، صفر صفوف**. شاشة الاستيراد بتعمل الصح لأن عندها حقل ظاهر في مكانها.
- ليه عيب: السكوت أسوأ من أي رسالة. المستخدم مش هيعرف إن الملف محمي، هيحسب البرنامج علّق.
- **الحالة: اتصلح — ٢٦ ديسمبر ٢٠٢٦.** الفرع بيسأل في حوار ظاهر (`ask_for_password_here`، `QInputDialog` بحقل مخفي) لما شاشة الاستيراد
  مش ظاهرة؛ والإلغاء بيقول «‹الملف› مقفول بكلمة سر. اكتبها هنا ونفتحه.» بدل ما يسكت.
- **قبل:** لا شيء. **بعد (إلغاء):** «locked.pdf مقفول بكلمة سر. اكتبها هنا ونفتحه.» · **(كلمة صح):** الملف بيتفتح، `rows = 1`.
- التست: `tests/test_the_open_button_explains_every_refused_file.py::test_a_locked_pdf_asks_instead_of_going_silent` و`::test_the_right_password_opens_the_locked_file`.

## DF-288 [UI-5 · الواجهة] — مصنف إكسل بامتداد `.csv` بيتقال عليه «الترميز غير قابل للفك»

- الموضع: `src/omni/imports/service.py` — قارئ الملفات النصية (`_preview_text` / `_text_rows`).
- القياس (٢٦ ديسمبر ٢٠٢٦): `wrong_ext.csv` (مصنف إكسل حقيقي اسمه `.csv`) ← `OMNI-IO-010` «تعذّر قراءة الملف النصي: الترميز غير قابل للفك أو الفاصل غير واضح».
- ليه عيب: الملف سليم والاسم هو الغلط، والرسالة بتودّي القارئ يدوّر في المشكلة الغلط.
- **الحالة: اتصلح — ٢٦ ديسمبر ٢٠٢٦.** القارئ النصي بيقرا أول ٤ بايتات: لو `PK` (zip) بيرفض برسالة بتقول الحقيقة.
- **قبل:** «تعذّر قراءة الملف النصي: الترميز غير قابل للفك أو الفاصل غير واضح — OMNI-IO-010»
  · **بعد:** «ده ملف إكسل بامتداد csv — غيّر الامتداد أو افتحه كمصنف — OMNI-IO-003».
- التست: `tests/test_the_open_button_explains_every_refused_file.py::test_a_workbook_named_csv_says_what_it_actually_is`.

## DF-287 [UI-5 · الواجهة] — ملف ٠ بايت بيتقال عليه «قد يكون تالفًا أو محميًا بكلمة مرور»

- الموضع: `src/omni/imports/service.py` — `workbook_sheet_and_tables`.
- القياس (٢٦ ديسمبر ٢٠٢٦): `empty.xlsx` (٠ بايت) ← `OMNI-IO-008` «تعذّر قراءة المصنف: قد يكون تالفاً أو محمياً بكلمة مرور».
  و`empty.csv` (٠ بايت) بيعمل الصح (`OMNI-IO-007` «الملف بلا صفوف»).
- ليه عيب: الحجم صفر حقيقة مقيسة، مش تخمين؛ و«تالف أو محمي» بتبعت القارئ يدوّر في سبب مش موجود.
- **الحالة: اتصلح — ٢٦ ديسمبر ٢٠٢٦.** فرع للحجم صفر قبل قراءة أسماء الأوراق.
- **قبل:** «تعذّر قراءة المصنف: قد يكون تالفاً أو محمياً بكلمة مرور — OMNI-IO-008»
  · **بعد:** «الملف فاضي (٠ بايت) — مفيش حاجة تتستورد — OMNI-IO-011».
- التست: `tests/test_the_open_button_explains_every_refused_file.py::test_a_zero_byte_workbook_says_it_is_empty`.

## DF-286 [UI-5 · الواجهة] — ملف مش بيتقرا من «افتح ملف»: السطر اللي بيفضل على الشاشة بلا سبب وبلا كود

- الموضع: `src/omni/ui/shell/controller.py` — `_on_load_failed` ← `report_problem` ← `notify`.
- اللي بيحصل (قياس من مسار المستخدم، ٢٦ ديسمبر ٢٠٢٦): زرار «افتح ملف» في الشاشة الرئيسية
  (`home.action_chosen` ← `choose_file` ← `load_path`) على `badtypes.csv`:
  - الحوار: «مش قادر أفتح badtypes.csv» / «[OMNI-IO-007] الملف بلا صفوف، لا شيء لاستيراده» — السبب موجود.
  - الـnotification اللي بيفضل على الشاشة بعد ما الحوار يتقفل: «مش قادر أفتح badtypes.csv» — **بلا سبب وبلا كود**.
  - سطر شريط الحالة: «مش قادر أفتح badtypes.csv — OMNI-IO-007» — كود بلا سبب، والسبب في التلميح بس.
- ليه عيب: نفس عيلة DF-283. بعد ما الحوار يتقفل، اللي على الشاشة سطر مالوش تفسير، والقارئ مايعرفش الملف اترفض ليه.
- **الحالة: اتصلح — ٢٦ ديسمبر ٢٠٢٦.** `report_problem(headline, detail, notice="")` بقى بيبعت `notice` للـnotification،
  و`_on_load_failed` بيبني السطر من الكتالوج (`shell.controller.load_failed_why` في `ar.json` و`en.json`) بالشكل المتفق
  عليه في DF-283: جملة عربية كاملة، بعدها السبب، بعدها الكود وسم في آخر السطر — والكود اللي جوّه السبب بيتشال عشان مايتكررش.
- السطر بعد الإصلاح: «مش قادر أفتح badtypes.csv — الملف بلا صفوف، لا شيء لاستيراده — OMNI-IO-007».
- **التست:** `tests/test_a_failed_open_says_why_and_which_code.py` — بيضغط الزرار الحقيقي في الشاشة الرئيسية على ملف حقيقي مش بيتقرا،
  بيقرا الـnotifications، وبيتأكد إن السطر فيه اسم الملف والسبب وكود **واحد** في الآخر، وإن الحوار فيه السبب كمان.
  **الضابط السالب:** رجّعت `notify(headline)` القديم ← التست سقط؛ رجّعته ← عدّى (مع `test_no_message_reads_like_code.py`
  و`test_ui_import_measurement.py`: **٢١ passed**).
- **مش متجرب:** مفيش دسباتش لـ0.1.41 لسه — الإصلاح على الشجرة بس.

## DF-284 — ترتيب التابات في الدليل مقابل الشريط: أداة القياس كانت بتبني نافذة تانية

- **الحالة: مقفول — مش عيب منتج (٢٦ ديسمبر ٢٠٢٦).**
- **الادعاء:** بوابة الجودة قاست `SAME_ORDER = False`: الدليل بيقول «… قرارات الصفوف · التحليل · الضريبة · لوحات …» والشريط عندها «… لوحات · التحليل · قرارات الصفوف … والضريبة قبل الأخير».
- **القياس على الشجرة نفسها (`wb22:fe94539c`)، نافذتين:**
  - `desktop.build_window([])` — نفس المسار اللي اختصار Start بياخده: **١٧ تاب**، والترتيب
    `الرئيسية · القوالب · استيراد · البيانات · التصميم · المحرّكات · جداول المستند · قرارات الصفوف · التحليل · الضريبة · لوحات · فحص الجدول · كشف البنك والمطابقة · مقارنة المصادر · الخبراء المعتمدون · قفل الشهر · PDF → إكسل`
    — **مطابق لسطر الدليل بالحرف**.
  - `main_window(model, …, frame=None)` مباشرة (زي أداة القياس): **١٦ تاب**، والترتيب
    `… المحرّكات · جداول المستند · لوحات · التحليل · قرارات الصفوف · … · قفل الشهر · الضريبة · PDF → إكسل`
    — **مطابق للادعاء بالحرف**.
- **السبب:** الترتيب بيتحدّد بعد `_after_load` (تصنيف الملف ← `apply_content_kind`). أداة القياس مابتمرّش على الخطوة دي، فبتفضل على ترتيب «مش متأكد» (= `TABS` الخام)، وناقصة «التصميم» لأن `frame=None`.
- **ليه مش عيب:** الدليل بيوصف اللي محمد بيشوفه؛ البرنامج بيفتح على ملف نموذجي مصنَّف محاسبي، فالترتيب هو اللي في الدليل.
- **تصحيح ٢٦ ديسمبر ٢٠٢٦ (بعد DF-285):** الترتيب اللي فوق اتقاس على `wb22:fe94539c` **قبل** تثبيت الترتيب. القياس على الشجرة الحالية
  (نافذتين: `build_window([])` و`build_window(['--file', xlsx])`): **١٧ تاب في الاتنين، ونفس الترتيب حرف بحرف** —
  `الرئيسية · القوالب · استيراد · البيانات · التصميم · المحرّكات · جداول المستند · لوحات · التحليل · قرارات الصفوف ·
  فحص الجدول · كشف البنك والمطابقة · مقارنة المصادر · الخبراء المعتمدون · قفل الشهر · الضريبة · PDF → إكسل` —
  واللي بيتغيّر هو **التاب النشط** بس (البيانات بلا ملف، وكشف البنك والمطابقة مع كشف). سطر الدليل
  (`docs/user/guide-ar.md:80`) مطابق للترتيب ده حرف بحرف، فالترتيب الثابت **هو** ترتيب الدليل، والترتيب القديم
  اللي في الإدخال ده بقى تاريخ مش حالة.
- **الدرس:** الحارس (`tests/test_the_guide_names_only_what_exists.py`) بيقارن الدليل بالـQTabBar فعلًا، بس **في نافذة `build_window`**؛ وأداة خارجية بتبني نافذة تانية فبتشوف ترتيب تاني. أي قياس خارجي للترتيب لازم يبني بـ`desktop.build_window`، مش بـ`main_window` مباشرة.
- **اتجرب واترجّع:** توحيد ترتيب «مش متأكد» مع ترتيب الملف المحاسبي كان هيخلي النافذتين متطابقتين، **بس** بيكسر قاعدة محروسة («مش متأكد = كل التابات أساسية، مفيش تاب بيتلم»). اترجّع، والشجرة زي ما هي.

## DF-283 [UI-5 · الواجهة] — الكود الداخلي بيتعامل بطريقتين: مش موجود خالص في رسالة الاستيراد، ووسم في آخر رسالة الفتح

- الموضع: `src/omni/ui/shell/import_screen.py` (رفض الاستيراد) · `src/omni/ui/window.py` (سطر فشل التحميل `loadFailureNote`).
- اللي بيحصل: رفض الاستيراد بيقول «الملف مرفوض — <الجملة>» والكود في التلميح بس؛ وفشل الفتح بيقول «مش قادر أفتح <الملف> — OMNI-IO-015» بالكود كوسم في آخر السطر. الاتنين مقبولين تحت القاعدة («الكود ممنوع يقطع الجملة»)، بس مش متناسقين: نفس النوع من الحدث بيعرض الكود في مكان وبيخفيه في مكان.
- قرار الوالد (٢٦ ديسمبر ٢٠٢٦): «سجّلها لـ0.1.40: وحّد السلوك، وأنا أرجّح إن الاتنين يبقى فيهم وسم في الآخر، لأن الكود بيساعد محمد يوصف المشكلة.»
- اللي «متحل» معناها: الاتنين بنفس الشكل — جملة عربية كاملة، بعدها فاصل، بعدها الكود كوسم في آخر السطر؛ والكود الكامل (مع التفاصيل) في التلميح وفي «انسخ تفاصيل الخطأ». والحارس (`test_no_message_reads_like_code.py`) بيقيس الموضع في الحالتين.
- الحالة: **اتصلح — ٢٦ ديسمبر ٢٠٢٦.** الرسالتين بقوا بنفس الشكل: جملة عربية كاملة، بعدها فاصل، بعدها الكود وسم في آخر السطر.
  - الاستيراد: `الملف مرفوض — <الجملة> — OMNI-RDR-077` (الكتالوج: `shell.import.refused_message` بقى بياخد `{code}`)، والكود الكامل في التلميح `كود الخطأ: …` وفي «انسخ تفاصيل الخطأ».
  - فتح الملف: `مش قادر أفتح <الملف> — OMNI-IO-015` زي ما هو.
  - الحارس (`test_no_message_reads_like_code.py`) بقى بيقيس الموضع: الكود ممنوع يقطع جملة عربية، ومسموح وسم بعد آخر فاصل.
- **التست:** `tests/test_ui_import_measurement.py` — التلاتة بيقاروا آخر السطر بالكود (`endswith` بعد شيل علامات الاتجاه) وبيتأكدوا إن الجملة العربية كاملة وإن التلميح فيه الكود. **الضابط السالب:** قبل التغيير كانوا بيسقطوا لأن الكود مش في السطر خالص.

## DF-281 [UI-5 · الواجهة] — «إلغاء المهمة» زرار مفعّل ومركز المهام فاضي

- الموضع: `src/omni/ui/shell/jobs_center.py` (زرار الإلغاء وجدول المهام).
- اللي بيحصل: في مركز المهام وهو فاضي تمامًا، الزرار ظاهر **مفعّل** وبيلبس الأحمر («إلغاء المهمة»)، ومفيش صف مختار يتلغي. القياس (٢٥ ديسمبر ٢٠٢٦، `wb22:fe94539c`، لقطة `jobs-center-0139.png`): الـdock مفتوح، الجدول صفر صفوف، والزرار `isEnabled()` بترجّع `True`.
- ليه عيب: نفس عيلة «الزرار الساكت» — محمد هيضغطه ومش هيحصل حاجة، وبعدها مش هيثق في باقي الأزرار.
- اللي «متحل» معناها: الزرار يبقى `setEnabled(False)` لما مفيش صف مختار، ويتفعّل لما يكون فيه صف مختار، ويتعطّل تاني لما الاختيار يتشال. والتست بيضغط الزرار الحقيقي في نافذة حقيقية: ضغطة على مركز فاضي مابتغيّرش حاجة، وبعد اختيار صف بيتفعّل.
- الحالة: **اتصلح — ٢٦ ديسمبر ٢٠٢٦.** الزرار بقى `setEnabled(False)` وهو فاضي، وبيتفعّل لما يتحدد صف شغله لسه ما خلصش (`_sync_cancel` على `itemSelectionChanged`)، وبيتعطّل تاني لما المهمة تخلص أو الاختيار يتشال.
- **التست (بيضغط الزرار الحقيقي في نافذة حقيقية):** `tests/test_the_jobs_centre_cannot_cancel_nothing.py` — ٣: الزرار ميّت والمركز فاضي · بيتفعّل مع صف مختار ويتقفل بعد ما المهمة تخلص · الضغط من غير اختيار ما بيغيّرش حاجة. **الضابط السالب:** بالكود القديم ٢ من ٣ سقطوا.

## DF-282 [UI-5 · الواجهة] — المركز الفاضي ما بيقولش إنه فاضي

- الموضع: `src/omni/ui/shell/jobs_center.py` (جدول المهام).
- اللي بيحصل: المركز مفتوح، الجدول صفر صفوف، وتحت الأعمدة مساحة كبيرة بيضاء بلا كلمة. القياس (٢٥ ديسمبر ٢٠٢٦، `wb22:fe94539c`، لقطة `jobs-center-0139.png`): صفر صفوف، ومفيش أي عنصر نصي في الجدول أو تحته.
- ليه عيب: الشاشة الفاضية من غير كلام بتبان بايظة مش فاضية — محمد مش هيعرف إن دي الحالة الطبيعية.
- اللي «متحل» معناها: سطر في المساحة الفاضية يقول «مفيش مهام شغالة دلوقتي»، ويختفي أول ما تبدأ مهمة. والتست بيفتح المركز في نافذة حقيقية ويقرا النص.
- الحالة: **اتصلح — ٢٦ ديسمبر ٢٠٢٦.** سطر `shell.jobs.empty` («مفيش مهام شغالة دلوقتي») بيظهر والمركز فاضي وبيختفي أول ما تبدأ مهمة.
- **التست:** نفس الملف — `test_the_cancel_button_is_dead_while_the_centre_is_empty` بيقرا نص السطر من الكتالوج ويقارنه، و`test_the_button_lives_only_with_a_selected_running_job` بيتأكد إنه اختفى مع أول مهمة. **الضابط السالب:** بالكود القديم السطر مش موجود فالتست بيسقط.

## DF-07 — Storage is not encrypted at rest, and the key sits beside the data
- الحالة: **اتصلح** — (أ) ١٤ ديسمبر ٢٠٢٦، والتحقق الكامل ٢٥ ديسمبر ٢٠٢٦ (`0.1.37`)

**القياس اللي اتاخد يوم الإقفال (٢٥ ديسمبر ٢٠٢٦، قياس محلي — التستات المذكورة في الشجرة):** مشروع مشفّر اتعمل
من `Project.create(..., encrypt=True)` ببروفايل مؤقت (`OMNI_PROFILE_DIR`).
اللي على القرص جوه مجلد المشروع: `manifest.json` · `catalog.db` · `journal.jsonl` ·
`objects/` · `tmp/` · `keys/recovery.key` — و**مفيش `keys/project.key`**. البيان
بيقول `"key_location": "profile"` و`"key_protection": "plain-v1"` (الجهاز ده
مفيهوش DPAPI)، والمفتاح نفسه في `$OMNI_PROFILE_DIR/projects/<project_id>.json`.
وسطر الحماية على نفس المشروع بيقول الحقيقة: «المشروع ده مش مشفّر: مفتاحه في
بروفايل المستخدم من غير حماية من نظام التشغيل».
`keys/recovery.key` مش مفتاح خام: `seal_entry` (`src/omni/storage/recovery.py:181`)
بيكتب مفتاح الداتا ملفوف بمفتاح ورقي، فنسخة من المجلد لوحدها مش بتفتح حاجة.
**التستات:** `tests/test_key_protection.py` (البروفايل ملفوف بـDPAPI ومفيهوش المفتاح
خام، ومشروع منسوخ بيرفض على جهاز تاني) · `tests/test_p3_07_key_leaves_the_project.py`
(الهجرة من `keys/project.key` للبروفايل) · `test_p3_07_store_put_encrypts.py` ·
`test_p3_07_remember_key.py` · `test_p3_07_status_line_is_real.py` ·
`test_key_recovery.py` · `test_project_key_truth.py` → **53 passed**.
**اللي لسه مش متحقق منه (مسجّل، مش مخفي):** نداء DPAPI الحقيقي على حساب ويندوز
مفيش تست بيشغّله — كل التستات بتثبّت backend مزيّف، وجوب ويندوز بيعمل `--check`
على برنامج من غير مشروع مشفّر. يعني اللي متحقق إن الشكل صح والضوابط بتشتغل، مش إن
CryptProtectData اتنادى على مكنة محمد. و«احمي بعبارة» كخطوة في الشاشة لسه مش موجودة
(الموجود `omni store put --encrypt --passphrase-stdin` للمخزن).
- **تحديث (14 ديسمبر 2026) — الجزء (a) اتقفل، و(b) لسه:** `omni store put --encrypt` بقى
  بياخد عبارة سر (سؤال مخفي، أو `--passphrase-stdin`)، وبيشتق المفتاح بـscrypt
  (`EncryptionKey.from_passphrase`)، والملح بيتخزن في `<root>/kdf.json` (الملح مش سر، ولازم
  يتخزن عشان نفس العبارة تطلع نفس المفتاح). المفتاح نفسه **مش** بيتكتب جنب الداتا.
  الدليل: `tests/test_p3_07_store_put_encrypts.py` — 3 passed: العلامة مش موجودة في بايتات
  الكائن المشفّر، الـJSON بيقول `"encrypted": true` بـ`key_id`، و`store get` بنفس العبارة
  بيرجّع الملف زي ما هو، وبعبارة غلط بيرفض. وبدون `--encrypt` السلوك القديم زي ما هو
  (والعلامة بتظهر في البايتات — الضابط السالب).
  **التسمية في الواجهة تفضل «التخزين غير مشفّر»** لحد ما (b) يتقفل، لأن المشاريع لسه
  بتحفظ المفتاح في `keys/project.key` جنب الداتا.
- **(أ) اتقفل بالكامل (14 ديسمبر 2026):** «افتكر على الجهاز ده» اتنفذ —
  `omni store put --encrypt --remember` بيلفّ المفتاح بـ`keyprotect.wrap` وبيحفظه في
  `$OMNI_PROFILE_DIR` (افتراضيًا `~/.omni/remembered/<hash>.json`، صلاحية 600) **مش جوه
  مجلد المخزن**، و`omni store get` من غير عبارة سر بيستخدم المفتاح الملفوف. ولو الجهاز
  مالوش DPAPI (زي لينكس) الأمر **بيرفض** بـ`BadParameter` بدل ما يحفظ المفتاح خام —
  الضابط: `tests/test_p3_07_remember_key.py` (3 passed: الرفض من غير backend، الفتح من غير
  عبارة سر مع backend، وفشل الفتح على «جهاز تاني» لما الـbackend يختفي).
  **الباقي هو (b) بس، وهو اللي بيفتح التسمية.**
- **الجزء (أ) من الهجرة اتنفذ (14 ديسمبر 2026) — المفتاح بقى برّه مجلد المشروع:**
  `Project.open` بينقل المفتاح لبروفايل المستخدم (`$OMNI_PROFILE_DIR` أو `~/.omni`،
  `<project_id>.json`، صلاحية 600) ملفوفاً بـ`keyprotect.wrap`، وبيمسح
  `keys/project.key` من المجلد، وبيسجّل `key_location: profile` في البيان. **مفيش إعادة
  تشفير ومفيش تغيير في أي كائن مشفّر، ومفيش سؤال للمستخدم.** الترتيب مقصود: المفتاح
  بيتكتب في البروفايل ويتأكد إنه بيفك بنفس الـ`key_id` **قبل** ما الملف يتمسح، فلو الجهاز
  قفل في النص المشروع لسه بيفتح، والتكرار آمن (فتح تاني مابيلمسش المفتاح).
  `keys/recovery.key` بيفضل **جوه** المشروع: هو الطريق الراجع للنقل لجهاز تاني.
  - الدليل: `tests/test_p3_07_key_leaves_the_project.py` — 6 passed (المفتاح خرج من
    المجلد والمخزن لسه بيعمل round-trip · مفتاح الاسترجاع سايب مع المشروع · الفتح مرتين
    مابيغيّرش المفتاح · مجلد منسوخ على بروفايل فاضي بيرفض بـ`OMNI-STORE-074` وبيقول
    استخدم مفتاح الاسترجاع · شكل ما بعد النقل · الجملة بتاعة الحماية بتوصف البروفايل).
  - **الجملة الصادقة اتغيّرت كمان:** بعد النقل، «أي حد يفتح مجلد المشروع يقدر يقرا
    المفتاح» بقت كذب — المفتاح مش في المجلد. `protection_note_ar` بقى بياخد مكان المفتاح
    (`project` / `profile`)، والجملة الجديدة: «المشروع ده مش مشفّر: مفتاحه محفوظ في بروفايل
    المستخدم على الجهاز ده من غير حماية من نظام التشغيل… مجلد المشروع لوحده مابقاش فيه المفتاح.»
  - **مرجع متجمّد للشكل الجديد:** `tests/fixtures/project-v1-profile-key` (مجلد من غير
    `keys/project.key`، ومفتاح الاسترجاع معاه)، بيتولّد بـ`scripts/make_project_fixture.py --after-move`.
- **سطر الحماية في الديسكتوب (14 ديسمبر 2026):** `MainWindow` بقى بياخد
  `protection_note` وبيعرضه في شريط الحالة كسطر واحد (`QLabel#protectionNote`)،
  والسطر بيختفي لما النص فاضي. النص القصير من نفس المصدر:
  `protection_headline_ar(payload, location)` في `keyprotect.py` — والنسخة الطويلة
  (`protection_note_ar`) لسه اللي بيقراها `omni project info`. الحالتين:
  - مفتاح في البروفايل، من غير DPAPI: «المشروع ده مش مشفّر: مفتاحه في بروفايل المستخدم من غير حماية من نظام التشغيل»
  - مفتاح ملفوف بـDPAPI: «المفتاح محمي على الجهاز ده، ومش بينتقل مع المجلد»
  **الحقيقة اللي مش هتتلطّف:** على جهاز مفيهوش DPAPI (لينكس) المفتاح في البروفايل **مش ملفوف — هو base64**.
  أي برنامج بيشتغل بحساب المستخدم يقدر يقراه؛ اللي اتحسّن إن نسخ مجلد المشروع مابقاش
  يجيب المفتاح معاه. مفيش «مشفّر» مكتوبة في أي مكان.
  - **السطر بقى حقيقي (14 ديسمبر 2026):** بيتحسب من الملف اللي اتفتح، مش من نص جاي من برّه.
  `omni/ui/shell/protection.py::protection_headline_for(path)` بيقرا **من غير ما يفتح**
  المشروع (مفيش `Project.open`، فمفيش ترحيل ولا كتابة في الـjournal بسبب فتح ملف بيانات):
  بيدوّر على أقرب مجلد فوق الملف فيه `manifest.json` سليم فيه `project_id` و`format_version`
  → يقرا `encryption.enabled` ومكان المفتاح الفعلي (`keys/project.key` ولا البروفايل).
  - ملف جوه مشروع تخزين مشفّر → سطر حالة المفتاح.
  - ملف جوه مشروع تخزين من غير تشفير → «المشروع ده مش مشفّر: أي حد يفتح المجلد يقرا كل حاجة».
  - **ملف عادي برّه أي مشروع → السطر مايظهرش خالص** (مش بيقول «مش مشفّر» عن حاجة مش عارفها).
  - مشروع مشفّر ومفتاحه مش في المجلد ولا في البروفايل → السطر مايظهرش (حالة مش معروفة).
  `MainWindow.apply_load` هو اللي بينادي الحساب ده بعد ما الملف يتحمّل، فمفيش أي واجهة
  بتسلّم النص. الدليل: `tests/test_p3_07_status_line_is_real.py` — 4 passed (مشروع مشفّر →
  السطر ظاهر بنص `protection_headline_for` · ملف عادي → مفيش سطر · مشروع من غير تشفير →
  «مش مشفّر» · مفتاح ضايع → مفيش سطر)، والاتنين بيتفتحوا بملف حقيقي مش بنص.
  واللقطات التلاتة (plain / dpapi / ملف عادي) اتعملت من نفس المسار ده واتفتّشت بالعين.
- **اللي لسه فاضل قبل ما التسمية تتغيّر:** (1) مسار الإنشاء — المشروع الجديد لسه بيكتب
  `keys/project.key` جنب الداتا (`project.py::create`)، فلازم يمشي على نفس النقل؛
  (2) شريط الحالة في الديسكتوب — التسمية مش معروضة في `src/omni/ui` خالص (صفر نتائج
  لـ`protection`)، والـCLI بيعرضها في `omni project info`؛ (3) (ب) «احمي بعبارة» كخطوة
  اختيارية بعدها. لحد ما (1) و(2) يخلصوا، الواجهة تفضل «التخزين غير مشفّر».

One defect in two parts. Fixing (a) alone makes the screen say "encrypted"
while the data is still unprotected, which is worse than silence. Both parts
close together.

### (a) `omni store put` writes the object in plaintext

**Where:** `src/omni/cli/main.py:284-294` builds `ContentAddressedStore(root)`
with no key.

**What it does:** a value written through `omni store put` lands in
`.omni-store/objects/…` as plaintext, and the command's own result reports
`"encrypted": false, "key_id": null`. Measured 2026-12-10: a marker string
written this way was found verbatim in the stored object's raw bytes.

### (b) The project key is stored next to the data it protects

**Where:** `src/omni/storage/project.py:219-222` saves the key to
`<project>/keys/project.key`, inside the project directory.

**What it does:** anyone who copies the project folder copies the key and the
ciphertext together, so even an encrypting `put` would protect nothing.

### What "fixed" means

1. Stored bytes never contain the value as text, and the result reports
   `encrypted: true` with a key id.
2. The key is not beside the data: it is held by DPAPI under the user's Windows
   account, or by a passphrase, and a printed recovery key exists for the case
   where the account or machine is lost.
3. The interface states the truth in both cases: encrypted, or
   **«التخزين غير مشفّر»** in plain words. It never says "encrypted" while (b)
   is still open.

**Visible to the user:** yes. Until this is fixed the interface says
«التخزين غير مشفّر». Silence is not an option.

**Recorded:** 2026-12-10.

---
## DF-08b — The numeral reader is wired but off by default: it is not ready for delivery

- **الحالة: مفتوح — القارئ مطفي افتراضيًا في المنتج والـCLI لحد ما التلاتة اللي تحت يتصلحوا.**
- **الموضع**: `src/omni/extract/engine.py` (`ExtractOptions.numerals = False`)، والنداء الوحيد لـ`read_numbers` جوه `_read_numerals`.
- **ليه**: تلات حالات بترجّع رقم غلط من غير حجب، ورقم غلط في برنامج محاسب أسوأ من مفيش قارئ:
  1. الصفر العربي بيسقط في الخطوط العادية: «٣٧٤٨٢٥١٦٠» → `37482516` (أصغر ١٠٠ مرة) و`tier=read`. `DOT_ZERO_MAX_HEIGHT=6` مش بيلقط صفر أكبر من ٦px، وقاعدة شكل الصفر بترفض المدوّر، و`_dropped_inside` مابيشوفش الصفر الساقط في طرف الرقم.
  2. الفواصل بتتبلع: «١,٢٣٤.٥٦» → `123456` (×100)، و«٢٠٢٦/١١/٠٤» → «22611» + «4». `merge_into_words` بتشيل كلمة الـOCR وتحط أرقام بلا فاصل.
  3. الأرقام اللاتينية على صفحة عربية بتتحول غلط: «2026/778899» → «٥»/«٥٥»، ورقم الفاتورة بقى `5555` بدل `9988776202`. بوابة ≥35% عربي بتسمح بده؛ القرار: أي توكن فيه أرقام لاتينية مايتلمسش.
- **الأثر على محمد**: مفيش، طول ما هو مطفي. لو اتشغّل قبل الإصلاح، مبلغ في فاتورة مسحوبة يتقرا أصغر ١٠٠ مرة من غير تحذير.
- **اللي بيشغّله**: `ExtractOptions(numerals=True)` بالاسم، أو التستات اللي بتقيسه.
- **تحديث (١٦ ديسمبر ٢٠٢٦) — اتنين من التلاتة اتقفلوا بالتست، والتالت لسه:**
  - **الحالة (٢) الفواصل: اتقفلت.** `_keeps_separators` في `numerals.py` بتحط أرقام القارئ
    جوّه فواصل كلمة المحرّك نفسها لما عدد الأرقام يتطابق، والقارئ بيحتفظ بحروفه.
    «١,٢٣٤.٥٦» بترجع «١,٢٣٤.٥٦» (`to_ascii` → `1,234.56`) مش `123456`.
    الدليل: `tests/test_extract_numerals.py::test_the_printed_separators_survive_the_readers_digits`.
  - **الحالة (٣) اللاتيني: اتقفلت بقاعدة أضيق من اللي كانت مكتوبة هنا.** القاعدة المكتوبة
    («أي توكن فيه أرقام لاتينية مايتلمسش») كانت هتمنع القارئ من أهم حالاته: المحرّك بيقرا
    «٥٠» كـ`00` (لاتيني)، والقاعدة دي كانت هتسيب `00` زي ما هو —
    والتست `test_the_engines_wrong_digits_are_replaced_and_its_letters_kept` بيثبت إن ده
    سلوك مطلوب. القاعدة اللي اتنفذت: **القراءة بتحل محل الكلمة بس لما عدد الأرقام يتطابق**؛
    لو مختلف، القراءة تتشال والكلمة تفضل زي ما المحرّك قراها. «2026/778899» مع قراءة من
    رقم واحد (`٥`) بترجع «2026/778899» زي ما هي.
    الدليل: `::test_a_reading_that_disagrees_on_the_digit_count_leaves_the_word_alone`.
  - **الحالة (١) الصفر الساقط: اتقفلت (١٦ ديسمبر ٢٠٢٦).** السبب كان سقفًا مطلقًا:
    `DOT_ZERO_MAX_HEIGHT = 6` بكسل كان بيرفض الصفر المدوّر قبل ما يبص على الرقم اللي جنبه،
    وعند 300dpi و14pt الصفر بيتطبع نقطة 8×7. السقف بقى **نسبي** لارتفاع الرقم المجاور
    (`max(DOT_ZERO_MAX_HEIGHT, DOT_ZERO_MAX_SHARE × ارتفاع الرقم)`)، والحد المطلق بقى أرضية
    مش سقف. الفاصلة والحركة لسه بيترفضوا من اختبار الشريط (الفاصلة تحت شريط الرقم والحركة فوقه).
    **القياس على الخط المشحون `IBMPlexSansArabic` عند 300dpi، الرقم المطبوع `٣٧٤٨٢٥١٦٠`:**
    حجم ١٤ → `٣٧٤٨٢٥١٦٠` (٩ أرقام، زي المطبوع) قبل الإصلاح كان `٣٧٤٨٢٥١٦` (٨ أرقام).
    حجم ١١ → `٣٧٤٨٢١٦٠`: الصفر بقى بيتقري، والناقص بقى **الـ٥** (المصنّف بيرجّع `?` بثقة ٠٫٩٠)،
    وده عيب تصنيف على مقاس صغير مش واحد من التلاتة. حجم ٩ → ٧ أرقام لنفس السبب.
    الدليل: `tests/test_extract_numerals.py::test_a_round_zero_is_read_not_dropped` ·
    `::test_a_comma_is_never_promoted_to_a_zero` (الضابط السالب: الفاصلة مش بتتحول صفر).
- **اللي فاضل**: القارئ **لسه مطفي افتراضيًا** (`ExtractOptions.numerals = False`) رغم إن التلاتة اتقفلوا: القرار محتاج قياس شامل على فاتورة مسحوبة حقيقية يقول إن قراءة القارئ أحسن من قراءة المحرّك من الأول للآخر. + تست بيقارن **القيمة المطبوعة بالمقروءة** (التستات الحالية بتتحقق من وجود القراءة والطبقة والمكان، مش من `value`)، وربط ثقة القارئ وطبقة القراءة بالتقرير.

## DF-08 — Arabic OCR does not read Eastern-Arabic numerals back
- الحالة: مفتوح — **موقوف على مدخل من المستخدم** (صورة فاتورة مطبوعة من مكتب محمد)،
  مش قيد العمل. كل الأرقام المتاحة فوق على **ورق مولّد**، والهارنس الحالي مش بيدي رقم
  يتبني عليه قرار شحنة. القرار (٢٥ ديسمبر ٢٠٢٦): **مفيش مصنّف أرقام في 0.1.38**؛
  المسار الجدي بيتفتح لما الصورة تيجي، وساعتها الشبكة الالتفافية على سكانر حقيقي
  تبقى قياس مش تخمين.

**Where:** `src/omni/extract/ocr.py`, the OCR path a scanned Arabic page goes
through.

**قياس ٢٨ ديسمبر ٢٠٢٦ — الـdpi مش هو الرافعة (والقياس بقى ممكن على لينكس):**
- التجهيز: `tesseract` موجود على الجهاز، وكان ناقصه ملفات اللغة بس. نزّلت `ara.traineddata`
  (tessdata، ٢٫٤٩ ميجا) وحطّيته في `~/tessdata` مع `configs/` و`tessconfigs/` و`pdf.ttf`،
  و`omni.extract.ocr.available_languages()` بقى بيرجّع `('ara', 'eng', 'osd')`. يعني DF-08
  بقى **قابل للقياس محليًا** بدل ما يتساب للسكيب «no Arabic language data here».
- البيسلاين اتأكد بالحرف: صفحة ٤، `ara+eng`، 300 dpi → **recall 0.167 (٢ من ١٢)**، نفس الرقم
  المسجّل في ١٠ ديسمبر. الحقيقة: `01 03 05 1 25 31 52 6202 7 74 82 ۱`، والمقروء:
  `0 01 073 1 17 5 57 70 775 78 9`.
- **مسح dpi على ٣ صفحات** (`pymupdf` رندر، `tesseract -l ara+eng --psm 3 tsv`):

  | صفحة | حقيقة | 300 dpi | 400 dpi |
  | --- | --- | --- | --- |
  | ٣ | ٩ | recall 0.222 (أرقام مخترعة ٤) | recall 0.222 (٦) |
  | ٤ | ١٢ | 0.167 (٧) | 0.250 (٧) |
  | ٦ | ١٨ | 0.222 (١٠) | 0.222 (١١) |

- **الخلاصة:** رفع الدقة من ٣٠٠ لـ٤٠٠ بيدّي رقم واحد زيادة على صفحة واحدة بس، وبيخترع أرقام
  أكتر على الصفحتين التانيتين. **مفيش تحسين عام**، ومش هغيّر default الـdpi في المنتج على
  صفحة واحدة. السبب الحقيقي هو اللي فوق: الموديل المشحون فيه `٠` و`١` بس من الأرقام الهندية،
  فالـ٢٣٤٥٦٧٨٩ بيتقروا حروف. الرافعة الحقيقية **موديل فيه الأرقام** (أو مصنّف أرقام مخصص)،
  مش preprocessing ولا dpi.

**قياس ٢٨ ديسمبر ٢٠٢٦ — تلات موديلات tesseract، نفس التلات صفحات: مفيش واحد بيقرا الأرقام دي.**

| الموديل | صفحة ٣ (٩ أرقام) | صفحة ٤ (١٢) | صفحة ٦ (١٨) |
| --- | --- | --- | --- |
| `tessdata` (main) | 0.222 | 0.167 | 0.222 |
| `tessdata_fast` | 0.000 | 0.167 | 0.111 |
| `tessdata_best` | 0.222 | **0.250** | 0.111 |

وأحسن رقم في الدنيا (best، `-l ara` لوحده، psm 3، صفحة ٤) = **0.250**. جرّبت كمان `--psm 6` (0.167) و`ara+eng` (0.250) وdpi من ٣٠٠ لـ٦٠٠ (الجدول اللي فوق). **مفيش تركيبة وصلت ٠٫٨**، وأغلب «الأرقام» اللي بتطلع مخترعة (٦–١٠ في الصفحة).

**الخلاصة، بالحرف:** tesseract — بأي موديل عربي رسمي متاح (main · fast · best) وبأي dpi أو psm جربته — **مش بيقرا الأرقام الهندية في الورق ده**. المشكلة مش في نداءنا ولا في المعالجة المسبقة ولا في دقة الرندر: أقرب موديل بيقرا رُبع الأرقام. اللي يقفل البند هو **محرك تاني** (أو مصنّف أرقام مخصص مدرّب على الخطوط دي)، والقرار ده مش قرار هندسي بحت — تكلفته واعتماديته تتقرر.

**قياس متكرر (٢٥ ديسمبر ٢٠٢٦، نفس المكنة، نفس الموديل):** `combine_tessdata -u
/tmp/tessdata/ara.traineddata /tmp/ara_unpack/ara.` وقراءة `ara.lstm-unicharset`:
**٨٥ حرفًا**، والأرقام الهندية اللي فيه **`٠` و`١` بس** — `٢٣٤٥٦٧٨٩` مش موجودة
خالص، والأرقام اللاتينية `0-9` كلها موجودة. يعني التشخيص اللي تحت لسه صح على
الموديل المشحون، والفجوة في الموديل مش في نداءنا ليه.

**قياس المسار التالت: مصنّف أرقام صغير (٢٥ ديسمبر ٢٠٢٦، `/downloads/df08/exp.py` و`exp2.py` (الهیارنس كله في `/downloads/df08/`: exp.py–exp6.py وصور السطور في `pages/`)):**
- **(أ) المحرك المشحون على أرقام مولّدة:** ١٢ رقم شبيه بالفاتورة، خطوط مختلفة
  (Cairo · Tajawal · IBM Plex Arabic · Noto Sans Arabic)، تشويش ١٢ وblur ٠.٦:
  `tesseract -l ara --psm 7` قرأ **١/٤٩ رقم صح و٠/١٢ رقم كامل**. أمثلة: «٢٦٠١» ← «ام»،
  «٠٨٤٢» ← «-167»، «٦٠٦٨٣» ← «>.». يعني مش «ضعيف» — بيقرا حروف مكان الأرقام.
- **(ب) مصنّف بسيط (أقرب جار على البكسل، بلا تدريب حقيقي):** أول محاولة ببكسل خام
  **٥/٣٠** (عشوائي = ٣/٣٠) — البكسل الخام مش بيمشي بين الخطوط. بعد التطبيع اللي أي
  مصنّف حقيقي بيعمله (قصّ حدود الشكل + ٢٤×٢٤ + ٧ تحويرات إزاحة/دوران) والتدريب على
  **خط واحد** (Cairo) والاختبار على التلاتة التانية: **٢٨/٣٠ (٩٣٪)** — Tajawal ١٠/١٠ ·
  Plex ٩/١٠ · Noto ٩/١٠.
- **اللي الرقم ده مايقولوش:** ده تصنيف **شكل واحد معزول** على صور مولّدة نضيفة —
  مفيش فصل أرقام ملزوقة، مفيش سكانر، مفيش ميل أو ظل، مفيش ورق حقيقي. الرقم ٩٣٪
  بيقول إن العشرة أشكال **قابلة للفصل** بين خطوط مختلفة، مش إن OCR أرقام شغّال.
  الحجم: ٧٠ متجه ٥٧٦ بُعد = مئات الكيلوبايتات لو اتخزن uint8 — مش مئات الميجا.
  والخطوط اللي اتدرّب عليها (Cairo · Tajawal · Plex · Noto) كلها OFL ومشحونة معانا أصلًا.
- **PaddleOCR ماتقاسش هنا:** مش مثبّت، وتنزيله (paddlepaddle + الموديلات) مش من
  سكربت قياس سريع. الرقم الوحيد اللي عندنا منه 3/12 من قياس ١١ ديسمبر على PDF حقيقي.

**قياس الفصل والتعرّف منفصلين (٢٥ ديسمبر ٢٠٢٦، `exp3.py` و`exp4.py`):** ١٢ سطر أرقام
مولّد بأربع خطوط، أرقام متباعدة، تشويش ١٤ وblur ٠.٧، والفصل بقطعية عمودية على السطر:
| | الفصل | التعرّف |
| --- | --- | --- |
| تدريب نضيف | **١٢/١٢ سطر** (٥ شرائح من ٥ في كل سطر) | **٨/٦٠ رقم** (٠/١٢ سطر كامل) |
| تدريب بتشويش وblur | **١٢/١٢ سطر** | **٣/٦٠ رقم** |
**اللي بيقوله ده:** الفصل (تقطيع الأرقام عن بعضها) **مش** هو المشكلة في الحالة السهلة
دي — نجح ١٢/١٢. اللي وقع هو **التعرّف**: أقرب-جار على بكسل ٢٤×٢٤ مابيصمدش للتشويش،
وزيادة التشويش في التدريب ماصلّحتهوش (٣/٦٠). يعني **الأداة نفسها (kNN على بكسل) مش
كافية**، مش إن الفكرة فاشلة — الرقم ٢٨/٣٠ على الأشكال النضيفة بيقول إن الأشكال
بتتفصل، والرقم ٣/٦٠ على سطر مشوّش بيقول إن اللي بيقرا لازم يكون موديل حقيقي
(شبكة صغيرة بتدريب على تشويش حقيقي)، مش أقرب جار.
**قايمة الموقوف على مدخل من المستخدم (٢٥ ديسمبر ٢٠٢٦):** مصدرها قايمة «Waiting on him»
في `/memory/workstreams/active/omni-analyzer.md` (حالة ١٧ ديسمبر) بعد مراجعة، ومصحّحة بما
اتغيّر النهارده:
| البند | المستني منه إيه |
| --- | --- |
| **DF-08 / P5-06** | **صورة فاتورة مطبوعة من مكتبه** — كل أرقام OCR فوق على ورق مولّد |
| **P1-37** | **٩ نسب خصم وإضافة** لسه `provisional` ومصدرها سكان مش نص رسمي؛ السؤال اتبعت ١٣ ديسمبر ومفيش رد |
| **P1-06** | قرار: TDMS رغم ترخيص LGPL-3.0 |
| **P1-19 · P4-01** | قرار: مسارات Rust السريعة (مؤجّل هندسي، مش مدخل بيانات) |
| **P21-31** | دقة القراءة على ملفات حقيقية — محتاج ملفاته |
| **P21-46** | مفتاح الترخيص العلني، والخاص يفضل معاه |
| **`laptop-windows-runner`** | تشغيل مكنته: تثبيت نظيف Win10/11 · ٢٤ ساعة soak · لقطات · مثبّت AR/EN · بنشمارك على جهازه (٨–٩ بنود ويندوز) |
| **حزمة درايف** | قرار: يمسح ٣ عناصر درايف قديمة ولا لأ |
| **`omni-win-build`** | قرار: يقفل المستودع العلني (السورس كامل) ولا لأ |
- **اتقفل من القايمة دي النهارده:** `P3-07` (تشفير على القرص) — DF-07 اتقفل بقياس، وDF-277 اتنفّذ.
- **اللي مش في القايمة:** البنود اللي محتاجة شغل كود أو مواد عندنا في `docs/sources/` مش
  موقوفة على حد، وهي اللي المفروض نشتغل عليها.

**اللي لسه مش مقيس:** فصل أرقام **ملزوقة** (بدون مسافات) · ميل الورق · سكانر حقيقي ·
ورق مطبوع. وكل دول بيتحلوا بصورة فاتورة من مكتب محمد.

**تلات عائلات موديلات على نفس الاختبار (٢٥ ديسمبر ٢٠٢٦، `exp3`–`exp6`):** نفس الـ١٢ سطر،
نفس الفصل، والفرق في اللي بيقرا:

| الموديل (تدريب على خط واحد + تشويش) | أشكال نضيفة (٣٠) | سطور مشوّشة (٦٠ رقم) |
| --- | --- | --- |
| أقرب جار على بكسل ٢٤×٢٤ | ٢٨/٣٠ | ٨/٦٠ |
| انحدار لوجستي على شبكة ١٦×١٦ | — | ١٢/٦٠ |
| شبكة صغيرة ٢٥٦-٦٤-١٠ (numpy) | ٢٥/٣٠ | ٦/٦٠ |

**اللي بيقوله ده:** الأشكال بتتفصل على ورق نضيف (٢٥–٢٨ من ٣٠)، وكل التلاتة بتنهار على
سطر فيه تشويش (٦–١٢ من ٦٠). الفصل سليم في التلاتة (١٢/١٢)، والفشل في التعرّف.
**الاستنتاج الأمين:** الهارنس اللي عندي (صور مولّدة + موديلات صغيرة + تشويش صناعي)
مش بيدي رقم يتبني عليه قرار شحنة — بيقول بس إن أي خط بيبدأ من بكسل خام مش قريب من
المطلوب. الرقم اللي يعدّي بوابة ٨٥٪ على سطر كامل محتاج شبكة التفافية بتدريب على
**سكانر حقيقي**، وده محتاج صور فواتير مطبوعة مش عندنا.

**الخيارات وتكلفة كل واحد (٢٥ ديسمبر ٢٠٢٦ — المقيس مقيس، والمقدَّر مكتوب إنه مقدَّر):**
| الخيار | مقيس | مش مقيس |
| --- | --- | --- |
| موديل tesseract تاني (`tessdata_best`) | **٨٥ حرف، `٠` `١` بس** — اتقاس واتقفل | — |
| محرك تاني (PaddleOCR) | 3/12 رقم على نفس الصفحة (قياس ١١ ديسمبر) | **مقدَّر مش مقيس:** حجم `paddlepaddle` + الموديلات على ويندوز، وتغليفه بـPyInstaller جوه مثبت ٢٠٥ ميجا. لازم يتقاس قبل أي قرار. الترخيص Apache-2.0 (يسمح بالشحن) |
| موديل مدرَّب علينا | — | تكلفة التدريب والوقت، ومن فينا هيعمله |
| مفيش حل: إدخال الأرقام يدوي + تحويل الصورة قبل القراءة | — | ده اللي يفضل لو التلاتة اللي فوق سقطوا على قيد من القيود |

**وموديلات tesseract الرسمية كلها كده (٢٥ ديسمبر ٢٠٢٦):** نزّلت
`tessdata_best/ara.traineddata` (١٢,٦٠٣,٧٢٤ بايت) واستخرجت الـunicharset بتاعه:
**٨٥ حرفًا برضه، و`٠` و`١` بس** من الأرقام الهندية. يعني `tessdata_fast` (اللي
بيتشحن) و`tessdata_best` الاتنين مالهمش `٢٣٤٥٦٧٨٩` — فتبديل إصدار الموديل مش
حل، والحل إما محرك تاني (PaddleOCR كان 3/12) أو موديل مدرَّب علينا.

**Diagnosed 2026-12-11 — the engine has no digits to read.** The tesseract model's
`unicharset` carries 85 characters, and of the Eastern-Arabic digits it holds only `٠` and `١`;
`٢٣٤٥٦٧٨٩` are not in the model at all, so no dpi, page-segmentation mode or `ara_best` variant can
return them. This is a property of the shipped model, not of our call into it.

**The earlier measurement was wrong as well:** its ground truth came from `get_text()`, whose lines
are in reversed display order for this page, so some of the "2 of 12" were matching the wrong run.
The recall figures below are the ones to quote; the engine gap above is the fact to record.

**اللي أي حل لازم يحققه (قرار ٢٥ ديسمبر ٢٠٢٦):** (١) مجاني بالكامل — مفيش API
بمفتاح ولا اشتراك؛ (٢) شغّال أوفلاين جوه البرنامج — الجهاز جهاز محمد وفيه بيانات
عملاء، ومفيش نت مضمون؛ (٣) الحجم يتحمّل — المثبت ٢٠٥ ميجا، فأي موديل زيادة
لازم حجمه يتقال قبل القرار؛ (٤) الترخيص يسمح بالشحن التجاري، وإلا مرفوض من أصله.

**وفرق لازم يتقال:** القياس اللي تحت على **الموديل**، مش على ورق حقيقي. القياس
على فاتورة مطبوعة من مكتب محمد لسه معلّق على صورة فاتورة منه — والرقم على ورق
مطبوع (سكانر، ميل، درجة وضوح) ممكن يختلف عن رقم على PDF مولّد.

**What it does:** on page 4 of `docs/sources/eg-income-tax-law-151-2026-ar.pdf`
the words come back mostly intact and the numbers do not.

| engine | dpi | words read | numbers read |
| --- | --- | --- | --- |
| tesseract `ara+eng` | 300 | 133 / 168 (0.792) | 2 / 12 (0.167) |
| tesseract `ara_best` | 300 | same | 2 / 12 (0.167) |
| PaddleOCR | 150 | — | 3 / 12 (0.25) |
| PaddleOCR | 200 | — | 2 / 12 (0.167) |
| PaddleOCR | 300 | killed, out of memory on a 2 GB box | — |

**v0.1.6 recheck:** same public PDF, page 4, same 12 distinct numeric runs
from the PDF text layer. Recall measures exact matches after digit folding,
not whether OCR attempted to read a number.

| variant | dpi | number recall |
| --- | --- | --- |
| Tesseract `ara+eng`, default preprocessing | 300 | 1 / 12 (0.083) |
| Tesseract `ara` only, default preprocessing | 300 | 1 / 12 (0.083) |
| Either language, plus number-box retry, `psm 7` or `8` and Eastern-Arabic digit whitelist | 300 | 1 / 12 (0.083) in each trial |
| Either language, only deskew disabled (default applied 0°) | 300 | 1 / 12 (0.083) |
| Either language, only denoise disabled, or both disabled | 300 | 2 / 12 (0.167) |
| PaddleOCR | 300 | No result; process killed (exit 137) on a ~2 GiB Linux host |
| PaddleOCR | 200 | 2 / 12 (0.167); mean recognition confidence 0.9266; inference 12.94 s |
| PaddleOCR | 150 | 3 / 12 (0.250); mean recognition confidence 0.9286; inference 10.56 s |

Tesseract first pass: `psm 6`, `tessdata_fast` Arabic, OpenCV headless 5.1.0;
Tesseract retry: 2× crops with white margin, keeping the original when a crop
returned no digits. Turning off denoise also increased spurious distinct
numbers (7 to 9 with `ara+eng`), so defaults were not changed. Three engines and three resolutions land on the same wall, so this is not a
model setting that is one flag away.

The cause of the
difference from the earlier baseline was not verified.

PaddleOCR 3.8.0, PaddlePaddle 3.3.1, PaddleX 3.8.0: CPU, `PP-OCRv5_mobile_det`
and `arabic_PP-OCRv5_mobile_rec`, orientation/unwarping/MKLDNN disabled. This is
a local benchmark, not a packaging change. The packaged 2.x extra and Windows
were not tested in this recheck.

**v0.1.6 safeguard:** the extraction report warns on every OCR page that
numbers may be wrong or missing, even if confidence is high. Numeric fields
from OCR go to review; expected but missing fields stay missing, with no
replacement guessed. The image import screen warns even when no lines are
recognized. This protects the reader; it does not improve OCR accuracy.

**The test:** `tests/test_extract_pipeline.py::test_arabic_page_numbers_read_back`
carries `xfail(strict=True)` with these numbers in its reason and names this
entry. The measurement stays visible and a regression still turns the run red.

**What "fixed" means:** the numbers on that page read back at a rate a person
would accept, the `xfail` marker is removed, and this entry goes with it.

**Recorded:** 2026-12-10.

**2026-12-11 — where the failure actually is.** Measured on
`docs/sources/eg-income-tax-law-151-2026-ar.pdf`, pages 4-7, with the numeric runs
taken from each page's own text layer (distinct runs, folded to ASCII, exact match
after folding). Reproduce with
`python scripts/measure_arabic_numerals.py docs/sources/eg-income-tax-law-151-2026-ar.pdf 4 7`.

| page | runs | tesseract 300 dpi | PaddleOCR 200 dpi | line crops 400 dpi | line crops + reversal | order decided / invariant / undetermined |
| --- | --- | --- | --- | --- | --- | --- |
| 4 | 11 | 1 | 2 | 2 | 7 | 1 / 2 / 8 |
| 5 | 7 | 1 | 0 | 1 | 3 | 1 / 1 / 5 |
| 6 | 14 | 4 | 6 | 4 | 8 | 1 / 4 / 9 |
| 7 | 15 | 3 | 4 | 3 | 6 | 1 / 3 / 11 |
| **total** | **47** | **9** | **12** | **10** | **24** | **4 / 10 / 33** |

The last column is an **upper bound, not a result**: it counts a run as read when
either order matches. Of the 47 runs, the page decides the order for 4 (a year
whose mirror is the only plausible year, or a mark placement only one order can
parse), 10 are single characters where the order cannot matter, and **33 are
undetermined** — a bare one- or two-digit run whose mirror is an equally
plausible number. Reversing those is a guess wearing a measurement, so this
repository does not reverse them: they stay exactly as written and are flagged
for review, and their recall stays where it is.

**What the engine can do is not the problem.** On a clean synthetic render
(Noto Naskh, 90 px) `arabic_PP-OCRv5_mobile_rec` reads `١٢٣٤٥٦` exactly at
confidence 0.985; tesseract's Arabic model returns `١١1١01`, `١01` or `Yk TV`
depending on the image, with and without a digit whitelist, at psm 6, 7, 8 and
13, at 2x and 3x scale, and through the English model. On the real page the
digits are lost in detection rather than recognition, and what does come back is
mostly the run reversed (`82` -> `28`, `6202` -> `2026`).

**The order also reached the dates.** The same visual order made `١٣/١٠/٦٢٠٢`
read as the year 6202 and handed over as a date at confidence 0.05. A year
outside 1900-2100 is now evidence about the order rather than a year: only the
four digits of the year are mirrored, the value is kept at confidence 0 with a
note naming both readings, and a year impossible both ways returns no date at
all (`tests/test_extract_visual_dates.py`).

**2026-12-11 — the number pass was tried, and it does not help.** One bounded
attempt, same script and same four pages: take the words the full-page pass
produced, widen every word that carries a digit to its line, re-read that window
alone at 3x, and decide each number's order from the number itself (single
character: order cannot matter; a mark placement only one order can parse; a year
whose mirror is the only plausible year; everything else left as read and
flagged).

| page | runs | PaddleOCR full page | number pass |
| --- | --- | --- | --- |
| 4 | 11 | 2 | 2 |
| 5 | 7 | 0 | 0 |
| 6 | 14 | 6 | 4 |
| 7 | 15 | 4 | 4 |
| **total** | **47** | **12** | **10** |

It is not worse because of the reading — it is worse because it starts from the
same detection. A number the page pass never detected has no window to re-read,
and re-reading some windows loses numbers the full page had read. **Detection is
the bottleneck, not recognition**, so any fix has to come from a detector that
finds numeric regions on its own; that is a different piece of work and it is not
done. The code was not kept: a pass that measures below the path it would replace
has no business in the tree.

**Status: still open.** A dedicated number pass (detect the numeric regions, read
each one alone, decide the order from the page's own evidence, flag the rest) is
the shape of the fix; it is not implemented.

**2026-12-11 — the cause, found in the model's own character set.** The failure
is not resolution, preprocessing or detection first: the Arabic model cannot
write most of these digits at all. `combine_tessdata -u ara.traineddata` on the
`tessdata_fast`, `tessdata_best` and standard files gives an LSTM unicharset of
**85 entries, of which the Arabic-Indic digits are exactly two: ٠ and ١**.
U+0662-U+0669 are absent, so ٢ ٣ ٤ ٥ ٦ ٧ ٨ ٩ have no output to give and come
back as the nearest Arabic letter — ٢٨ as `756`, ٢٠٢٦ as `١٠١٦`, ٣٠ as `٠`.
Measured on the same page: a clean synthetic strip of `٠١٢٣٤٥٦٧٨٩` rendered in
four Arabic fonts at 28 and 40 px reads as `١1غ`, `اء`, `ماسعم9`, `اييكحل`. No
dpi, psm, whitelist or preprocessing reaches a character the model does not own.
`script/Arabic.traineddata` does carry all ten (307 entries) but reads them badly
in context (٣٠→٠١, ٢٠٢٦→٢٠٢٠, ١٣→٣), so it is not a drop-in answer either.

**2026-12-11 — the measurement itself was wrong, and it came first.** The runs in
every table above were taken with `page.get_text()`, which returns the digits in
**visual order**: ٢٠٢٦ arrives as `6202` and ٣٠ as `03`. A numeral run prints
left to right even inside Arabic text, so the reading order is the x order of the
run's characters. That is why 33 of 47 runs were called "order undetermined":
the question was an artefact of reading the text layer instead of the page.
Corrected truth for page 4: 30, 28, 2026, 13, 50, 10, 7, 25, 52, 1, 47 (11 runs).
Reproduce with `python scripts/measure_numeric_reader.py
docs/sources/eg-income-tax-law-151-2026-ar.pdf 4 7`, which takes truth from the
character boxes sorted by x and reports every path against it.

**2026-12-11 — the shape of the fix is built, and it is not done.**
`src/omni/extract/numerals.py` reads the glyphs themselves: connected components,
a digit model trained on real Arabic fonts (`scripts/train_numeric_reader.py`
writes `src/omni/extract/digit-model.json`), each digit kept with its own box,
the run read in x order, and a per-digit probability that makes the whole number
**unsure** rather than confident when any digit is weak. Measured leave one
document out over the four Arabic documents in `docs/sources`:

**This table is historical, and the section below is the reference.** Its rows ask
two different questions with two different denominators: `runs read X/47` counts
printed runs (recall), while `readings that land on a real number X/Y` counts the
readings the reader emitted at that bar (precision), so Y is not 47.

| measure | value |
| --- | --- |
| digit accuracy, held-out document (593 real glyphs) | 0.897 |
| precision when the model is sure (74% of glyphs) | 0.980 |
| runs read, page 4-7 of law 151/2026, model that never saw that document | 28 / 47 (0.596) |
| runs read, page 4-7 of law 151/2026, shipped model | 31 / 47 (0.660) |
| runs read, pages 2-3 of VAT law 149/2026, shipped model | 14 / 19 (0.737) |
| readings that land on a real number, pages 4-7 of law 151/2026 | 61 / 84 (0.73) |
| the same, with the digit bar at 0.80 | 56 / 69 (0.81) |
| the same, with the digit bar at 0.90 | 37 / 38 (0.97) |
| current path, same pages, as read | 14 / 66 (0.212) |
| current path, same pages, reversal allowed | 15 / 66 (0.227) |

The shipped model is trained on glyphs from all four documents, so the 0.660 row
is what it does on pages it has seen the glyphs of; the 0.596 row is the same
reader with a model that never saw that document, and it is the number to trust
about a new page. A quarter of what the reader reports is not on a number at
all, which is one more reason it is not wired in: a tool that prints figures
cannot afford invented ones. The bar a glyph must clear to count as a digit is
`read_numbers(..., minimum=)`: at the permissive 0.60 the reader read 31 of 47
runs and invented 27% of what it reported, at 0.80 it read 24 and invented 19%,
at 0.90 it read 8 and invented 3%. **Those three numbers are superseded**: the
entry below re-measures the same pages after calibration and three segmentation
fixes, and the bar on its own is no longer the decision — the two tiers are.
**A wiring decision needs the 0.90 end**, because
a missing figure is completed by the accountant and an invented one goes into the
ledger unseen. Either way the reader is roughly 3x the path it would replace,
and it is **not** at the rate a person would accept: 60-66% of runs is short of
the 0.90 this defect needs, and one digit in ten is still read wrong. When the
model is sure of every digit in a run (74% of glyphs) it is right 98% of the
time, so the confidence is usable even while the recall is not. It is in the tree as a module with its own
tests, and it is **not wired into the OCR path** — a reader that measures below
the bar does not get to change what the product does. Two of its tests carry
`xfail(strict=True)` with these numbers.

**Status: still open.** Until a real page reads at a rate a
person would accept, this entry stays, and the recall it records is 12 of 47 runs
for the current PaddleOCR path on these four pages.
**2026-12-11 — calibrated, re-segmented, and split into two tiers (v5).** Three
changes, each measured on pages 4-7 of the tax law with the same truth:

1. **The model was under-confident, not over-confident.** Temperature scaling
   (`scripts/calibrate_numeric_reader.py`) divides the logits by 0.7, a value
   fitted on real glyphs and checked leave one document out (0.7, 0.7, 0.6, 0.7
   across the four documents). Calibration error fell from 0.027 to 0.009 on law
   151/2026 and 0.027 to 0.008 on the VAT law; glyphs kept at a 0.90 bar rose
   from 87% to 95% at 99.5% precision. A confident bar was throwing away glyphs
   the reader had read right.
2. **Glued digits are cut at the narrowest waist** (distance transform), not at
   an empty column. Two digits that share ink have no empty column between them,
   which is why they came out as one wide glyph and were reported as a digit that
   is not on the page.
3. **A zero is a dot, and the page is full of dots.** The reader was reporting a
   confident zero for every diacritic, hamza and letter dot on the page - 247 of
   them on one page. A printed zero is taller than it is wide, so a zero now has
   to be at least 1.15 times as tall as it is wide and at least 8 px tall. Run
   gaps are measured against the taller of two neighbours, so `٢٠٢٦` stops
   splitting into `٢` and `٢٦`.

The result is two tiers, and only one of them is handed over as read:

| tier | bar | numbers read exactly | readings | readings on no printed number |
| --- | --- | --- | --- | --- |
| `read` | every digit >= 0.95 | **20 / 47 (0.426)** | 41 | **0 (0.0%)** |
| `candidate` | every digit >= 0.60 | 22 / 47 (0.468) | 32 | 7 (21.9%) |
| both tiers | >= 0.60 | 38 / 47 (0.809) | 73 | 7 (9.6%) |

**The `read` tier is the one that reaches the user**, and it invented no number
at all on these pages: 41 readings, every one of them on a number the page really
printed. A number below the 0.60 bar is not reported at all - a third tier of
near-misses would be a guess wearing a label. Every candidate carries the box it
came from, because a candidate without a place on the page is not a candidate, it
is a guess; `tests/test_extract_numerals.py` fails if any reading in the `read`
tier sits on no printed number, and tolerates a wrong candidate whose place is
right. Recall across both tiers is 0.809 against the 0.90 this defect needs, and
the candidate tier is wrong about one reading in five, which is why it is a
candidate.


**2026-12-11 — the segmentation is done, and the blocker is one letter.** Each
printed number on pages 4-7 was followed from the text layer to the reader's own
glyphs, so the four outcomes are counted apart instead of folded into one recall
figure. Reproduce with `python scripts/measure_tiers.py
docs/sources/eg-income-tax-law-151-2026-ar.pdf 4 7`.

| outcome | numbers | share |
| --- | --- | --- |
| every digit cleared 0.95, all digits right (`read`) | 33 / 58 | 0.569 |
| digits right, one digit below 0.95 (`candidate`) | 25 / 58 | 0.431 |
| digits missing from the page (segmentation lost them) | **0** | 0.000 |
| digits all found, at least one wrong (classification) | **0** | 0.000 |

Every number these pages printed was read correctly; nothing was lost and
nothing was misread. The only thing separating a `read` from a `candidate` is
the confidence of a single digit inside an otherwise correct number.

**The confidence problem is one letter, and it is not a five.** Fifty-five glyphs
on these pages came back as ٥ at exactly 0.55 - more than any digit actually
printed (٢ appears 24 times, ١ 22 times). The page's own text layer says what
they are: **38 are ﺓ/ة**, 15 are real ٥, 2 are a space, 4 are ة. A taa marbuta
and a five are both circles at this size, and the model had one shared
"not a digit" class to put the letter in, which it lost.

**The experiment that followed, and why its model was not kept.** Each circle
letter (ة, ﺓ, ه, ﻩ, م, o) was given its own class so the model had to learn the
shape difference, and the model was retrained and recalibrated. It did what it
was meant to do - the fake fives fell from 55 to 8 and the taa marbuta was
classified as itself - **but the two numbers that matter did not improve**: the
read tier stayed at 33 of 58, and readings on no printed number rose from 7 of
32 candidates (21.9%) to 10 of 37 (27.0%). A model that measures below the one
it would replace does not ship, so the retrained model was dropped and the
shipped one kept.

**What is actually blocking the 0.95 bar**, measured per digit on these pages:
every real **٥ inside a number is below 0.95** (15 of 15, mostly 0.55-0.62), and
8 of 13 **٣** sit between 0.80 and 0.86. Those are real glyphs the model is not
sure of, not letters. Fixing them needs more real examples of those two shapes
than four law PDFs carry - the same wall as the missing invoice images - so the
plan is more real pages first, then retrain, then re-measure with this table.

**Status: still open.** The reader is not wired into the OCR path.

**2026-12-11 — the two digit scripts are measured apart, and the user's order is
Western digits first.** The user said it plainly: the digits he uses in his own
work are the Western ones (0-9), and the Eastern Arabic-Indic forms (٠-٩) are
extra support, never at their cost. Everything below is therefore reported per
script and never as one number.

**Western digits (0-9) on the pages that really carry them**, tesseract at
300 dpi, exact token match, recall and the share of reported numeric tokens that
sit on a real number:

| document | pages | recall | reported | on a real number |
| --- | --- | --- | --- | --- |
| `eg-income-tax-law-91-2005-en.pdf` | 5 | 53 / 57 (0.930) | 56 | 0.946 |
| `eg-vat-exec-regs-en.pdf` | 3 | 97 / 112 (0.866) | 112 | 0.866 |
| `spc-cran-sixsigma-shewhart-constants.pdf` | 1 | 248 / 249 (0.996) | 248 | 1.000 |
| `spc-mit-2-810-control-chart-constants.pdf` | 2 | 116 / 201 (0.577) | 159 | 0.730 |
| `nist-sp811-2008.pdf` | 2 | 51 / 52 (0.981) | 55 | 0.927 |

**A number taken from a broken text layer is not a number.** An earlier pass of
this measurement reported 0.10 recall for Western digits on
`eg-income-tax-law-96-2015-ar.pdf` and the figure was thrown away: that file's
text layer is not Arabic, it decodes to `<=+-u WM fD fDv <= v lU >=Y oe bF`,
so the "numbers" it offered (`U0`, `5OFO`, `5LOI`) are extraction debris, not
printed digits. Measuring against debris is how a wrong number gets built on.
Any truth used by this entry has to come from a page whose text layer reads as
text.

**The dense numeric tables are a layout defect, not a letter defect.** The
0.577 row above reports 159 numeric tokens of which 43 are on no number: that is
column alignment and cell splitting in a two-column constants table. It is
recorded here for its numbers and left to its own entry; it is not part of
P5-06 and nothing in the numeral reader changes it.

**A generated corpus, because the repository has no invoice.** The real Arabic
PDFs here carry Eastern digits only and one of them has an unusable text layer,
so the case that matters - an Arabic page with Western digits - could not be
measured at all. `scripts/make_test_documents.py` writes it: pymupdf, IBM Plex
Sans Arabic, 300 dpi, then noise (sigma 7), a light blur and a small rotation,
with the right value of every field known by construction in `truth.json`. Nine
documents, six in Western digits and three in Eastern, **generated and labelled
as generated** - they are an additional set, never the authority.

| corpus, 300 dpi, tesseract `ara+eng` | fields read | reported tokens on a real value |
| --- | --- | --- |
| Western digits, 6 documents, 42 fields | **40 / 42 (0.95)** | 40 / 42 (0.95) |
| Eastern digits, 3 documents, 21 fields | 0 / 21 (0.00) | 9 tokens, 1 real (0.11) |
| Eastern digits, same documents, this reader | 4 / 21 (0.19) | - |

**Western digits on an Arabic page are not a model problem**: 0.95 of the fields
come back with 0.95 of the reported numbers on a real value. **Eastern digits
are**, and the reader's own 0.19 on the same documents says the second thing
worth knowing: a reader trained on clean printed pages breaks on a scan. The
law PDFs are clean; a scanned invoice is not, so 0.426 on those pages is not the
number a user with a scanner would see.

**Status: still open.** P5-06 splits in two: the Western-digit half measures
0.95 on a generated corpus and needs verification on one real invoice, and the
Eastern-digit half needs training data from scans rather than clean pages.


---
## DF-08a — Desktop PDF import preview reads only the PDF text layer
- الحالة: اتصلح — ٣٠ ديسمبر ٢٠٢٦. **مقاس على ويندوز:** رن `diagnose-windows` `52776558163` على `windows-2022`، من شجرة `1a89382` (الميرور كان على نفس الشجرة)، الملف كله **`9 passed, 5 skipped in 3.04s`** — **٠ فشل**. الأربعة اللي كانوا بيفشلوا: `test_the_declared_limits_are_the_ones_the_platform_enforces` و`test_a_result_says_which_limits_were_in_force` **بقوا بيعدّوا على ويندوز** (بقوا بيسألوا «المجموعة المفعّلة = مجموعة المنصة دي» بدل ما يثبّتوا مجموعة POSIX)، و`test_a_plugin_cannot_write_a_file_past_the_ceiling` و`test_a_process_the_plugin_starts_cannot_see_the_hosts_token` بقوا **skipped بسبب مكتوب**: «needs a POSIX mechanism; Windows has no measured equivalent (DF-42)».
- **الحفرة الحقيقية اللي كانت مستخبية:** على ويندوز `enforced()` كان بيرجّع `address-space` و`child-processes`، و`not_enforced()` كان بيرجّع حاجات تانية خالص (شبكة/قراءة/كتابة/وقت/أجهزة) — يعني `cpu-time` و`file-size` و`open-files` **كانوا بيختفوا من الاتنين**، والتقرير مكانش بيقول إنهم مش مفعّلين. اتصلحت في `64c0c42`: `ALL_LIMITS` + `unavailable_limits()`، و`report()` بقى فيه `not_enforced_limits`. الضابط السالب: شيل `cpu-time` من `POSIX_LIMITS` → `test_a_limit_the_platform_cannot_enforce_is_named_not_dropped` سقط بـ`AssertionError`؛ رجّعته → `14 passed`.
- **اللي لسه مش مغطّى على ويندوز:** `child-processes` مفيش تست بيقيسه هناك (اللي بيقيسه `test_a_timed_out_plugin_takes_its_grandchildren_with_it` وهو POSIX-only)، و`file-size`/`open-files`/`cpu-time` المنصة نفسها مش بتفرضهم. `address-space` مغطّى: `test_a_plugin_cannot_allocate_past_the_memory_ceiling` **PASSED** على ويندوز.

**Where:** `src/omni/imports/service.py`, `_pdf_rows` and `_preview_pdf`.

**What it does:** PDF import preview reads existing text; it does not invoke
the isolated scanned-PDF OCR extraction path. The preview now calls out each
shown page with insufficient text and warns that numbers may be missing. It
still does not read the text in page images. Loading PDFs through the same
reader also does not add OCR results.

**What "fixed" means:** a separately approved desktop OCR flow for scanned
PDF pages, with clear review warnings and measured resource limits. Do not
assume an empty preview means there are no numbers on the page.

---
## DF-09 — The dashboard axis and the exported report axis disagree
- **إعادة قياس على 0.1.53 (٢٩ ديسمبر ٢٠٢٦): اتصلح.** عشرين تركيبة (٤ سلاسل × ٥ أنواع رسم) على مسار التقرير الحقيقي بـ`ChartStyle()` (اللي بيحطّ `MaxNLocator(nbins=4)`): الورق والشاشة طلعوا **نفس العلامات في العشرين**، صفر فرق. ٣٠٠ → `[0,100,200,300]` · ٨٨٥ → `[0,200,…,1000]` · ١٢٣٤ → `[0,250,…,1250]` · ٩٧ → `[0,20,…,100]` — يعني الجدول اللي فوق (٠/٨٠/١٦٠/٢٤٠/٣٢٠) مابقاش بيحصل.
- التست: `tests/test_df09_shared_axis.py` — التستات القديمة كانت بترسم **بلا ستايل**، فالمسار اللي بيشتغل في التقرير فعلًا (وفيه `MaxNLocator`) ما كانش متغطي. ضفت `test_the_paper_keeps_the_shared_axis_under_a_paper_style` (٢٠ حالة). الضابط السالب: شيل `value_axis.set_ticks(ticks)` → **٣٩ من ٤٧ سقطوا**؛ رجّعته → ٤٧/٤٧ عدّوا.
- الحالة: اتصلح — ٢٩ ديسمبر ٢٠٢٦ (0.1.53)

**Where:** `src/omni/ui/shell/dashboard.py` draws the bars in the app;
`src/omni/viz/render.py:1192` draws them for the exported report through
`MaxNLocator(nbins=4)`.

**What it does:** the same series is labelled differently in the app and on the
page the user hands to a client. Measured 2026-12-10:

| tallest value | app axis | report axis |
| --- | --- | --- |
| 300 | 0 / 100 / 200 / 300 | 0 / 80 / 160 / 240 / 320 |
| 885 | 0 / 200 / … / 1000 | 0 / 250 / 500 / 750 / 1000 |
| 1234 | 0 / 250 / … / 1250 | 0 / 400 / 800 / 1200 / 1600 (30% empty above the bar) |
| 97 | 0 / 20 / … / 100 | 0 / 25 / 50 / 75 / 100 |

**What "fixed" means:** both surfaces take their ticks from
`src/omni/viz/axis.py`, and a test compares the two surfaces on the same series.
The shared ladder is already in place; the report side still calls matplotlib's
own locator.

**Recorded:** 2026-12-10. Target: v0.1.6.

---
## DF-10 — PDF export has no coverage on Windows, because the runner has no LibreOffice
- الحالة: مفتوح — كان الإدخال ده بلا سطر حالة، فالسطر اتضاف (12 ديسمبر 2026)

**Where:** `.github/workflows/windows.yml` no longer installs LibreOffice (commit
`737307e` removed the step), and `omni.reporting.pdf` converts the Word file — من الهيستوري القديم قبل إعادة تكوين الريبو ١١ ديسمبر — مش قابل للتحقق من الشجرة الحالية
through `soffice`.

**What it does:** on the Windows runner `soffice` is absent, so every test that
prints a real PDF skips: `test_rp09_the_pdf_leaves_nothing_but_the_pdf`,
`test_rp31_the_footer_reads_page_n_of_m_in_arabic_order`,
`test_rp39_the_specimen_builds_with_the_accounting_reports_and_edge_charts` and
`test_rp49_the_index_lands_on_the_page_the_heading_starts_on`. Measured
2026-12-10 in run `48581024989`: before `rp39` and `rp49` carried the guard they (مصدره اتلاشى في إعادة تكوين الريبو ١١ ديسمبر)
failed with `omni.reporting.model.ReportError: soffice is not installed; PDF
export has no converter`; after the guard they skip, and the run reports 59
skipped instead of 53.

**What "fixed" means:** the runner installs LibreOffice (or a converter is
bundled with the build), the four `skipif` markers come off, and the PDF path is
measured on the platform the product ships on. Until then a green Windows run
says nothing about PDF output.

**Recorded:** 2026-12-10. Target: v0.1.6.

---
## DF-13 — A comparison that fails shows an empty table, and an empty table reads as «no differences»
- الحالة: اتصلح — ٣٠ ديسمبر ٢٠٢٦. سطر الحالة كان غلط (اتضاف آليًا في ١٢ ديسمبر)، والكود والشاشة والتستات موجودين كلهم.
- **المقاس على 0.1.53:** `compare()` بيمسك الاستثناء ويسجّله في اللوج ويحتفظ بيه (`last_error()`) ويكتب على الشاشة «المقارنة ما اشتغلتش: <السبب>» (`shell.cross_source.failed` في `ar.json:529` و`en.json:529`) ويمسح الجدول — يعني الجدول الفاضي مابقاش يتقري «مفيش فروق». و`pick_source()` بيرفض الاسم اللي مش في القايمة بصوت مسموع (`refused`) ويفضّي الاختيار. `pytest tests/test_ui_cross_source_screen.py` → **٣٣ passed**، منهم `test_a_failed_comparison_is_not_a_silent_empty_table` (بيتأكد إن `last_error()` من نوع `RuntimeError`) و`test_a_source_name_the_list_does_not_hold_is_refused_out_loud`.

**Where:** `src/omni/ui/shell/cross_source_screen.py`, `compare()`.

**What it does:** `compare()` caught every exception from `compare_sources`,
wrote the message into the summary label, cleared the table and returned `None`.
The exception never reached the log, so a reader of the screen saw a table with
no rows — which is exactly what a comparison with no differences looks like. In
a tool that prints figures, that is a false result, not a display glitch.

Measured 2026-12-10: `tests/test_ui_cross_source_screen.py::test_the_table_shows_the_states_and_the_difference`
failed on Windows (run `48574553700`) with `assert 'فيه فرق' in []` and nothing (مصدره اتلاشى في إعادة تكوين الريبو ١١ ديسمبر)
in the log named the cause. The same test passed alone on Linux on both trees.

Three more paths reach the same empty screen silently: `_ensure_connection`
leaves the connection unset when the window has no grid model; the source combos
are not editable, so setting a name that is not in the list leaves the pick
empty; and the test asserted on the rows rather than on the comparison.

**What "fixed" means:** a failed comparison says «المقارنة ما اشتغلتش» with the reason,
keeps the exception (`last_error()`) and logs it; the test asserts
`comparison() is not None` and that no error was kept, so the next failure names
its cause; a combo asked for a name it does not hold refuses instead of going
empty — `pick_source()` empties the pick, clears the table, says the name is not
in the list and raises `refused`, so the shell shows a notice too.

**Recorded:** 2026-12-10. Target: v0.1.6.

---
## DF-14 — A table of millions of rows was drawn point by point, with nothing on the picture
- الحالة: اتصلح — ٣٠ ديسمبر ٢٠٢٦. **مقاس على مليون صف:** `render()` على سكاتر ١٬٠٠٠٬٠٠٠ صف رجّع **١٩٬٢٠٠ علامة** (اختزال ١٦٠×١٢٠) والإشعار على الصورة: «اختزال BIN: 1,000,000 ← 19,200 نقطة». يعني فوق حد الـ١٠٠ ألف الصفوف بتتجمّع والنص بيقول كده — مش بتترسم نقطة نقطة. الباقي اللي في البند تغطية مش عيب: ويندوز · كارت المصمم · سكاتر على محور نصي · الذاكرة — دول في `DF-312`.

**Where:** `src/omni/viz/render.py`, `render()`; `src/omni/viz/aggregate.py` (`bin2d`, `downsample_series`).

**What it did:** `bin2d` and `downsample_series` existed and had tests, and nothing outside
`crossfilter.py` called them. `omni chart render`, `api.render_chart` and the designer all end in
`render()`, which drew every row it was given and wrote the integrity notice only when a spec
declared a reduction by hand. A ten-million-row scatter went to matplotlib whole.

Measured 2026-12-10 on `c3b1954`, `render()` over a polars frame cut from `/tmp/viz-10m.parquet` — من الهيستوري القديم قبل إعادة تكوين الريبو ١١ ديسمبر — مش قابل للتحقق من الشجرة الحالية
(one core, `/tmp/render10m.py`): point, 10,000,000 rows, 5.34 s, peak 1,675.7 MiB, no notice;
line, 4.60 s, peak 1,677.2 MiB, no notice. The peak includes loading the frame.

**Fixed in v0.1.6:** above `LARGE_ROW_LIMIT` (100,000 rows) a scatter is counted into 160 x 120 cells
and drawn with the count as colour, and a line is reduced to 2,000 points by LTTB. The spec's
integrity block carries the source and plotted counts, so the notice on the image and the caption read
«اختزال BIN: 10,000,000 → 10,177 نقطة». After: point 3.30 s, peak 1,285.1 MiB; line 5.09 s, peak
1,523.0 MiB (the line is slower: a sort and a Python loop). Tests: `tests/test_viz_large_render.py`
(three of them fail on `c3b1954`). — من الهيستوري القديم قبل إعادة تكوين الريبو ١١ ديسمبر — مش قابل للتحقق من الشجرة الحالية

**Not covered:** Windows (لم يُختبر). Datashader, Plotly and GPU rendering are not used. The designer
card and the dashboard view reach `render()` too, but no test drives a large table through them.
A scatter over a categorical or text x is not reduced. Peak memory is dominated by the loaded table.

**Recorded:** 2026-12-10. Target: v0.1.6.

---
## DF-15 — A reader's raw exception text is printed after the Arabic sentence
- الحالة: اتصلح — 13 ديسمبر 2026
- إضافة (13 ديسمبر 2026، `038adb9`): الحارس نفسه كان بيسيب رسالة إنجليزي كاملة تعدّي لما فيها رقم بيكسر تتابع الكلمات (`Bad CRC-32 for file 'xl/worksheets/sheet1.xml'`): كان بيدوّر على ٣ كلمات لاتينية ورا بعض. بقى كمان بيعدّ النص إنجليزي لو مافيهوش حرف عربي خالي و٢ كلمة لاتينية أو أكتر، مع تجاهل خانات القوالب `{rows}`؛ و`NAME_SAMPLES` فيها `shell.reviewers.new_name_en_hint` لأن قيمتها اسم شخص كمثال مش رسالة. التست: `tests/test_arabic_messages_are_arabic_only.py::test_a_short_english_message_with_a_number_in_it_is_not_arabic`. الفازنج قبل: 5 فشل / بعد: 1081 نجاح.

**Where:** `src/omni/imports/service.py:830`, `explain_failure`; the same shape at
`src/omni/imports/service.py:914` for an image the OCR stack refuses. And the screen
does it again on its own: `src/omni/ui/shell/import_screen.py:178` and `:201` pass
`reason=str(error)` into the Arabic sentence (the UX-8 the 2026-12-12 lens recorded
is this same defect, not a second one).

**What it does:** the Arabic sentence is correct, and then the exception's own
`str()` is appended after «التفصيل:», together with the `key='value'` context the
code passes for logging. Measured 2026-12-10 on files written for the purpose:

| file | message the screen shows |
| --- | --- |
| an `.xlsx` holding bytes that are not a zip | Arabic sentence, then `التفصيل: File is not a zip file (kind='xlsx', reason='BadZipFile')` |
| a `.pdf` path that does not exist | Arabic sentence, then `التفصيل: [OMNI-EXT-011] the file does not exist (path='/tmp/probe/df14-missing.pdf') (kind='pdf', reason='PdfError')` |

The reader is given English parser text, an internal error code, the full path
again, and the Python class name of the failure. The sentence before it already
says what to try, so the tail adds nothing a person can act on.

**Not fixed in v0.1.6:** recorded by request so the change is a decision of its
own, not a side effect of the OCR work.

**What "fixed" means:** one Arabic sentence naming the likely cause and the next
step, with the raw text kept in the error's `context` for a log, and a test that
pins the user-facing message to Arabic only.

**ما اتغيّر (13 ديسمبر 2026، `7105be8`+):** موديول واحد `src/omni/format/reasons.py`
هو الطريق الوحيد من استثناء لرسالة للمستخدم:
- `arabic_reason(error)` بيرجّع جملة عربية بس: رسالة `OmniError` لو هي عربي، أو
  جملة من جدول `ARABIC_BY_EXCEPTION` (BadZipFile · FileNotFoundError · PermissionError ·
  UnicodeDecodeError · EmptyDataError · PdfError · TesseractNotFound · Timeout …)،
  أو جملة عامة عربية. أي نص فيه جملة إنجليزي (تلات كلمات لاتينية ورا بعض) بيتشال
  وبيتبدّل بجملة عربية.
- `explain_failure` بقى يرجّع عربي بس، ونص القارئ الخام بقى في `context["detail"]`.
- كل الشاشات اللي كانت بتحط `reason=str(error)` جوّه جملة عربية بقت
  `arabic_reason(error)`: الاستيراد (٣ مواضع + الرسالة الجاية من الخيط)، تصدير
  التقرير، تصدير اللوحة، فتح المشروع، كشف البنك، ومقارنة المصادر (موضعين).
- الرفض الضريبي بقى عربي (`arabic_refusal`): «الفترة برّه اللي المادة بتغطيها…»،
  ونص المحرك الإنجليزي في `detail["reason_en"]` للّوج.
**تست:** `tests/test_arabic_messages_are_arabic_only.py` — 9 اختبارات: الحارس بيمسك
الرسالتين اللي الإدخال سجّلهم حرفيًا، وكل نصوص `ar.json` نضيفة، وكل قالب فيه
`{reason}` بيفضل عربي لما يتعبّى بسبعة أخطاء حقيقية، والرفض الضريبي عربي، وسكان
على `src/omni/ui` بيمنع رجوع `reason=str(error)`.
## DF-16 — Four UI tests fail locally and pass in CI: cause not established
- الحالة: مقفول — **مقاس على ويندوز، ومش عيب منتج** (٣٠ ديسمبر ٢٠٢٦): الملفين اللي فيهم الأربعة اتشغّلوا على `windows-2022` في الرن `52789139253` من شجرة `55d7dfe` → **`24 passed in 31.83s`، صفر فشل**، ومنهم `test_loading_a_csv_goes_through_columnar_storage_with_a_memory_ceiling` و`test_every_nav_entry_opens_a_tab` (٧ باراميترز) و`test_a_nav_entry_with_no_screen_says_so_and_does_not_move`. الفشل اللي اتسجّل كان على مكنة ٢ جيجا لينكس بدون swap، ومحصلش عند أي مستخدم. **اللي لسه مش متقاس:** لابتوب ويندوز بـ٢ جيجا — الرانر عنده ذاكرة أكبر، فالحد الأدنى ده مش مغطّى.

**Where:** `tests/test_ui_nav_entries.py` (dashboards, data, import) and
`tests/test_ui_window.py::test_loading_a_csv_goes_through_columnar_storage_with_a_memory_ceiling`.

**What happens:** on a clean `c3b1954`, one core, Linux, PySide6 6.12.1, `QT_QPA_PLATFORM=offscreen`, — من الهيستوري القديم قبل إعادة تكوين الريبو ١١ ديسمبر — مش قابل للتحقق من الشجرة الحالية
each file run alone with `python -m pytest <file> -q -p no:cacheprovider`: 3 failed 3 passed and
1 failed 9 passed. Errors seen: `RuntimeError: ... QMenu already deleted` (nav entries) and
`IndexError: list index out of range` in `grid.py` `column_label` called from `refresh` (window).
CI run 48587884002 is green with 5,435 passed. (مصدره اتلاشى في إعادة تكوين الريبو ١١ ديسمبر)

**Status:** غير مُحقَّق. The cause is not known; the local environment is the likely difference but
that is a guess. Nothing was changed for it.

**Boundary, as of 2026-12-11:** the boundary is the box, not the product. The full suite completes on
the CI runner (`ubuntu-latest`, 2 cores) and the four tests above pass there; they fail only on this
2 GB box, where they run beside a Qt offscreen platform and a smaller memory ceiling. So: no user has
been shown this failure, and it is not a product defect until one of the four fails on a real machine.
What is *not* known is which of the four would fail on a user's own machine, so a user with 2 GB and
no swap may meet it. Closing it needs a run on a real Windows desktop, not another local attempt.

**Measured on Windows, 30 December 2026.** `diagnose-windows` run `52789139253` on
`windows-2022`, tree `55d7dfe`: the two files that hold all four tests ran together and
printed `24 passed in 31.83s` with no failure — including
`test_loading_a_csv_goes_through_columnar_storage_with_a_memory_ceiling`, the whole
`test_every_nav_entry_opens_a_tab` parameter set, and
`test_a_nav_entry_with_no_screen_says_so_and_does_not_move`. The recorded failure never
reached a user and does not reproduce on the platform the product ships on. What stays
unmeasured is a 2 GB Windows laptop: the runner carries more memory than that, so the
floor this entry describes is still untested there.

**Recorded:** 2026-12-10. Boundary recorded: 2026-12-11.
## DF-17 — A numeric x on a scatter or a line is treated as a list of categories
- الحالة: **اتصلح** — ٢٥ ديسمبر ٢٠٢٦ (`0.1.37`): المحور الرقمي ومحور التواريخ
  بقوا مقياس، والقيم على المحور من قيمتها مش من ترتيبها.

**القياس (٢٥ ديسمبر ٢٠٢٦، ٤٠ صف ومحور x رقمي ١٠…٤٠٠):** قبل → `marks_drawn = 31`
(٣٠ + «الباقي») وتسميات المحور ٤٠ تسمية فئة متقطّعة. بعد → `marks_drawn = 40`،
والتسميات `−50, 0, 50, 100, … 450` (مقياس). التست:
`tests/test_viz_numeric_x_is_a_scale.py` (٧ اختبارات: POINT/LINE/AREA × عدد
العلامات + شكل المحور، وفئات نصية لسه بتتقصّ على ٣١ كضابط). الصورة:
`/downloads/df17-scatter.png`.

**الإصلاح:** `_numeric_positions()` بترجّع أرقام المحور لو كل القيم أرقام (بما فيها
النصوص الرقمية بفواصل عربية)، وPOINT/LINE/AREA بيرسموا على القيمة بدل
`np.arange`، وسقف الـ٣٠ فئة بيتشال عن المحور الرقمي. الفئات النصية زي ما هي.

**محور التواريخ (نفس اليوم):** القياس على سلسلة يومية ٤٠ يوم → قبل
`marks_drawn = 31` (٣٠ + «الباقي»)؛ بعد `marks_drawn = 40` والتسميات تواريخ
متفرّقة `01-01 … 02-09` (`matplotlib.dates`، و`%Y-%m-%d` لما الفترة تزيد على
`DATE_YEAR_SPAN_DAYS`). الصورة: `/downloads/df17-dates.png`.
**الشكل المقبول تاريخ:** `2026-01-15` أو `15/01/2026` بس. الشهر لوحده
(«2026-01») وسلسلة زي «INV-00001» بيفضلوا فئات — الشهر كان بيتعرض باسمه
المشكّل قبل كده، وتست `test_viz_arabic_axis` بيثبّت السلوك ده.

- ملاحظة أصلية (12 ديسمبر 2026): كان الإدخال ده بلا سطر حالة، فالسطر اتضاف

**Where:** `src/omni/viz/render.py`, `render()`: the POINT and LINE/AREA branches draw `np.arange` as x, and
`CAPPED_MARKS` caps x to the top 30 categories plus «الباقي».

**What it does:** found while writing the DF-14 test. A scatter of 1,000 rows with a numeric x draws
31 marks and the caption says «top 30 + الباقي». The x axis shows the values as labels, not on a scale:
the 10M line image has overlapping unreadable tick labels.

**What "fixed" means:** a numeric (or date) x on POINT, LINE and AREA is placed by value on a numeric axis
and is not capped. Its test arrives with the fix. Not fixed in this patch because it changes how
existing charts look.

**Recorded:** 2026-12-10. Target: v0.1.6, decision needed.


---
## DF-18 — Every dashboards screen keeps about 2.7 MB after it is closed: not reproduced, the measurement was wrong
- الحالة: مقفول — **إنذار كاذب، مش إصلاح** (٣٠ ديسمبر ٢٠٢٦). القياس اللي اتسجّل كان غلط: `deleteLater()` + `processEvents()` مابيوصلش حدث `DeferredDelete`، فالـ٢٠٠ دورة كانت بتسيب ٢٠٠ شاشة حيّة، والزيادة كانت الشاشات نفسها مش تسريب من شاشة واحدة. بإضافة `sendPostedEvents(None, DeferredDelete)` الزيادة بقت **+0.0 ميجا** و**0/200** كائن C++ حيّ. الحارس اللي بيمسك الحالة دي دلوقتي: `tests/test_ui_screens_do_not_leak.py` — `6 passed in 31.43s` (٣٠ ديسمبر ٢٠٢٦، `QT_QPA_PLATFORM=offscreen`). مفيش سطر منتج اتغيّر، ومابيتحسبش إصلاح مُسلَّم.

**This is not a fix.** Nothing in the product changed: the growth was an artefact of the harness, so
DF-18 is closed as a **false alarm**, and it does not count as a delivered repair anywhere.

**Where:** the record, not the product. `src/omni/ui/views/dashboards.py` (`DashboardsScreen`).

**What was recorded on 2026-12-10:** measured on a 2 GB Linux box with `QT_QPA_PLATFORM=offscreen`,
one process, `QApplication.processEvents()` plus `gc.collect()` after every close:

| 200 cycles of create → show → close → deleteLater | RSS after 50 | RSS after 200 | delta |
| --- | --- | --- | --- |
| `DashboardsScreen(None, "light", None)` | 520.4 MB | 1054.9 MB | **+534.5 MB** |
| `Card("عنوان تجريبي", "light")` | 1057.8 MB | 1066.1 MB | +8.4 MB |

**What that measured:** `QApplication.processEvents()` on its own does not deliver `DeferredDelete`
events. The cycle called `deleteLater()` and then `processEvents()`, so nothing was ever destroyed:
every cycle left one whole widget tree alive with a valid C++ object behind it. The growth was 200
live screens, not one screen leaking.

**Re-measured, same script, same 200 cycles, one line different:**

| 200 cycles | RSS after 50 | RSS after 200 | delta | screens alive | C++ objects valid |
| --- | --- | --- | --- | --- | --- |
| `processEvents()` only, as recorded | 511.2 MB | 1045.7 MB | **+534.6 MB** | 200/200 | 200/200 |
| plus `sendPostedEvents(None, DeferredDelete)` | 338.6 MB | 338.6 MB | **+0.0 MB** | 0/200 | 0/200 |

**Every main screen, 200 cycles each, deferred deletes flushed:**

| screen | @50 | @200 | delta | alive | C++ valid |
| --- | --- | --- | --- | --- | --- |
| `DashboardsScreen` | 338.9 | 338.9 | +0.1 | 0/200 | 0/200 |
| `DashboardScreen` (shell) | 342.5 | 342.5 | +0.0 | 0/200 | 0/200 |
| `ReviewScreen` | 343.5 | 343.5 | +0.0 | 0/200 | 0/200 |
| `ReviewersScreen` | 343.5 | 343.5 | +0.0 | 0/200 | 0/200 |
| `CrossSourceScreen` | 343.8 | 343.8 | +0.0 | 0/200 | 0/200 |
| `AssuranceScreen` | 343.9 | 344.0 | +0.0 | 0/200 | 0/200 |
| `ImportScreen` | 344.0 | 344.0 | +0.0 | 0/200 | 0/200 |
| `HomeScreen` | 344.3 | 344.3 | +0.0 | 0/200 | 0/200 |
| `AnalysisScreen` | 336.6 | 336.6 | +0.1 | 0/200 | 0/200 |

**Charts:** 200 column renders at `dpi=110`, same sampling: 345.6 MB at 50, 346.3 MB at 200,
**+0.8 MB**, 157 ms per render.

**The DF-16 line is withdrawn.** `tests/conftest.py` already runs `sendPostedEvents(None, DeferredDelete)`
and clears hidden top-levels between tests, so the suite does not leave screens behind and this was
not the cause of the local OOM. DF-16 stays open with its cause unknown.

**What "fixed" means (revised):** a test that holds the lifetime, not only a number.
`tests/test_ui_screens_do_not_leak.py`: 40 closed screens leave no valid C++ object, and 200 cycles
grow less than 10 MB past the 50-cycle mark. Both pass.

**Recorded:** 2026-12-10. **Corrected:** 2026-12-11.

## DF-19 — Opening a screen left a folder and its pictures behind in /tmp, every time
- الحالة: مقفول (14 ديسمبر 2026) — الإصلاح والقياس والتست كانوا في نفس الإدخال من 12 ديسمبر،
  وسطر الحالة فضل «مفتوح» غلط لحد النهاردة. الدليل على الرأس الحالي:
  `pytest tests/test_ui_screens_do_not_leak.py -q` → **`6 passed in 33.52s`**،
  و`src/omni/ui/scratch.py` موجود (مجلد واحد لكل نوع، اسم الملف برقم من `scratch_number`،
  والمجلد بيتمسح عند خروج العملية، ومجلد التصدير `omni-export` واحد وبيتنضّف بعد ٧ أيام).
  القياس المسجّل: ٢٠٠ فتح/غلق لشاشة الداشبورد عملوا **مجلد واحد**، والأربعة أنواع مع بعض
  عملوا ٤ مجلدات في رن كامل وكلهم راحوا بعد الخروج.

**What the reader got:** every time the program opened a screen, it made a new folder in `/tmp` and
drew that screen's charts into it. Nothing ever removed the folder or the pictures, so a session left
one behind per screen, and the folders stayed after the window closed. On this box the leftovers
reached **2,304 folders**: 1,105 from card paints, 863 from screens, 188 from sample projects, 109
from previews, 12 from highlights. The designer had already hit the end of that road once: its
comment records 65,211 entries in `/tmp` and a call failing with "Too many links". A user who works
in this program for a year would have thousands of folders there with nothing saying which are stale.

**Where:** `src/omni/ui/views/dashboards.py`, `src/omni/ui/designer.py` (three places),
`src/omni/ui/shell/dashboard.py`. Each called `tempfile.mkdtemp` at the moment it needed a file, and
none of them removed what it made.

**Fixed:** `src/omni/ui/scratch.py` makes one folder per kind for the whole process and reuses it;
every file name carries a number from `scratch_number`, so two screens open at the same time write
two files and neither overwrites the other's picture; and the folder is removed when the process
exits. The export folder is the exception the reader needs: it keeps a fixed name (`omni-export`), so
there is one of it and not one per run, and the program deletes exported files older than a week at
startup (`prune_exports`, `EXPORT_KEEP_DAYS = 7`). Nothing newer is touched, and no other folder is
read.

**Measured:** 200 create-and-close cycles of `DashboardsScreen` made **1** folder (`omni-dash-…`).
The four kinds together made 4 folders in a whole run, and all 4 were gone after the process exited.
The 2,304 folders left by the old code and by the measurements were deleted.

**Test:** `tests/test_ui_screens_do_not_leak.py` — one folder shared by every screen, two screens'
export paths differ, two screens drawing a chart with the same name write two files that both exist
on disk, the export folder has the same name in every run, and a week-old export is deleted while
today's export and a rendered picture are left alone.

**Recorded and fixed:** 2026-12-11.

---
- **نتيجة CI على `4f76c1d` (48668131657) و`aa5ee55`: CI محجوب، مش قابل للقياس** (والكوميتين من الهيستوري القديم قبل إعادة تكوين الريبو ١١ ديسمبر — مش قابل للتحقق من الشجرة الحالية) — Actions على الريبو محجوب لحد ١ يناير، فمفيش نتيجة تشغيل تتقرا. اللي يتقاس محليًا هو اللي في البنود التانية.

## DF-Q1 — سؤال مفتوح: هل الديسكتوب يفتح مشاريع تخزين كواجهة أولى؟
- **الحالة: سؤال مفتوح — مسجّل 14 ديسمبر 2026، وقرار محمد: «لأ دلوقتي، سجّله وسيبه».**

النهاردة الديسكتوب بيفتح **ملف بيانات** (`MainWindow.load_path`)، ومشروعه المحفوظ حاجة تانية
(`src/omni/ui/project_file.py`: مصدر + قرارات + فلاتر + عروض)، ومفيهوش أي مخزن. ومشروع
التخزين (`src/omni/storage/project.py`: مخزن معنون + كتالوج + مفتاح + journal) بيتفتح من
الـCLI و`reporting` بس — صفر نداء من `src/omni/ui`.

**اللي اتعمل بدل السؤال:** سطر الحماية في شريط الحالة بيتحسب من الملف المفتوح نفسه:
لو الملف جوه مجلد فيه `manifest.json` سليم، السطر بيوصف المشروع ده (من غير ما يفتحه)؛
ولو ملف عادي، السطر مايظهرش (`src/omni/ui/shell/protection.py`).

**حجم الشغل لو اتعمل:** سطح واجهة جديد (فتح/إنشاء مشروع، واختيار المشروع الحالي)، وقرار
«ملف واحد ولا مشروع بمخزن» للمشروع المحفوظ، وترحيل لملفات المشروع اللي محمد عنده بالفعل،
وربط المخزن بالشاشات (الكتالوج، الإصدارات، الكاش). ده مش إصلاح — ده شكل منتج تاني.

**مين اللي طلبه:** محدش. محمد مش طالبه، وقرار 14 ديسمبر 2026 إنه مايبدأش.

---

## DF-20 — type errors across the whole tree, outside the CI gate's reach
- الحالة: مفتوح — كان الإدخال ده بلا سطر حالة، فالسطر اتضاف (12 ديسمبر 2026)

**Where:** the whole of `src/omni`, found by `mypy --strict`-level settings run over the tree rather
than over the changed files. The CI gate runs mypy on the files a push touches
(`mypy --follow-imports=silent` over the changed modules), so it is green while this debt sits
untouched in modules no recent patch has opened.

**The number, and where it came from:** `python -m mypy` (mypy 2.4.1, the version pinned in the
dev extra), over `src/omni`, on 13 December 2026: **66 errors in 19 files**. The 117 this entry used
to carry, and the 44 quoted beside it, were the same debt under two versions of the same tool —
which is exactly why the rule above exists. A number here without its command and version is not a
measurement. The plan is a baseline file (`ci/mypy-baseline.txt`) that fails a run only when the
count in a file grows or an error appears in a file the baseline does not carry: a mass rewrite of
`ui/shell/controller.py` at night is a risk to working code, and it is a session of its own.

**Count:** **44 errors in 15 files** (414 source files checked), measured 2026-12-11 on `a272cbb` — من الهيستوري القديم قبل إعادة تكوين الريبو ١١ ديسمبر — مش قابل للتحقق من الشجرة الحالية
with the tool the project pins and the project's own config: `python -m mypy` with `mypy==2.4.1`
and `strict = true` from `pyproject.toml`, the six modules excluded there left excluded. Per file:
`ui/components/data_table.py` 13, `reporting/pdf.py` 7, `extract/tables.py` 6,
`assurance/engine.py` 3, `analysis/cross_source/compare.py` 3, `core/licence.py` 2, `bank/model.py` 2,
`assurance/threeway.py` 2, and one each in `viz/axis.py`, `viz/aggregate.py`,
`validation/confidence.py`, `ui/shell/analysis.py`, `storage/columnar.py`, `reporting/table_report.py`,
`bank/read.py`.

**The earlier number was 117 in 30 files**, and it is the same debt measured with the mypy that was
current when the CI comment was written. `pyproject.toml` now pins the version for exactly this
reason: the comment there records a range letting CI resolve a mypy that reported nine errors on code
this environment calls clean. So 117 and 44 are one defect seen by two tools, not two defects, and
`compare.py`'s three errors are already inside the 44 rather than added to it.

The changed-file gate at the same commit is green over a narrower scope:
`Success: no issues found in 63 source files` (run 48668131657) and (مصدره اتلاشى في إعادة تكوين الريبو ١١ ديسمبر)
`Success: no issues found in 9 source files` for the batch before it. One measures a push, the other
measures the product.

**Why it is a defect and not a preference:** each of them is a place where a value's type is not
what the code around it assumes. Some are annotation gaps, but the class also hides real ones: an
`Optional` used without a check, a `dict[str, Any]` passed where a dataclass is expected. A type
error that no gate reads is a false green of the same family as DF-13: the gate reports success over
a scope narrower than the claim «the code type-checks».

**What "fixed" means:** the 117 reach zero, and the gate's scope grows to the tree so the number
cannot climb back. No `# type: ignore` is added to reach zero: an ignore that hides an error is the
same false green in a smaller box.

**Decision (2026-12-11):** not now. Recorded with its count, and scheduled last before the sale.

**قياس 2026-12-24 (نفس الأمر والأداة):** `python -m mypy` بـmypy 2.4.1 على
`src/omni` → **44 خطأ في 16 ملف**. الـbaseline اتحادّد على الـ44/16 بدل 66/19،
يعني أي خطأ جديد في أي ملف — حتى لو الملف ده نزل عدده — بيسقّط خطوة
`mypy baseline` في `scripts/gate.sh`. الضابط السالب: نقصان عدد ملف واحد في
الـbaseline بواحد خلّى الفحص يقول `mypy debt grew in src/omni/bank/model.py:
2 now, 1 in the baseline`. البند لسه مفتوح: الشرط بتاعه صفر، والـ44 هي الدَين
المتبقّي (الأغلب في `reporting/pdf_arabic.py` و`ui/components/data_table.py`).

**Recorded:** 2026-12-11.

---
## DF-280 — إجراءات بتوري حاجة، ومفيش حاجة في البرنامج بتنادي عليها

- الحالة: **مفتوح — ٢٥ ديسمبر ٢٠٢٦.**
- **القياس:** مسح على `src/omni` لكل دالة جسمها فيه `setVisible(True)` أو `.show()`،
  وعدّ كل ذكر لاسمها في الشجرة (فـ`connect(self.name)` محسوب). ١٤ دالة مالهاش أي
  نداء؛ ٨ منهم دوال قراءة للاختبار (`rules_rows` · `sample_indexes` · `banner_text` …)
  مش شاشات. الباقي **٦**:
  - `show_rules` — `ui/shell/assurance_screen.py` — لوحة نتائج تقييم القواعد (ده [[DF-21]]).
  - `show_pack` — `ui/rules_panel.py` — بانر الحزمة (معتمدة/مش معتمدة).
  - `track_job` — `ui/shell/controller.py` — تتبّع المهام الطويلة. **اتصلح في 0.1.38:** خمس مواقع بتشغّل شغل طويل (ترتيب · بحث · تجميع · كشف الأخطاء · تحميل ملف) كانت بتنادي `JobCenter.track` مباشرة، والـdock بيبدأ مخفي — فالشغل كان بيتسجّل ومش بيبان. الخمسة بقوا على `track_job`. الحارس: `tests/test_a_job_cannot_start_without_the_centre.py` (٢، والكونترول السلبي اتأكد).
  - `prompt_if_needed` — `commercial/wiring.py` — سؤال الترخيص.
  - `set_review_confidence` — `ui/window.py` — وسم الثقة على الخلية. **مش عيب:** الودجت `ConfidenceBadge` بيقول «مفيش درجة» صراحةً (نص + tooltip) لما مفيش منتج، والدالة مستنية منتج مش موجود في مسار الجريد (الجريد بيقرا من `DuckTableModel`، والـ`provenance_for` على `dataset.Frame`). لما الجريد يبقى شايل مصدر كل خلية، الدرجة تتوصل.
  - `register_screen` — `ui/shell/controller.py` — تسجيل شاشة في الشل.
- **يعني:** كل واحدة منهم بتتثبت بتست بينادي الدالة مباشرة؛ مفيش إجراء مستخدم بيوصلها.
  مش كلها عيوب بالضرورة — بعضها ممكن يكون كود زيادة يتشال.
- **المطلوب:** لكل واحدة: توصيلها بإجراء مستخدم + تست بيضغط الزرار الحقيقي، أو شيلها.
  مفيش دالة بتوري حاجة وتفضل مش موصولة.

## DF-21 — The rule-evaluation panel is a 117-pixel strip at the bottom of the card
- الحالة: **مفتوح — ٢٥ ديسمبر ٢٠٢٦.** اتقفل على القياس الغلط: التستات والصور كانت من هارنس بينادي `show_rules()` مباشرة.
- **٠.١.٣٨ (٢٥ ديسمبر ٢٠٢٦): اللوحة الميتة اتشالت من الشاشة.** الودجت كان متنصّب ومخفي، ومفيش إجراء
  مستخدم بيوصله. القرار (الوالد): تتشال من الشاشة، والزرار يفضل بيدّي حصيلته الحقيقية في السطر —
  لأن ده فحص حقيقي بنتيجة حقيقية. الودجت نفسه (`omni.ui.rules_panel`) باقي لـ0.1.39.
- **ليه الإصلاح الحقيقي مش ممكن دلوقتي (بالأرقام):** الباكات في `src/omni/fiscal/data` = ١٦ ملف،
  ٥٨ قاعدة، **صفر** قاعدة فيها `expression`. `rules.engine.evaluate` بيفهم تعبيرات، وقواعد الباك
  جمل نصية بمصدرها (`statement_ar` · `citation` · `source_id`). فمفيش جسر بيانات يتكتب: الناقص
  **٧ تعبيرات** (أحدث `eg-income 2026.1.9` بـ٤، و`eg-income-91 2026.1.5` بـ٣) وكل حد فيهم
  محتاج مصدره — **قرار محمد**، مش اختراع. البند ده لـ0.1.39.
- **القياس اللي فتحه تاني (البوابة، ثم تحقق بالكود):** `grep -rn 'show_rules(' src/omni` بيرجّع **تعريف الدالة بس** (`assurance_screen.py:408`) — مفيش أي نداء من البرنامج. النداء التاني على الرؤية `setVisible(False)` في سطر ٣٥٥ وقت البناء. يعني **لوحة نتائج تقييم القواعد مش بتظهر أبدًا** لما المستخدم يضغط «افحص القواعد»: `run_rules_check` (سطر ٧٥٥) بيحسب ويحدّث السطر والحصيلة، واللوحة بتفضل ٢٥px بصفر سطور.
- **ليه الحارس مانعش:** `tests/test_ui_rules_approval_surface.py:156` و`:202` بينادوا `screen.show_rules(...)` مباشرة — بيثبتوا إن الدالة شغالة، مش إن زرار بيوصّلها. ونفس الكلام على الصور: `rules-panel-1.png` اتصوّرت من هارنس، والجدول فوقها «لا صفوف لعرضها» — يعني مش مسار مستخدم.
- **المطلوب:** `run_rules_check` يخلّي اللوحة ظاهرة (نتائج أو «مفيش ملاحظات») · تست بيضغط **الزرار الحقيقي** على ملف حقيقي ويتأكد إن الحاوية ظاهرة وارتفاعها ≥ ٣ سطور (التستات القديمة تفضل زي ما هي) · **مسح عام**: كل دالة بتوري حاجة (`show_*` / `setVisible(True)` / `setCurrentIndex`) لازم يكون ليها نداء من إجراء مستخدم — أي دالة بلا نداء = شاشة مش موجودة · وبعدها لقطة من الضغط الحقيقي على ١٠٠/١٢٥/١٥٠٪.
- **قاعدة اتصوير (من الوالد، ٢٥ ديسمبر ٢٠٢٦):** أي صورة كدليل لازم تكون من مسار المستخدم الحقيقي؛ ولو من هارنس، يتقال في سطرها.

**القياس اللي اتاخد قبل الإصلاح (٢٤ ديسمبر ٢٠٢٦، ١٠٠٪/١٢٥٪/١٥٠٪):** لوحة
«نتائج تقييم القواعد» جوه كارت الفحص كانت محتاجة **١٦٥px** (و`sizeHint` ١٩٣)
والكارت كان بييديها **١٥٣px**، والشارح جوه الحاوية `max = 0` — يعني **سطر واحد
من ٨** كان ظاهر والباقي مش مقروء ولا موصول بيه. الرقم ١١٧px اللي الإدخال ده
كان مكتوب بيه كان قياس صورة من غير الأمر اللي طلّعه؛ الرقم الصح من الشاشة
نفسها هو ١٥٣/١٦٥.
**الإصلاح:** كروت شاشة الفحص بقت جوه `QScrollArea` (الكارت بياخد قدّ محتواه
والشاشة بتتسكرول بدلها)، وبعد تثبيت ارتفاع الحاوية الكارت بيعيد حساب مقاسه
(`adjustSize`). النتيجة بعد الإصلاح: الكارت **٣٣٤px**، واللوحة **١٦٥px**،
و**٨ صفوف من ٨** ظاهرين على التلات مقاسات، والشارح الداخلي مالوش لازمة
(`max = 0`) لأن كل حاجة بانة.
**الصور:** `/downloads/rules-panel-1.png` و`-1.25.png` و`-1.5.png`.
**التست:** `tests/test_ui_assurance_screen.py` و`test_ui_assurance_sample.py`
و`test_ui_rules_check_card.py` و`test_ui_rules_approval_surface.py` → **29 passed**.

**Where:** the «نتائج تقييم القواعد» panel inside the card in
`src/omni/ui/shell/dashboard.py` (the panel itself is
`src/omni/ui/shell/b_shell.py`'s rule list, mounted into the card).

**What it does:** the panel that a user opens to read *why* a figure is marked not
approved is laid out as a strip about **117 pixels** tall at the bottom of the
card, under a large empty table. The result the accountant came for is in the
narrowest place on the screen. Found while looking at the DF-14 approval-banner
screenshot on 2026-12-11: the banner fixed the label, and the panel underneath it
is the place the reasoning is read.

**Where the number comes from:** the screenshot, not a code measurement. That is
enough to name the defect and not enough to size the fix: the fix measures the
panel's actual height at 100 %, 125 % and 150 % DPI before choosing a layout.

**What "fixed" means:** the panel gets the space its content needs (a real table
with rows the user scrolls, not a strip), the rule text stays readable at all
three DPI settings, and a screenshot at each setting is attached to the fix.

**Recorded:** 2026-12-11. Not fixed before the current CI run: it is a layout
change and the UI lane owns it.

---
- **قياس ٣١ ديسمبر ٢٠٢٦ (الشجرة الحالية، `cc11b78`) — والقياس اتاخد من الصورة، مش من القسمة:**
  - **١٠ ملاحظات في جدول واحد** (ملف فيه ٧ أعمدة فاضية + خانة بحرف بديل + عمود فلوس فيه قيمة مش مقروءة + صفوف مكررة → `check_frame` طلّع ١٠: ٧×OMNI-VAL-067 · OMNI-VAL-069 · OMNI-VAL-065 · OMNI-VAL-068).
  - **القياس من الصورة** (`/downloads/rules-check-8-findings.png`، ١٢٨٠×٩٠٠، الجدول عند y=٨٠ وارتفاعه ١٩٢px): رصدت خطوط النص بمسح الصفوف بالبكسل — **رأس الجدول عند y=٨٩، وتحته ٦ سطور كاملة** (١٩٤/٢١٩/٢٤٥...) بمسافة **٢٦px بين بدايات السطور** (٢٦ · ٢٦ · ٢٦ · ٢٧ · ٢٥ · ٢٦ — مقاسة مش محسوبة)، و**السطر السابع مقصوص** عند حد الجدول (شريط ١px عند y=٢٧١).
  - **الباقي موصول:** شريط تمرير رأسي موجود (`max=4` · `pageStep=6`) — التمرير بيوصل لآخر ٤ ملاحظات (صورة تانية: `/downloads/rules-check-8-findings-scrolled.png`).
  - **تصحيح على كلامي السابق:** «٦ سطور مقروءة» اللي كتبتها قبل كده كانت **١٦٥ ÷ ٢٦** — حساب سعة، مش حاجة اتشافت. المقاس من الصورة: **٦ سطور كاملة + السابع مقصوص + شريط تمرير**. يعني اللوحة مقروءة ومفيش سطر مخفي بلا طريق، بس **اللي بيتشال من غير تمرير هو السطر السابع**.
  - **حارس:** `tests/test_ui_rules_check_button_opens_the_table.py` — بيضغط `RulesCheckRun` على جدول حقيقي ويتأكد إن الجدول ظاهر وفيه صفوف والجزء المرئي ≥٣ سطور، وتست تاني إن الزرار على شاشة فاضية بيقول السبب. **النفي:** `setVisible(bool(shown))` → `setVisible(False)` = `1 failed`، ورجّعت = `2 passed`.
  - **اللي لسه مفتوح:** (١) الجسر بين قواعد الباك والتعبيرات — **٧ تعبيرات** محتاجة مصدرها من محمد. (٢) **١٢٥٪ و١٥٠٪ ما اتقاسوش**: `QT_SCALE_FACTOR` على الـoffscreen ماغيّرش حاجة (ارتفاع السطر فضل ٢٦px) — يعني مش قياس تكبير حقيقي. (٣) المسح العام لكل `show_*`/`setVisible(True)` بلا نداء = **DF-280**.

## DF-22 — التقرير بيتصدّر وورد أو HTML بس: مفيش PDF من الواجهة
- الحالة: مقفول — **مدموج في DF-44** (٣٠ ديسمبر ٢٠٢٦). الاتنين نفس العيب: زرار PDF مش موجود لأن مسار التحويل مش مقيس على ويندوز. DF-44 فيه التفصيل والقياس والتكلفة والقرار، فأي شغل على البند ده يتحسب على DF-44 وميتعدّش مرتين.

(The patch that added this entry numbered it DF-15, which the raw-exception entry
above already holds. Renumbered on merge, 2026-12-11.)

**Where:** `src/omni/ui/shell/controller.py` — `export_report`.

**What it does:** `write_report` بيكتب `.pdf` كمان، والـPDF هو الملف اللي بيروح
للعميل. الشاشة بتعرض وورد وHTML بس، لأن مسار الـPDF بيحوّل مستند الوورد عن
طريق LibreOffice، والتحويل ده **مش مقيس على ويندوز**. زرار بيفشل عند المستخدم
أسوأ من زرار مش موجود، فالزرار مش موجود — واللي عايز PDF بيصدّر وورد ويفتحه.

**What "fixed" means:** زرار PDF يظهر لما بناء ويندوز يبقى معاه مسار تحويل
مقيس (محوّل مضمّن، أو فحص وجود LibreOffice قبل العرض)، واختبار يغطي الرفض لما
المحوّل مش موجود. لحد ساعتها البند ده مفتوح.

**Recorded:** 2026-12-11. Target: v0.1.6. Owner: the UI builder (`controller.py`).
## DF-23 — No report builder evaluates rule packs, so the printed warning names no pack
- الحالة: اتصلح (٣١ ديسمبر ٢٠٢٦) — **أول باني تقارير حقيقي بقى يوصّل الحزمة:** `src/omni/reporting/tax_report.py:266` بيمرّر `unreviewed_packs=() if outcome.pack_approved else (outcome.pack,)`. **القياس على التقرير كامل، مش على المحرك:** `compute_case("wht_services", {"amount":"10000","day":"2026-06-01"})` → الحزمة `eg-wht@2026.2.5` و`pack_approved=False`، واللافتة في التقرير = «غير معتمد — القاعدة لم تُراجع — حزم لم يراجعها مختص مؤهل: eg-wht@2026.2.5»، وعدد مرات ظهورها: **١ في HTML · ١ في Word · ١ في Excel** (والاسم `eg-wht@2026.2.5` موجود في التلاتة). وبالمقابل: نفس التقرير بحزمة موقّعة (`replace(outcome, pack_approved=True)`) → `approval_flag` فاضي، ومفيش لافتة في أي صيغة من التلاتة. **حارس:** `tests/test_tax_report_names_its_unreviewed_pack.py` (٢ تستات). **النفي:** خليت `unreviewed_packs=()` في `tax_report.py` → `1 failed`؛ رجّعت → `2 passed`. **اللي لسه مش متحقّق:** البواني التانية (`statements.py` · `project_report.py` · `table_report.py`) لسه مابتقيّمش حزم قواعد أصلًا، فمفيش عندها حزمة تتسمّى — ده مش عيب في اللافتة، ومسجّل هنا كي ما يتقراش كإنه تغطية كاملة.

**Where:** `src/omni/reporting/engine.py` (`build(..., unreviewed_packs=...)`) and
`src/omni/rules/approval.py` (`approval_flag(state, *, lang, packs)`).

**What is built:** the words have one owner. `approval_flag` with no packs is
`NOT_APPROVED_AR` letter for letter; with packs it appends them to the same
sentence, never a second one. `build()` takes pack ids and builds the flag
itself, so no caller can put the short sentence on a printed report. Five tests
hold it: the report names its pack once, and HTML, Word and XLSX each carry the
sentence exactly once.

**What it does:** every report builder in the tree today (`statements.py`,
`project_report.py`, `table_report.py`) assembles figures from the ledger and
evaluates no rule pack, so none of them passes a pack id. The paper therefore
carries no approval warning at all today: the machine is wired and tested, and
no caller reaches it. A reader of a printed report still cannot see which rules
produced the figures.

**What "fixed" means:** the first report built from rule-pack results passes
`unreviewed_packs` (pack ids whose `is_approved` is false), and a test on that
whole report — not on the engine alone — shows the pack named once in HTML, Word
and XLSX. Until then no claim is made that a printed report names its packs.

**Recorded:** 2026-12-11. Target: the first report that renders rule results.
## DF-24 — The Windows UI job stops at its gate-list check: no UI test runs on Windows at all
- الحالة: اتصلح — ٣٠ ديسمبر ٢٠٢٦. **مقاس على ويندوز:** وركفلو `ui-windows.yml` (جوب واحد على `windows-2022`) شغّل نفس الثمانية ملفات اللي في `ui-linux` واحد واحد، والنتيجة **٠ فشل من ٨** و**٦٢ تست عدّوا**: `test_ui_access` 5 (21.6s) · `test_ui_review_screen` 11 (19.8s) · `test_ui_b_theme` 21 (118.5s) · `test_ui_theme_repaint` 3 (5.0s) · `test_dashboards_states` 7 (5.5s) · `test_ui_design` 11 (27.4s) · `test_theme_switch_is_cheap_and_fonts_are_shipped` 3 (14.7s) · `test_ui_windows_do_not_accumulate` 1 (42.1s). **الرن `52772298783`**، والجوب كله من أول الـcheckout لآخر خطوة **٧ دقايق و٣١ ثانية** (فيه تنزيل حزمة البناء المثبّتة). النسخة على `next` في `af7d8b6` (الملف دخل لوحده)، ودفعة `main` المنفصلة اللي خلت `workflow_dispatch` يشتغل مش في تاريخ `next` فمش بتتسجّل هنا.
- **مش بوابة:** `continue-on-error` و`exit 0` — بيقيس وبيبلّغ، ومابيوقفش بناء ولا تسليم. وتصحيح الاسم: البيزلاين اللينكس كان مسجّل `--job ui-windows` وبقى `--job ui-linux`.

**Where:** `scripts/check_ui_gate_lists.py`, run by the step "Every UI test file is
in one of the two gate lists" in `.github/workflows/windows.yml` (job `ui-windows`).

**What happens:** on `a685664` the script exits 1 and reports **17 problems**, each — من الهيستوري القديم قبل إعادة تكوين الريبو ١١ ديسمبر — مش قابل للتحقق من الشجرة الحالية
of the shape `tests/test_ui_*.py: on disk but in neither the UI job's list nor
ui_gate_suite_only.txt, so no gate was chosen for it`. That step runs **before**
"UI and theme files, one process each", so the job fails at the check and **no UI
test runs on Windows at all** — not the eight files the job names, not the suite.

The 17 files and the number predate the 2026-12-11 patches; none of those patches
adds a `tests/test_ui_*.py`.

**Why nobody saw it:** the check exists only in `windows.yml`, and that workflow is
`workflow_dispatch`. No pull-request run has ever executed it, so the PR check has
been green while the Windows UI gate could not start.

**Not the same gap as P17-21.** The workflow does open the real window from the
built exe ("Open the real window from the built exe": startup log plus the facts
line, with `--check`), and it does run eight UI files on `windows-2022`. What it
never does is take a screenshot on a real Windows desktop: `tests/test_ui_screenshots.py`
is named in `ui_gate_suite_only.txt` (line 40) and runs in the suite job under
`QT_QPA_PLATFORM=offscreen`.

**Status: open.** The fix is a decision per file — name it in the UI job's list,
name it in `ui_gate_suite_only.txt`, or delete the file no gate wants — and then a
manual Windows run to prove the job reaches the UI step. A bulk add to a list
would be the wrong fix: the lists are what decides which file runs where.
## XSRC-NOTES-1 — The engine reports an unclear pairing, and the screen never says it

`compare_sources` records what it could not settle in `comparison.notes`:
`duplicate:` when two rows on one side share a key, `cluster:` when the engine put
more than one row from the same source in one cluster. `CrossSourceScreen.compare()`
read `rows`, `counts` and `totals` and never `notes`, so two rows with the same key
were paired with the first of them and the reviewer saw «مطابق» with nothing saying
the pairing was a guess. The `duplicate`/`cluster` branches in `_warning_words`
could not fire either: only `row.warnings` reaches it.

The note itself was built from the engine's pairing key, which is lower-cased and
joins the key columns with `0x1F`, so printing it as it stood would have put a
control character in front of the reviewer.

**What "fixed" means:** the note names the key the way the file writes it, and the
screen shows it as a warning chip under the table. Tests:
`test_a_repeated_key_is_reported_in_the_words_the_user_reads`,
`test_the_screen_says_when_the_pairing_is_not_clear` and
`test_a_merged_cluster_names_rows_the_way_the_file_numbers_them`.

**Status: fixed.** The note now names the key the way the file writes it, and the screen
- التغطية: `tests/test_cross_source_compare.py::test_the_three_states_a_reviewer_cares_about` (اتظبط في الاختبار ده)
shows it as a warning chip under the table.

## XSRC-PANES-1 — Closing the screen while its timer is running raises after the widgets are gone

`CrossSourceScreen._fit_linked_panes` is called from a timer. When the screen is
closed (or the tab changes) before the timer fires, Qt has already destroyed the
`DataTable` widgets, and `table.isVisibleTo(self)` raises
`RuntimeError: libshiboken: Internal C++ object (DataTable) already deleted`.

It shows up on stderr during test teardown, so it never fails a test and never
reaches a user as a message: it is a crash inside a callback that Qt swallows.

**What "fixed" means:** the callback checks that the widgets are still alive
before touching them, and returns quietly when they are not.

**Status: fixed.** `_fit_linked_panes` and `resizeEvent` ask `shiboken6.isValid`
before touching the table, the detail pane or the splitter, and return in silence
when Qt has already destroyed them. Test:
`test_fitting_the_panes_after_the_widgets_are_gone_returns_quietly` — it deletes the
table and calls the callback; before the guard it raises the `RuntimeError` above,
and now it returns.

## XSRC-TOTAL-2 — The suggested total counts the total row as a row of data

`CrossSourceScreen._totals_suggestions` compares the total a file writes for itself
(`declared_totals`) with `comparison.totals`, which sums every row on that side.
When the file carries its own total row — the case `declared_totals` exists for —
that row is summed too, so the difference the line reports is the declared total
plus the row sum, not the gap between them.

Measured on a five-row sheet (F-1 1,000.00, F-2 2,000.00, F-3 400.00, F-4 900.00,
and a row reading «الإجمالي» 5,000.00): the line says «مجموع صفوفه 9,300.00 · فرق
4,300.00». The rows other than the total add up to 4,300.00 and the gap is 700.00.
The same totals feed the big total line and the declared-vs-ledger line, and the
total row reaches `gap_lines` as well, where it shows up as a row that explains the
difference: «الفرق جاي من ٤ صفوف: الإجمالي (+5,000.00)، F-1 (+100.00)، ...».

**What "fixed" means:** the row sum leaves out the rows that are themselves a
declared total, so the gap is the declared total minus the rows of data. Whether a
total row stays in the table and counts in `counts` is the owner's call.

**Owner's decision:** the total row stays visible in the table and is marked as a
total (its own background and «إجمالي الملف» in the status column), and it leaves
every sum, comparison and gap line. Measured on the five-row sheet above: the line
now says «مجموع الصفوف 4,300.00 · فرق 700.00», and `gap_lines` no longer offers the
total row as a row that explains the difference.

**Status: fixed.** Tests:
- التغطية: `tests/test_cross_source_compare.py::test_the_total_row_stays_visible_and_stays_out_of_every_sum` (اتظبط في الاختبار ده)
`test_the_total_row_stays_visible_and_stays_out_of_every_sum`,
`test_a_total_row_out_of_place_is_reported_and_never_guessed` and
`test_the_file_total_row_is_marked_and_stays_out_of_the_difference`.

## XSRC-SIGN-1 — A contra amount is not normalised before the comparison

The comparison reads a row's amount exactly as the source wrote it, sign included.
`_difference` computes `sales − invoice`, which is the right rule when both sides
carry the same item's amount in the same direction. When one source stores a
contra entry as a negative (`-51,981.00` where the other writes `51,981.00`), the
subtraction adds the two instead of cancelling them: measured on one invoice,
`sales 999,999,999.99` against `purchases -51,981.00` gives a difference of
`1,000,051,980.99`, and the same invoice written positively gives `999,948,018.99`.

**Not a comparison bug.** The owner's decision: the comparison keeps `left −
right`; a source that records contra entries with a sign is a normalisation job in
its reader, so every source arrives with the same direction.

**What "fixed" means:** the reader that reads a signed contra column normalises it
to the direction the rest of the program uses, before the row reaches
`compare_sources`. Measured evidence for that reader: the same file read through it
produces a difference that cancels, not one that doubles.

**Status: open.** Debt, not started. No test pins it yet.

## DF-243 — `format_amount` crashed on a value nobody computed

**الرقم:** كان مسمّى `DF-21` قبل الفصل — الرقم ده اتغيّر لأن `DF-21` كان بيشاور على عيبين مختلفين في نفس الملف.
- الحالة: اتصلح — ٣٠ ديسمبر ٢٠٢٦ (الرفض عند الاستيراد)

`format_amount` used to raise `decimal.InvalidOperation` on `NaN`, `sNaN` and
`±Infinity`: `quantize` signals on an infinity and the sign comparison signals on a
NaN. One such cell took the whole screen down instead of showing that the value is
missing. Measured on `signed_amount`: `Decimal("NaN")`, `Decimal("sNaN")` and
`Decimal("-Infinity")` all raised.

**Fixed:** `format_amount` returns the dash (`DASH`, `—`) for any non-finite value
before it rounds or compares, and `signed_amount` returns the same dash instead of
asking a missing value for its sign. Tests:
`test_a_value_nobody_computed_is_a_dash_not_a_crash`,
`test_format_amount_shows_a_dash_for_a_value_nobody_computed`.

**Closed for `format_number` and `format_percent` in 3ج-ب.** Both printed `nan`/`inf`
into a numeric cell (`float(Decimal("sNaN"))` raised before any check), and both now
return `DASH` for any non-finite value. Tests:
`test_format_number_and_percent_show_a_dash_for_a_value_nobody_computed`.

**Still open:** the statement reader must refuse a file that carries `nan` or `inf`
in an amount column at import time, the way it refuses `1500,00`. Today such a value
can reach the screen, and the screen is the only thing that catches it.

**اتصلح (٣٠ ديسمبر ٢٠٢٦):** الرفض بقى عند **الاستيراد**. `_amount` في
`src/omni/readers/bank.py` بيبني `Decimal` و`Decimal("NaN")`/`Decimal("inf")` **بيعدّوا
من غير استثناء** في بايثون، فكان الرقم الغير منتهي بيدخل ويقعد NaN لحد خانة على الشاشة.
دلوقتي بيتأكد `value.is_finite()` ويرفض بكود جديد **`OMNI-RDR-054`** (نطاق الكشوف
050–059، و050–053 مستخدمين) — والرفض ده بيغطي التلات صيغ لأن OFX وMT940 وCAMT كلهم
بيمروا على `_amount`. ونفس الفتحة كانت في `fiscal/money.as_decimal` (نص و`Decimal`)
وبقت بترفض بـ`MoneyError`.

**القياس:** `NaN` · `nan` · `sNaN` · `inf` · `-Infinity` · `Infinity` كلهم بيترفضوا؛
وملف OFX كامل فيه `<TRNAMT>NaN` بيترفض عند الاستيراد بالكود `OMNI-RDR-054`.
الحارس: `tests/test_a_statement_refuses_a_non_finite_amount.py` (**١٢ passed**).
الضابط السالب: بطّل الحارسين → **٨ من ١٢ سقطوا**؛ رجّعتهم → ١٢/١٢. ومجموعة
القراءة والفلوس: **٧٦٠ passed, 5 skipped** (سكيبات ويندوز).
## DF-30 — قالبان بيفلتروا على عمود مش موجود في بيانات العينة

مهام الشخصيات (`omni.personas.tasks`، البند P17-20) بتفتح قالب الشخصية على عينة
بياناتها وتتأكد إن كل مرشح في القالب بيشاور على عمود موجود. النتيجة على
`85041fb`:

| القالب | الشخصية | المرشح | أعمدة العينة |
| --- | --- | --- | --- |
| `monthly-close` (مراجعة) | مراجع داخلي | `درجة المخاطرة` | الشهر، الحساب، المنطقة، المبلغ، المستند |
| المبيعات (sales-sample) | مدير مبيعات | `المنتج` | الشهر، المنطقة، الصنف، الكمية، السعر، الإيراد |

**الأثر:** داشبورد الشخصية المفتوح على عينته بيوري مرشح على عمود مش موجود،
فالمرشح مايقدرش يشتغل على البيانات اللي جوه البرنامج نفسه.

**اللي مش محسوم:** `المنتج` مقابل `الصنف` اسمين لنفس المعنى — التصحيح ممكن يكون
في القالب أو في العينة، والقرار لمحمد. `درجة المخاطرة` مالهاش عمود مقابل خالص،
فده ناقص بيانات مش خطأ تسمية.

**الحالة: مفتوح، مسجّل، مش متصلّح.** مهام الشخصيات بتفشل عليه بالاسم والرقم لحد
ما يتقرر، والتست `test_the_filter_mismatches_are_written_down` بيمنع السطر ده من
الاختفاء.

## DF-29 — One global numeral switch is a real constraint on the printed report
- الحالة: مفتوح — كان الإدخال ده بلا سطر حالة، فالسطر اتضاف (12 ديسمبر 2026)

`omni.format.numbers` keeps the program's numeral system in one module-level key,
`NUMERALS`, read by `to_numerals` and `number_text` and changed by `set_numerals`.
The default is `latin`, because that is what the reader sees on screen: Arabic-Indic
numerals read as dots and circles at footer size, and a five was read as a zero.

**The constraint:** an Arabic-Indic printed report cannot exist at the same moment as
a Latin screen. Printing it means flipping the key, and the screen flips with it.
`Money.format(digits=...)` does exactly that for the length of one call, which is safe
only because nothing else renders in that instant; a report that renders while a
screen is open needs the opposite.

**What "fixed" means:** a numeral system chosen per call, not one key for the whole
program: every formatter takes the system as an argument and the global key is gone.

**Status: open.** Decision: the default stays `latin` while the screen is the product.
No module may call `set_numerals` while it is being imported —
`test_no_module_turns_the_numeral_switch_when_it_is_imported` — and the first import of
the program is Latin — `test_the_numeral_switch_starts_latin`.
## DF-28 — A rename is finished only when a search finds every consumer
- الحالة: مفتوح — كان الإدخال ده بلا سطر حالة، فالسطر اتضاف (12 ديسمبر 2026)

Recorded with 3ج. `omni.readers.bank.read_statement` became `read_statement_file`, and
two consumers were updated: `omni/imports/statement.py` and `tests/test_bank.py`. Four
kept importing the old name — `tests/test_readers_fuzz.py`, `tests/fuzz/readers.py`,
`tests/fuzz/hostile.py` and `scripts/bench_readers.py` — and each one dies at import.
The fuzz harnesses live in files a single green test run never touches, so the patch
looked finished while the tree could not be collected.

**What "fixed" means:** the search comes before the edit, not after the failure:
`rg -n '<old name>' --type py` over `src/`, `tests/` and `scripts/`, and the list of
call sites goes in the commit message. A rename with consumers left behind is not a
smaller rename; it is a tree that does not import.

**Status: open in 3ج, closed by the repository's mechanical switch** (same function,
same signature, name only).


---
## DF-25 — Ten money formats are still glued together by hand in one screen
- الحالة: **اتصلح** — القياس في ٢٥ ديسمبر ٢٠٢٦: صفر موضع `:,.Nf` في
  `src/omni` (كان ١٠ في `month_end_screen.py`)، و`_PINNED_GROUPED_FORMAT = {}`
  في `tests/test_format_numbers.py` (التعليق نفسه بيسجّل إن الاستثناء اتشال في
  0.1.17)، و`pytest tests/test_format_numbers.py` → **32 passed**. الأعمدة في
  الشاشة بقت `kind="number"` وبتمر على الوحدة.
- ملاحظة أصلية (12 ديسمبر 2026): كان الإدخال ده بلا سطر حالة، فالسطر اتضاف

**Where:** `src/omni/ui/shell/month_end_screen.py`, ten lines building a string
with `f"{value:,.2f}"` (lines around 218 and 253, the `expected`, `booked`,
`actual` and `difference` fields of a finding).

**What it does:** every other surface writes a number through the one formatter
(`omni/format/numbers.py`), so the grouping, the decimal places and the numeral
system are decided in one place. These ten lines decide for themselves: they
group the thousands and fix two decimals whether or not the value needs them, and
they are the only reason `tests/test_format_numbers.py` still carries a pinned
list of files instead of an empty one.

**Found:** 2026-12-11, by that test, on the rebase of the design line onto
`8f858f5`. The file arrived with batch 1 and is not this patch's to change. — من الهيستوري القديم قبل إعادة تكوين الريبو ١١ ديسمبر — مش قابل للتحقق من الشجرة الحالية

**What "fixed" means:** the ten lines call the shared formatter (the same call the
grid's money column and the report use), and `_PINNED_GROUPED_FORMAT` in
`tests/test_format_numbers.py` shrinks to `{}` in the same commit.

**Status: open.** Recorded here so the pin is a decision, not a leftover.
---
## DF-26 — A duration writes its own two-decimal format instead of asking the unit
- الحالة: **اتصلح** — ٢٥ ديسمبر ٢٠٢٦ (`0.1.37`)
  `Shell._elapsed_text` بينادي `number_text(seconds, "number", places=2 if
  seconds < 10 else 1, grouped=False)` بدل `f"{seconds:.2f}"`. المخرَج زي ما
  هو بالحرف (`1.2345` → `1.23`، `12.34` → `12.3`)، فالفرق إن القرار بقى في
  الوحدة. الحارس `tests/test_ui_elapsed_uses_the_unit.py` (٣ تستات: القيمة
  والوحدة، «مش مقاس»، ومنع رجوع `:.2f` في السطر — `inspect.getsource`).
  الضابط السالب: رجّعت الـf-string → `assert 'number_text(' in source` سقط.
- **الباقي (مسجّل، مش منفّذ):** الفحص الشامل على `f"{…:.Nf}"` في الشجرة كلها
  مش ممكن النهارده — **٩٥ موضع** في `src/omni` بيستخدموه، وأغلبهم في مسارات
  أرقام داخلية مش على الشاشة. القرار: يتحوّل تدريجيًا مع كل شاشة تتلمس، مش
  بسكان واحد يفشل ٩٥ موضع.
- ملاحظة أصلية (12 ديسمبر 2026): كان الإدخال ده بلا سطر حالة، فالسطر اتضاف

**Where:** `src/omni/ui/shell/controller.py:1395` — `f"{seconds:.2f}"` /
`f"{seconds:.1f}"` for the timing line in the status bar.

**What it does:** the digits are Latin, so the numeral rule holds, and nothing on
screen is wrong today. What is wrong is the shape: this is the one number on a
screen that decides its own decimal places instead of asking
`omni/format/numbers.py`, which is what every other surface does. The next change
to how the program writes a number will not reach this line.

**Found:** 2026-12-11, in the number audit of the design patch. Left as it is by
decision: it is not a rule break, it is deferred tidying.

**What "fixed" means:** the line calls `number_text(seconds, "number", places=…)`,
and `tests/test_format_numbers.py`'s scan covers `f"{…:.2f}"` as well as the
grouped formats it already refuses.

**Status: open, deferred.** Recorded so the omission is a decision.
## DF-27 — Three number-formatting names exist in two or three modules each
- الحالة: اتصلح (٣١ ديسمبر ٢٠٢٦) — **التلات أزواج اتحلّوا، وكل واحد بمقاسه قبل أي تغيير.**
  **١) `fold_digits`:** النسختين (`extract/normalize` و`values/text`) بيدّوا نفس الناتج على ٨ حالات («١٢٣» · «۱۲۳» · «123» · «٤٥٦.٧٨» · «abc١٢٣xyz» · فاضي · «٠» · «۹۸۷») → النسخة المحلية اتشالت والاسم بقى مستورد من `values/text`، و`_DIGIT_MAP` اتشال معاها.
  **٢) `format_amount` (تلات موديولات):** قيسوا على نفس القيم فطلعوا **تلات شغلان مختلفة** — `cross_source` بيحط كود العملة (`1234.5 EGP`) · `extract` بيثبّت خانتين (`1234.50`) · `ui/components/numbers` بيجمّع الآلاف ويحفظ إشارة RTL (`1,234.50` · `‎-100.00`). والاتنين الأولانيين **مالهمش أي نداء** في الشجرة ولا في التستات (بحث على كل `src` و`tests`) → اتشالوا، والاسم فضل لواحد بس: خلية الفلوس في الواجهة. اللي بيستخدم `omni.ui.components.numbers.format_amount` ما اتغيّرش عنده حاجة.
  **٣) `format_number`:** الاتنين مش زي بعض — خانة الجدول `1,234.5` (بلا خانات من عندها) والرسم `1,234.50` (خانتين افتراضيًا) → نسخة الرسم اتسمّت **`chart_number`** وكل نداءاتها اتحدّثت (`viz/render.py` ٩ نداءات · `viz/export.py` · سجل `viz/entry.py` بقى `viz.shaping.chart_number` · تستات `test_viz_entry` و`test_viz_render` و`test_format_numbers`).
  **الدليل:** `tests/test_no_namesake_imports.py` ٤ خضرا و**مفيش سطر لـDF-27 في `SAME_NAME_ALLOWED`** · `ruff check` على `src/omni/viz` و`extract` و`cross_source` نضيف · **٢٢٧ passed** على الملفات المتأثرة (viz · format_numbers · no_arabic_digits_in_ui · ui_render_chain · extract_and_normalization_agree · cross_source_matching). **النفي:** رجّعت `format_number` في `shaping.py` + استيراده من `export.py` → `test_no_function_name_is_defined_in_two_modules_and_imported` **failed**؛ رجّعت → ٤ خضرا.
  **حد الحارس (مسجّل بصراحة):** التست بيمسك الاسم لما يكون **معرّف في موديولين ومستورد من الاتنين**؛ اسم متكرر محدش بيستورده من التاني مش بيتمسك. ده حد مقصود في التست، ومكتوب هنا كي ما حدش يقراه كإنه بيغطي كل تكرار.

`fold_digits` is defined in both `extract/normalize.py` and `values/text.py`,
`format_amount` in `analysis/cross_source/amounts.py`, `extract/normalize.py` and
`ui/components/numbers.py`, and `format_number` in `ui/components/numbers.py` and
`viz/shaping.py`. This is the same hazard as `arabic_digits`: a file that imports
one of these names gets whichever module the import line happens to name, and the
two do not always agree about digits, separators or sign.

**Why it is not fixed here:** this patch is about which digits the user sees. Each
of the three pairs is a separate change with its own callers and its own tests, and
renaming them under a digits patch would bury the rename in unrelated diff.

**What "fixed" means:** one name per job. The pairs that are the same job collapse
into one function; the pairs that are genuinely different get different names, the
way `arabic_digits` became `to_arabic_digits`. Until then they are listed by name in
`SAME_NAME_ALLOWED` in `tests/test_no_namesake_imports.py`, with this number as the
reason, so the test stays green while the work is open.

**Status: open.** Numbering: DF-25 and DF-26 arrive in the design patch on the same
base; this entry is written as 27 so the two patches do not collide.
## DF-244 — The fuzz harness sits outside CI, so a rename can break it silently

**الرقم:** كان مسمّى `DF-22` قبل الفصل — الرقم ده اتغيّر لأن `DF-22` كان بيشاور على عيبين مختلفين في نفس الملف.
- الحالة: اتصلح — 13 ديسمبر 2026 (الهارنس بيتجمع في الـCI: 46 حالة من 7,621)

The bounded CI test step runs with `--ignore=tests/fuzz`, so `tests/fuzz/readers.py`
and `tests/fuzz/hostile.py` are never imported there. Renaming
`omni.readers.bank.read_statement` to `read_statement_file` broke the import in
`tests/fuzz/readers.py` and nothing in CI said so; it was found by hand while a
separate test module hit the same import. The manual fuzz run would have failed at
import time, and the CI stayed green.

**Fixed now:** the harness imports the new name (the fuzz target key stays
`"read_statement"`, it names a target, not a function), and the import is checked
with `python -c "import tests.fuzz.readers, tests.fuzz.hostile"`.

**Still open:** nothing imports the harness in CI, so the next rename can rot it
again. The gate that would catch it is one line in the test step (an import of both
modules, or a collected smoke test), and it is not there yet.

**الحالة: اتصلح — 13 ديسمبر 2026 (`cdca051`).** الفرض اللي في الإدخال (إن خطوة
التست بتشتغل بـ`--ignore=tests/fuzz`) مبقاش صح: `ci.yml` بيشغّل `pytest -q` على
الشجرة كلها، و`pyproject.toml` فيه `testpaths = ["tests"]` من غير أي `--ignore`،
وسويت ويندوز بيستثني ٨ ملفات واجهة بس. القياس على الـhead:
`pytest --collect-only -q` = **7,621 تست** منها **46** من
`tests/fuzz/test_seed_reaches_success.py` — يعني الهارنس بيتجمع وبيتنفّذ في الـCI،
وإعادة تسمية القارئ بتفشل عند الـimport هناك.
## DF-245 — Three fuzz targets measured the refusal path only

**الرقم:** كان مسمّى `DF-30` قبل الفصل — الرقم ده اتغيّر لأن `DF-30` كان بيشاور على عيبين مختلفين في نفس الملف.
- الحالة: اتصلح — 13 ديسمبر 2026 (فحص مسار النجاح موجود ومتنفّذ: 46 حالة)

`tests/fuzz/hostile.py`'s `OFX_TEXT` seed was a document the reader refuses
(`OMNI-RDR-055`: the OFX document has no statement transactions), so the
`read_ofx`, `read_statement` and `read_statement_file` targets never reached a
parsed statement: every case they ran measured the refusal, and a green fuzz run
said nothing about reading. Measured: `read_ofx` and `read_statement` both refused
the seed, while `detect_statement_format` answered `ofx`.

**Fixed:** the seed is a document the reader parses (`Statement(fmt='ofx',
account='1234567890', currency='EGP')`), `read_statement_table` has a target of its
own, and a second seed (`statement_rows`) keeps a two-transaction statement with a
known shape (two rows, nine columns) so the row path has its own case.

**Still open:** nothing checks that a target reaches the success path. A seed that
the reader refuses looks exactly like a passing target, so the next bad seed can
hide the same way.

**الحالة: اتصلح — 13 ديسمبر 2026 (`cdca051`).** الفحص المطلوب موجود ومتنفّذ في الـCI:
`tests/fuzz/test_seed_reaches_success.py` — **46 حالة** (هدف × بذرة) بتتأكد إن البذرة
السليمة بتوصل لمسار النجاح فعلًا، وبتشيل الاستثناءات المكتوبة لما البيئة تتغيّر
(مثال: استثناء OCR بيتشال لو `ara` مسطّبة)، وفيها تست إن مفيش استثناء قديم سايب.
القياس: `pytest tests/fuzz/test_seed_reaches_success.py` → **46 passed in 1.64s**،
والتجميع الكامل بيضمهم (7,621 تست).
## DF-31 — `startswith("-")` on a string that carries a direction mark
- الحالة: اتصلح — ٢٩ ديسمبر ٢٠٢٦. سطر الحالة ده كان غلط: اتضاف آليًا في ١٢ ديسمبر على إدخال جسمه بيقول **Status: fixed**، فالبند فضل بيتعدّ مفتوح سنة كاملة بعد ما اتصلح.

Once a negative amount is written with `\u200e` before the sign (LEFT-TO-RIGHT
MARK, so the minus stays on the reading-left in an RTL cell), `text.startswith("-")`
is false for it. `reporting/numbers.py` used exactly that test to turn a negative
into brackets, so the printed report wrote `\u200e-1,250.00` where the accounting
column asked for `(1,250.00)`. Measured in `test_reporting_export_defects.py`.

**Fixed:** the check skips the mark first (`reporting/numbers.py`,
`ui/components/numbers.py`), and the shim keeps the mark outside the brackets:
`(1,250.00)`, not `(\u200e-1,250.00)`.

**Rule for the next reader:** any sign check on formatted text has to strip
`\u200e`/`\u200f` before it looks at the first character. Swept the tree: the
remaining `startswith("-")` sites (`ingest/locale.py`, `connectors/erp.py`,
`connectors/dbapi.py`, `ui/components/data_table.py`) run on raw input or on text
that carries no mark yet, so they are correct today.

**Status: fixed.** Tests: `test_reporting_export_defects.py`,
`test_format_numbers.py`.
## DF-32 — two tests disagree about how a percentage rounds
- الحالة: اتصلح — ٢٩ ديسمبر ٢٠٢٦. سطر الحالة ده كان غلط: اتضاف آليًا في ١٢ ديسمبر على إدخال جسمه بيقول **Status: fixed**، فالبند فضل بيتعدّ مفتوح سنة كاملة بعد ما اتصلح.

`format_percent(0.25)` has two answers in this tree, and both are written down
as rules:

- `tests/test_format_numbers.py::test_the_delta_line_drops_the_sign_because_the_arrow_carries_it`
  asserts `"0.3%"`, and `test_a_negative_percentage_stays_negative_in_the_rule`
  asserts `12.25% -> "12.3%"`. `test_ui_render_chain.py::test_a_half_cent_is_rounded_up_to_the_cent_it_prints`
  asserts `0.005 -> "0.01"`.
- `tests/test_ui_render_chain.py::test_format_number_and_percent_show_a_dash_for_a_value_nobody_computed`
  asserts `format_percent(0.25) == "0.2%"`.

The code rounds with `ROUND_HALF_UP` in one place (`format/numbers.py`,
`_rounded`), so the second test fails and has been failing on `main` since
before `d900f65`; it only stayed hidden because the assertion above it failed — من الهيستوري القديم قبل إعادة تكوين الريبو ١١ ديسمبر — مش قابل للتحقق من الشجرة الحالية
first. The rounding is not "the `Decimal` default": it is explicit.

Measured with `ROUND_HALF_EVEN` instead, six values, four kinds:

| value | number | money | percent (1 place) |
| --- | --- | --- | --- |
| `0.25` | same | same | `0.3%` -> `0.2%` |
| `0.35` | same | same | same |
| `1.005` | `1.01` -> `1` | `1.01` -> `1.00` | same |
| `2.675` | same | same | same |
| `-0.25` | same | same | `-0.3%` -> `-0.2%` |
| `125000.5` | same | same | same |

**Status: closed (2026-12-11).** The rule is `ROUND_HALF_UP`, everywhere, and it
stays: half a piastre rounds up, which is what the invoices and the office's Odoo
do, and a second rounding mode would put the same amount one piastre away from
Odoo. One mode in the program beats a theoretically tidier one.

The odd test was the one in `test_ui_render_chain.py`: it asserted `0.2%`
(`HALF_EVEN`) and was written without seeing the money rule. It now asserts
`0.3%`, and `test_format_numbers.py::test_the_display_rule_rounds_half_up_and_nothing_else`
guards the mode in the source itself, so the next reader measures before arguing.
## DF-33 — the changed-file CI gates only cover the last commit
- الحالة: اتصلح — ٢٩ ديسمبر ٢٠٢٦. سطر الحالة ده كان غلط: اتضاف آليًا في ١٢ ديسمبر على إدخال جسمه بيقول **Status: fixed**، فالبند فضل بيتعدّ مفتوح سنة كاملة بعد ما اتصلح.

`pr-checks.yml` computes its file list with
`git diff --name-only "$BASE" HEAD`, where `BASE` is the pull request's base sha
or `'HEAD~1'`. On `workflow_dispatch` there is no pull request, so `BASE` is
always `HEAD~1`: the format check and the type check see only the last commit's
files. A push of two commits leaves the first commit's Python files unchecked by
both gates, and the run still comes back green.

**Fixed (2026-12-11):** the base is now a computed step
(`.github/workflows/pr-checks.yml`, "Base commit for the changed-files gates"),
in this order: the dispatch input `base`; the pull request's base sha; the merge
base with `origin/main`; the commit of the last successful run of this workflow
(`gh run list`, which is why the job now asks for `actions: read`); and only then
`HEAD~1`. The step prints the base and the commits under check, so a run that
checks nothing says so instead of looking green.

**Status: fixed.** Pushing one commit per run is still tidier, but it is no longer
what makes the gate cover the change.
## DF-34 — a number column shows ragged decimals (open question, not a defect)
- الحالة: مفتوح — كان الإدخال ده بلا سطر حالة، فالسطر اتضاف (12 ديسمبر 2026)

Now that a number is written with its own decimals, a column of them reads
`0.31` / `0.5` / `1.25`: the same column, three widths. That is the rule working
as decided, not a bug — the alternative (pad every cell to the column's widest
value) is a *column* rule, not a number rule, and it would print a zero the
value does not have.

**Status: open question for the owner.** Recorded so it is not "fixed" by
accident: padding belongs to the table renderer, and only if a person asks for
it. Money columns are unaffected; they are always two places.
## DF-35 — two UI tests fail per run, and the worker crashed first
- الحالة: مقفول — **محلي بس، ومش عيب منتج** (٣٠ ديسمبر ٢٠٢٦). الحكم على المنصة اللي بنسلّم عليها اتقاس تاني على الشجرة الحالية: رن التسليم `52698689604` على `windows-2022` خلّص السويت الكاملة **`8679 passed, 87 skipped, 3 xfailed`** بصفر فشل وصفر `node down`. الفشل المتقطّع بيفضل على مكنة التطوير دي (٢ جيجا، offscreen، `-n auto`) وبيتنقّل بين تستات مختلفة بنفس البصمة، فبيتبع المكنة مش الكود. **اللي لسه مش معروف:** إيه اللي بيقتل الـworker محليًا (segfault في تست واجهة، ولا ضغط ذاكرة مع `-n auto`). **اللي مش متحقّق:** لابتوب ٢ جيجا ويندوز — مش متقاس.

On this machine, the CI's own suite command
(`pytest -q -n auto -m "not slow and not benchmark" --ignore=tests/fuzz`) ends
with two failures, and each run a **different** pair:

- run on `cb31834`: 8 failed, 5852 passed. Failures included — من الهيستوري القديم قبل إعادة تكوين الريبو ١١ ديسمبر — مش قابل للتحقق من الشجرة الحالية
  `test_ui_b_theme.py::test_the_window_still_holds_its_parts_after_two_switches`.
- run on `b243f0b`: 2 failed, 5858 passed. Failures were — من الهيستوري القديم قبل إعادة تكوين الريبو ١١ ديسمبر — مش قابل للتحقق من الشجرة الحالية
  `test_template_cards.py::test_a_card_that_drew_another_shape_says_so_on_hover`
  and `test_ui_b_theme.py::test_the_dark_window_has_no_light_panel`.

Each failure is preceded by `[gw0]/[gw1] node down: Not properly terminated`, and
there are exactly two of those lines per run. The same tests pass when run alone
(`2 passed in 4.36s`), and the whole file set passes serially (`33 passed`).
Two different commits, two different failing tests, same crash signature: the
failure follows the worker, not the code.

**The same command on GitHub Actions (`run 48724969631`, commit `2430d3f`): (مصدره اتلاشى في إعادة تكوين الريبو ١١ ديسمبر) — من الهيستوري القديم قبل إعادة تكوين الريبو ١١ ديسمبر — مش قابل للتحقق من الشجرة الحالية
`5843 passed, 54 skipped, 1 xfailed` in 7:46, every step green, and not one
`node down` line in the log.** So the crash follows this machine, not the code:
GitHub's runner ran the same suite with the same `-n auto` and no worker died.
The skip difference (54 there, 37 here) is the Arabic tesseract data, which the
runner installs and this machine does not.

**Status: open, local only.** The gate is trustworthy on CI and unreliable on
this machine. The next step is still to find what kills the offscreen worker
here (segfault in one UI test, or memory pressure with `-n auto`), but no code
change is owed for it, and a red local suite with a `node down` line should be
read as this defect, not as a failing build.
## DF-36 — the golden tolerance accepts a chart that changed a third of its pixels
- الحالة: مفتوح — كان الإدخال ده بلا سطر حالة، فالسطر اتضاف (12 ديسمبر 2026)

`tests/test_viz_golden_images.py::test_a_mark_matches_its_golden_image` بيقارن
متوسط الفرق المطلق للبكسل، وسقفه `GOLDEN_TOLERANCE = 2.0` من ٢٥٥.

**المقاس:** الصور التسعة اتغيّرت في `fa15112` (مساحة رسم أكبر + تسميات)، والفرق
المقيس بعد توحيد الحجم بين **4.95** و**34.16**، ونسبة البكسلات المتفاوتة بين
**4.28٪** و**37.15٪**. التست عدّى على الرسم الجديد لأنه بيقارن الصورة بالنسخة
الملتزمة الجديدة، **لكنه كان هيقبل رسم بيختلف في تلت الصورة** لو الحجمين متساويين.

وفي نفس الدفعة اتكسرت تسميات محورين: `calendar_heatmap` بقى بيحط «٠..٦» مكان
أسماء الأيام، و`bullet` بقى بيحط «٠..٣» مكان أسماء البنود — بسبب
`_value_axis_numbers` اللي كانت بتحط formatter أرقام على أي محور مش محور X.
البوابة اللي لقطتها هي `check_baseline.py` (بصمة sha256)، مش تست الرسم.

**البصمة اتحدّثت:** 11 December 2026، على رندر v021 + إصلاح تسميات
المحاور (`_axis_carries_words`) + هامش radar + تسميات sunburst بره القرص.

**الحل المقترح (مسجّل، مش منفّذ):** التست يقارن **بالبصمة** زي `check_baseline.py`
(صارم)، ويسيب التفاوت لحالة واحدة بس — الصور اللي فيها رسم مولّد مش قابل
للتثبيت بايت-ببايت. **القرار مفتوح.**
## DF-37 — the arrow in a chart label points against the Arabic reading direction
- الحالة: اتصلح — ٣٠ ديسمبر ٢٠٢٦ (السهم على الكانفس اتقاس)

The hierarchy column carries ``الإيرادات→الخدمات``, and the label draws it as it
came. In an RTL paragraph the first word lands on the right, so the reader meets
«الإيرادات» first and then an arrow that points **right**, back the way they
came, before «الخدمات». Measured on the rendered image: the arrow glyph is
U+2192 (RIGHTWARDS ARROW), which the bidi algorithm does not mirror, so the
picture says «الخدمات ← الإيرادات» while the data says the opposite.

The same string form feeds the edge marks (`source→target` in `_edges`), so a
sankey or a network label carries the same reversal.

**اتصلح — اتقاس على الكانفس نفسه (٣٠ ديسمبر ٢٠٢٦، 0.1.54):**
`shaping._arrow_for` بيقلب `→` (U+2192) لـ`←` (U+2190) لما النص فيه عربي، وكل
تسمية بتترسم بتمر على `shape()` (`marks_extra.py:168,388,488,508,842,901,970`).
القياس: رسمة شجرة ومخطط شمسي حقيقيين ببيانات فيها «الإيرادات→الخدمات» —
اتقبض على النص اللي وصل للكانفس بـspy على `Axes.text`، فطلع
**«الإيرادات←الخدمات»** (شمال) والتلات تسميات كلها شمال، **صفر سهم يمين**.
والتسمية اللاتينية لسه يمين (`Revenue→Services`).
الحارس القديم كان بيقيس الدالة والنصوص في الكود بس؛ ضفت
`tests/test_df37_drawn_arrow.py` (٢ تستات: شجرة ومخطط شمسي، بيقروا اللي اترسم
فعلًا). الضابط السالب: `_arrow_for` بلا قلب → **٢ من ٢ سقطوا**؛ رجعته → ٧/٧.

**ملاحظة:** `source→target` اللي بيرجع في `values` من رسمة السانكي/الشبكة نص
بيانات مش تسمية مرسومة (السانكي بيرسم أسماء العُقد بس) — فمش محتاج قلب.
## DF-38 — a figure narrower than the cell still has nowhere to go
- الحالة: مفتوح — كان الإدخال ده بلا سطر حالة، فالسطر اتضاف (12 ديسمبر 2026)

`fitted_words` now keeps a figure whole or drops it, never a part of it, and it
carries the figure to the end of the line when the cut would fall before it.
Measured: at 100px the note draws «قيد … 5,000.00» and at 80px «… 5,000.00».

Below the width the figure needs on its own, the figure is dropped: at 60px the
note draws «قيد من …». Nothing wrong is shown, but the amount the reviewer came
to read is not on the screen. The row cannot show it either, because a row has a
fixed height and the delegate draws one line.

**Status: closed by decision (1 January 2027) — the part that was worth doing is
done, and the rest is refused with a reason.** When the figure fits the cell on its
own but the words around it do not, the cell now shows the figure alone instead of
dropping it: measured with the app font (pitch 8) on «قيد غير مرحّل بمبلغ 5,000.00»,
the note draws «5,000.00» at 80, 70 and 64 px, where before it drew «قيد غير مرحّ…».
Below 64 px (the figure's own width) the old behaviour stands, because a cut figure
reads as a different amount.

**The second line is rejected by the owner's decision (1 January 2027):** «السطر
التاني: متعملهوش. ارتفاع صف متغيّر بيغيّر شكل كل الجداول وبيحرّك كل اللقطات
الذهبية — مقابل مكسب صغير». The amount now shows on its own wherever it fits, and
the row height stays one number for every table.

Tests: `tests/test_a_narrow_note_still_shows_the_figure.py` (the figure alone at its
own width; the old cut-words behaviour below it). Negative control: removing the
fallback fails the first test.
## DF-39 — the hexagons are stretched, so a point can miss its nearest cell
- الحالة: اتصلح — ٣٠ ديسمبر ٢٠٢٦ (0.1.54): الشكل والمسافة اتقاسوا، والصورتين قبل/بعد اتراجعوا بالعين.

`bin2d(grid="hex")` rounds in axial coordinates whose two axes carry different
steps: `stepx = spanx / binsx` and `stepy = spany / binsy`. Unless the two spans
divide by the same ratio, the "hexagon" is stretched and the cube round picks the
cell that is nearest in the stretched metric, not on the screen.

Measured on 4000 uniform points in a 100 × 100 plane, a 40 × 30 grid: 1206 cells,
every point binned, the worst point sits 2.79 from its cell centre where a regular
hexagon of that size covers 1.9, and 44 of the 1206 centres fall outside the
plane (the boundary cells, which is expected).

**Status: fixed (30 December 2026, 0.1.53 tree).** The step is now derived from
the hexagon instead of from the bin box: `R = min(spanx/(binsx·√3), spany/(binsy·1.5))`,
`stepx = √3·R`, `stepy = 1.5·R`. Measured on the entry's own case (4000 uniform
points, 100 × 100 plane, 40 × 30 grid): **worst distance 2.787 → 1.430**, against
a regular hexagon's covering radius of 1.443; cells 1206 → 1675, every point
binned, none dropped.

The centre formula carried a second bug of the same family: it added half a cell
in both directions (`q + r/2 + 0.5`, `r + 0.5`) while the cube round worked on
`(q + r/2, r)`, so the rounding picked a cell that was not the nearest one even
after the step was regular — measured 2.738 with the offsets in place. Removing
them is what takes it to 1.430.

Guard: `tests/test_hexbin_cells_are_regular.py` (5 tests: worst distance ≤ R on a
square and a wide plane · the two steps keep the √3 : 1.5 ratio · the grid ends
short instead of stretching).

**اللي محمد بيشوفه من ده: صفر.** `grid="hex"` مالهاش مستدعي في الواجهة ولا في
رسّام التقارير: `crossfilter.binned()` (`src/omni/viz/crossfilter.py:123`) والمسار
اللي بيرسم النقط الكتير (`src/omni/viz/render.py:498`) بيمروا على `grid="rect"`
الافتراضي، ومفيش ولا `grid="hex"` في `src/omni/ui` ولا في `render.py`. يعني
الإصلاح ده صح ومحروس، بس **مفيش شاشة بتعرضه** لحد ما هيستوجرام هيكس يتحط على
شاشة — ساعتها بس هيوصل لمحمد. (الصورتين اللي اتقفل بيهم البند مرسومين من مخرج
`bin2d` نفسه بسكربت، مش سكرين شوت من البرنامج.) Negative control: with the old steps restored,
**5 of 5 fail**. The viz/aggregate selection is **338 passed, 2 skipped** (both
environment skips that predate this change). The centre formula itself is fixed: before
it displaced the centre by `0.5 * q * stepy`, up to 55 units in a 100-unit plane,
which drew the hexagons outside their own data (DF measured, now 2.79).
## DF-40 — the money font has no tabular figures, so digit widths differ
- الحالة: اتصلح — ٢٩ ديسمبر ٢٠٢٦. سطر الحالة ده كان غلط: اتضاف آليًا في ١٢ ديسمبر على إدخال جسمه بيقول **Status: fixed**، فالبند فضل بيتعدّ مفتوح سنة كاملة بعد ما اتصلح.

The grid paints numbers with the app font at `font_size("base")` and asks for the
`tnum` feature (`CellDelegate._paint_words`). The app font is Tajawal, which has
no tabular figures: measured at pixel size 11 on Linux, the ten digits advance
6.062, 4.109, 5.266, 5.453, 6.078, 5.656, 5.750, 4.641, 5.891, 5.750 — six
distinct widths, and setting `tnum` does not change any of them.

Alignment in the money column therefore comes from right-alignment plus the
whole-pixel cell rect, not from equal digit widths: `test_ui_grid_pinned_total`
checks that every number in a column ends on the same pixel, which holds for
right-aligned text in an integral rect.

**Status: fixed.** A number cell is drawn one character per cell, every cell the
width of the widest digit in the font rounded up to a whole pixel
(`digit_pitch`), starting at a whole pixel and right-aligned by cells
(`draw_at_pitch`). The fractional tail is the last three cells in every figure,
so the decimal point sits at `right - 3 * pitch` no matter how long the integer
part is. `fitted_words` takes the same measure, so a figure is elided by the
width it is drawn with, and the total row draws its figure the same way.

`test_the_decimal_tail_is_the_same_pixels_in_every_row` renders
`505,000.00 · 5,005.00 · -51,981.00 · 1.00` in one column and requires the ink of
the last three cells to be the same pixels in every row. On Linux the four rows
now end at one pixel; before this the right edge moved by a pixel per row
(853/854 on Windows).
## DF-41 — the Windows suite job spends its whole timeout outside pytest
- الحالة: مفتوح — كان الإدخال ده بلا سطر حالة، فالسطر اتضاف (12 ديسمبر 2026)

`windows.yml` gives the "Suite on Windows" job `timeout-minutes: 90`. The pytest
step itself finishes in 17–19 minutes (`6878 passed, 65 skipped, 1 xfailed, 12
failed in 1025.65s` in run `48816937715`, `12 failed, 6781 passed … in 1159.77s`
in run `48774537126`). The job then sits until the timeout fires, and the run is
reported `cancelled` even though the suite finished: in both runs the last log
line before the timeout is `##[error]The operation was canceled.` inside
`Cleaning up orphan processes`.

So roughly seventy minutes of runner time per run go to setup and cleanup, and
every full Windows run ends as "cancelled" instead of green or red. The suite's
own summary is still in the log, so the result is readable — but the check on the
run is not.

**Status: open — applied in the file, not yet verified.** The suite job now
carries `timeout-minutes: 150` and its pytest step has its own
`timeout-minutes: 45`, which is what this entry proposed; the comment beside them
in `windows.yml` says the job cap exists so `Cleaning up orphan processes`
finishes inside the job instead of turning a finished suite into a cancelled run.
And the suite itself moved off Windows: `79bb88b2` (13 December) put the suite and
the UI files on `ubuntu-latest` and left Windows with the exe and the installer.
The symptom this entry records was a Windows job hanging after its pytest step;
that job no longer exists. Run `52779126953` (30 December) failed the Linux suite
in 2.7 minutes on import errors before pytest could reach its end, so the
original symptom is still unmeasured on the current tree.
## DF-42 — the plugin isolation tests cannot pass on Windows, measured
- الحالة: مفتوح — كان الإدخال ده بلا سطر حالة، فالسطر اتضاف (12 ديسمبر 2026)

`tests/test_plugin_isolation.py` asserts that the sandbox enforces five POSIX
limits (`address-space`, `cpu-time`, `file-size`, `open-files`,
`child-processes`). On Windows the sandbox reports two
(`address-space`, `child-processes`) and the quota test fails with
`OSError: [WinError 1816] Not enough quota is available to process this command`,
so four tests fail there:

- `test_the_declared_limits_are_the_ones_the_platform_enforces`
- `test_a_plugin_cannot_write_a_file_past_the_ceiling`
- `test_a_result_says_which_limits_were_in_force`
- `test_a_process_the_plugin_starts_cannot_see_the_hosts_token`

Measured on Linux, the same file alone: `13 passed in 6.00s`. Measured on
Windows (run `48816937715`): the assertion diff is
`('address-space', 'child-processes')` against the five POSIX names, so the
sandbox is not reporting the limits the tests require on that platform.

**Status: open.** This is a platform capability gap in the sandbox, not a test
flake: Windows job objects do not expose `cpu-time`, `file-size` or `open-files`
the way the POSIX path does. Either the sandbox grows a Windows equivalent for
those three, or the tests state which limits the platform can enforce and skip
the rest with the reason. Not decided in this run.
## DF-43 — the product's own archives carry the platform's name in their header
- الحالة: اتصلح — ٣٠ ديسمبر ٢٠٢٦. الكاتبان بيثبّتوا `create_system = 0` على كل entry: `src/omni/storage/xlsx_direct.py` (بما فيها الورقة اللي بتتكتب بـ`archive.open` مش `writestr` — ودي اللي كانت بترجّع 3) و`src/omni/commercial/support.py` (اللوجات + الملخص + المانيفست). الحارس: `tests/test_zip_entries_do_not_depend_on_the_platform.py` — `2 passed`، والضابط السالب على كاش نضيف: شلت `_entry` من `archive.open` → `test_an_exported_workbook_pins_the_platform_byte` سقط؛ رجّعته → `2 passed`. ومعاها `14 passed` للملفات المجاورة (support · df79 · xlsx styles).

`zipfile.ZipInfo` takes "version made by" from the platform that wrote it: 0 on
Windows, 3 elsewhere. The corpus generator now pins it, so the committed bytes
and their recorded SHA-256 are the same on both systems.

Two writers in the product build their entries the same way and are not pinned:
`src/omni/storage/xlsx_direct.py` (a workbook the user exports) and
`src/omni/commercial/support.py` (the support bundle the user sends). Measured on
one corpus workbook: the same content written with `create_system = 0` instead of
3 differs in 9 bytes out of 4965, all inside the zip's central directory, with
every member byte-identical and the file the same size.

**Status: open, no user-visible effect measured.** No number, cell or row changes;
`ExportResult` records path, rows, sheets, bytes and seconds and no digest, so
nothing the user reads depends on those nine bytes. Recorded because it is the
same class as the Windows test failure, and it becomes a real defect the day an
export digest is shown or compared.

**محاولة ٣٠ ديسمبر ٢٠٢٦ — اتلغت، والسبب مفتوح.** كتبت `_entry(name)` في الكاتبين:
`zipfile.ZipInfo(name, time.localtime()[:6])` ثم `info.create_system = 0` ثم
`compress_type = DEFLATED`، واستخدمتها في كل `writestr` وفي `archive.open` بتاع ورقة
الإكسل. **النتيجة العملية: الملف المصدَّر فضل `{0, 3}`** (ورقة `xl/worksheets/sheet1.xml`
فضلت 3)، و`support._entry('x').create_system` رجّع **3** في نفس اللحظة اللي الكود فيه
`= 0`، بينما نفس السطرين في `python -c` بره المشروع بيرجّع **0**.

**السبب اتلقى بعدها: `__pycache__` بايت، مش الكود.** الضابط السالب بتاعي كتب `= 3` ورجّع
`= 0` في نفس الثانية وبنفس الطول بالبايت، وCPython بيخزّن الـ`.pyc` بمفتاح (mtime, size) —
فالنسخة اللي فيها `3` فضلت «صالحة» والاستيراد التالي قرأها. أثبتّها بتجربة معزولة: موديول
فيه `X = 0`، يتكتب `X = 3` (نفس الطول، نفس الثانية) ثم `X = 0`، والقراءة بتفضل ترجّع القيمة
القديمة لحد ما `__pycache__` يتمسح. يعني التثبيت غالبًا شغال، واللي سقط كان القياس.

**الشجرة رجعت لـ`ab6b314` والمحاولة اتشالت بالكامل**، فمفيش نص-إصلاح متروك. اللي بعده:
أعد التعديلين، **امسح `__pycache__` بعد كل كتابة**، وتأكد إن `archive.open` بتاع ورقة الإكسل
بياخد `_entry` كمان (ده اللي كان بيرجّع 3 بجد)، وبعدها الضابط السالب على نسخة نظيفة.
## DF-44 — the PDF button is deferred by a written decision, not missing by accident
- الحالة: مفتوح — كان الإدخال ده بلا سطر حالة، فالسطر اتضاف (12 ديسمبر 2026)

زرار PDF متأجل بقرار مكتوب في `src/omni/ui/shell/controller.py:786` لأنه بيحتاج
LibreOffice على جهاز المستخدم. الحل: الزرار يظهر بس لو `shutil.which("soffice")`
موجود، ومعاه سطر بيقول إيه المتاح.

**What the tree does today.** The report export offers Word and HTML and nothing
else: the save dialog's filter is `"وورد (*.docx);;HTML (*.html)"`
(`src/omni/branding/strings/ar.json:193`), and any other suffix is rewritten to
`.docx` (`controller.py:813`). The writer already understands `.pdf`:
`reporting/table_report.py:483` sends it to `to_pdf`, which is covered by three
tests in `tests/test_reporting_export.py` (one of them skips when `soffice` is
absent). So the gap is one screen of wiring, not an engine.

**Why it was left out, in the words of the code that left it out** (`controller.py:786`):
«PDF مش هنا بقصد: بيحتاج LibreOffice متسطّب على الجهاز، وده مش مقيس على ويندوز،
ومحمد مش هيشوف زرار بيفشل عنده.»

**What happens on a machine without a converter, measured.** `to_pdf` asks
`shutil.which("soffice")`; when it is missing it raises
`ReportError(... is not installed; PDF export has no converter)` — pinned by
`test_pdf_refuses_without_a_converter`, which stubs `which`. The screen's
`export_report` catches it and shows a red notice, so a button added without a
capability check is exactly the button that decision was protecting the reader
from.

**Costs, measured 2026-12-11:**

| option | cost |
| --- | --- |
| show the button only when `soffice` exists | **0 MB** |
| ship LibreOffice | **323 MB** installed on this machine (`du -sh /usr/lib/libreoffice`) |
| a pure-Python PDF writer | reportlab 1.9 MB + arabic-reshaper 0.0 MB + python-bidi 0.5 MB = **2.4 MB**, with Arabic shaping and bidi becoming our work |

**Status: open by decision.** The chosen fix is the first row: the button appears
when the converter is there, and a line beside it says what is available when it
is not. It ships with the Plotly drawing work, so the interface changes once.

# العيوب المفتوحة
## دفعة مراجعة 15 عدسة — 12 ديسمبر 2026 (DF-60 … DF-212)

153 بند وصلوا من 14 عدسة مراجعة، كلهم مقاسين على `d1f656f`. الترقيم من `DF-60` متسلسل،
ومفتاح العدسة والبند الأصلي في عنوان كل واحد (`DF-nn [المفتاح · العدسة]`)، فالتتبع
ممكن من العنوان من غير جدول.

| العدسة | البنود | المدى |
| --- | --- | --- |
| الأمان | 6 | DF-60 … DF-65 |
| الحسابات | 5 | DF-66 … DF-70 |
| الضرائب والالتزام | 8 | DF-71 … DF-78 |
| الاختبارات | 11 | DF-79 … DF-89 |
| الأداء | 10 | DF-90 … DF-99 |
| التبعيات والتراخيص | 9 | DF-100 … DF-108 |
| البناء والتغليف | 8 | DF-109 … DF-116 |
| السجل | 8 | DF-117 … DF-124 |
| التقارير والتصدير | 14 | DF-125 … DF-138 |
| الاستيراد والمدخلات | 17 | DF-139 … DF-155 |
| الواجهة | 6 | DF-156 … DF-161 |
| التوصيل | 8 | DF-162 … DF-169 |
| التوثيق وإعادة البناء | 16 | DF-170 … DF-185 |
| العربي | 27 | DF-186 … DF-212 |

**الأرقام دي محسوبة من الملف نفسه، مش مكتوبة من الذاكرة.** الحساب في
`scripts/count_open_defects.py`، والقاعدة: البند اللي عنوانه بادئته كود عيب
(`DF-…` أو `XSRC-…`) هو اللي بيتعدّ، وأول سطر `الحالة:` أو `Status:` بعده هو
حالته — فيه `اتصلح`/`مقفول`/`fixed`/`closed` يبقى مقفول، وفيه
`جزئي`/`partly`/`partial` يبقى **مفتوح** (الجزئي لسه محتاج شغل)، وفيه
`مفتوح`/`open` يبقى مفتوح، واللي مالوش كلمة من دول يبقى بلا حالة.

العناوين اللي مش عيوب (قرارات `DEC-`، `ACC-`، جدول Gate numbers، جولات المراجعة)
مش داخلة في العدّ: عدّها كان بيطلّع 238 والملف فيه 232 عيب.

العدّ (مولّد بـ`scripts/count_open_defects.py`): **303 إدخال** — **226 مقفول**، **75 مفتوح**، **2** بلا حالة (DF-292، DF-247). ومن الـ75 مفتوح، **7** جزئي: DF-82 · DF-117 · DF-120 · DF-164 · DF-183 · DF-256 · DF-257.

الأرقام القديمة في الفقرة دي (24 مصلّح · 144 مفتوح · 70 بلا حالة) كانت مكتوبة بإيد
وبتخالف الملف نفسه — 87 مقفول مش 24 — فاتشالت. `tests/test_open_defects_count_is_true.py`
بيشغّل نفس الحساب ويقارنه بالفقرة، فأي إدخال جديد أو قفل جديد بيخلّي الفقرة تتحدّث
في نفس الكوميت أو التست بيفشل.

الأرقام القديمة في الفقرة دي (9 مصلّح · 2 جزئي · «الباقي 142») كانت مكتوبة بإيد وبتخالف
الملف نفسه، فاتشالت.

## DF-60 [S1 · الأمان] [مانع] — اسم عمود من الملف لسه بيتحط في SQL على مسار ض.ق.م
- الموضع: `src/omni/ui/shell/assurance_screen.py:819-826` (head d1f656f): `period` في الفرعين (819-822) و`SUM("{source.vat_column}")` و`FROM "{source.view}"` (825-826) بين حرفي تنصيص من غير مضاعفة. نفس الصنف في `table_report.py` و`vat_sources.py:160` اتصلح في d1f656f بـ`quote_name`؛ السطور دي فاتت.
- القياس: DuckDB 1.5.6، جملة مبنية بنفس شكل 819-826 على جدول فيه عمود `ضريبة` رقمي وعمود `فترة` نصي، و`vat_column` = `ضريبة") , (SELECT string_agg(content,'') FROM read_text('/tmp/sqlt/secret.txt')) AS leak, sum("ضريبة` → النتيجة رجّعت `ok\n` (محتوى الملف) كعمود في الصفوف.
- الأثر على محمد: ملف من عميل فيه عمود ضريبة اسمه فيه `"` يخلي البرنامج ينفّذ SQL من الاسم: يقرا أي ملف على جهازه ويطلّعه في التقرير، أو يكتب/يستبدل ملفات — من غير أي رسالة خطأ.
- **الحالة: اتصلح في `d1f1491`** (12 ديسمبر 2026) — تست في `tests/test_release_blockers_2026_12_12.py::test_a_column_name_from_a_file_cannot_carry_sql`

## DF-61 [S3 · الأمان] [مانع] — بناء من الرأس ده ما يقبلش أي ترخيص: مفيش مفتاح ثقة في الشجرة
- الموضع: `src/omni/commercial/activation.py:206` (`BUILTIN_KEYS` = `src/omni/commercial/trusted_keys`) و`:218-224` (الرجوع لمجلد العميل أو متغير البيئة)؛ `packaging/omnianalyzer.spec:61-67` بيضم المجلد لو موجود.
- القياس: مقروء من الكود مش متشغّل — فحصت الشجرة (1489 ملف): مفيش مجلد `trusted_keys` ومفيش أي `*.pub`، فـ`load_trusted_keys` بيروح على `%LOCALAPPDATA%\OmniAnalyzer\keys` (مكتوب في `packaging/COMMERCIAL-INTEGRATION.md:135`) وده مجلد العميل يقدر يستبدله بمفتاحه.
- الأثر على محمد: العميل اللي دفع يتقفل بعد التجربة لأن ترخيصه مرفوض (untrusted_key)؛ ولو المفتاح اتحط في مجلد العميل، العميل يقدر يصدر لنفسه تراخيص مفتوحة.
- **اتصلح** (18 ديسمبر 2026، قرار محمد (أ)): اتولّد زوج Ed25519 مرة واحدة بـ`scripts/new_licence_key.py`
  (سكربت جديد). المفتاح **العام** `src/omni/commercial/trusted_keys/omni-licence-2026.pub`
  (113 بايت PEM · بصمة SHA-256 `63137c734e94a9e1b4c7daeaa315d72a6650473354f29ec9dfcc71d1ca82c508`)،
  والـspec بيحزّمه أصلًا (`_trusted` في `packaging/omnianalyzer.spec`). المفتاح **الخاص** اتكتب
  في مسار برّه الشجرة (صلاحية 600) واترفع على درايف محمد في فولدر Omni باسم
  «مفتاح توقيع التراخيص - سري - متشاركش.txt» (960 بايت، مش متشارك)، واتضاف قسم «المفاتيح»
  في «اقرأني - الاستعادة» (87 → 112 سطر) فيه البصمة وطريقة توليد مفتاح جديد.
  السكربت **بيرفض** أي مسار جوه الشجرة (اختبار)، والفحص القائم `test_licensing_key_hygiene.py`
  بيتأكد إن مفيش مادة خاصة في مجلد المفاتيح. الحارس: `tests/test_df61_licence_signing_key.py`
  = **`5 passed`** — المفتاح موجود، طوله 32 بايت، ترخيص موقّع بمفتاح تاني بيترفض بالمفتاح المشحون،
  والسكربت بيرفض الكتابة جوه الشجرة. كونترول سلبي: شيلت `.pub` من الشجرة → **`3 failed`**.
- **الترخيص القديم يفضل مقبول**: `TrustedKeys.from_directory` بيقرا **كل** ملف `*.pub` في المجلد
  ويثق فيهم كلهم، فإضافة مفتاح جديد مش بتشيل القديم — اللي بيتشال هو اللي بيبطّل ترخيصه.
- الحالة: اتصلح — 18 ديسمبر 2026

## DF-62 [S4 · الأمان] — قارئ CAMT.053 بيستخدم محلل XML غير محصّن
- الموضع: `src/omni/bank/camt053.py:11` و`:55` (`xml.etree.ElementTree` مع `# noqa: S314`)، بينما `src/omni/readers/bank.py:16` و`src/omni/ingest/reports.py:19-29` بيستخدموا defusedxml. مش موصول بالشباك: الواجهة بتمر على `src/omni/imports/statement.py:17`، والموديول مكشوف كـAPI عام (`bank/__init__.py:14`) ومستخدم في `tests/fuzz/readers.py:14`.
- القياس: شغّلت محلل stdlib على مستند 281 بايت فيه كيانات متداخلة → النص الممدود 100,000 حرف (×356)؛ بزيادة المستويات بيقفل الذاكرة.
- الأثر على محمد: كشف حساب XML ملعوب فيه بيعلّق البرنامج أو يوقّفه بدل ما يقراه.
- **اتصلّح** (17 ديسمبر 2026): `src/omni/bank/camt053.py` بقى بيحلّل بـ`defusedxml.ElementTree` زي باقي القرّاء، و`DefusedXmlException` بترجع `StatementError` برسالة «الملف مش XML سليم» بدل ما تفشل بصمت. القياس: مستند قنبلة كيانات متداخلة ومستند بكيان خارجي (`file:///etc/passwd`) → الاتنين بيترفضوا بـ`StatementError` (قبل: الأول كان بيتحلّل، والتاني كان بيحاول يقرا الملف). الحارس: `tests/test_camt053_refuses_xml_bombs.py` = **`3 passed`** (قنبلة · كيان خارجي · حارس مصدري بيمنع رجوع `ElementTree.fromstring` الخام) — تجربة عكسية على الكود القديم: **`2 failed`**.
- الحالة: اتصلح — 17 ديسمبر 2026

## DF-63 [S5 · الأمان] — كلمة سر الملف المقفول على سطر الأوامر
- الموضع: `src/omni/cli/main.py:819` (`--password`).
- القياس: مقروء من الكود مش متشغّل.
- الأثر على محمد: كلمة السر بتظهر في قائمة العمليات وفي تاريخ PowerShell، وأي حد على الجهاز يشوفها.
- الحالة: مفتوح — مسجّل 2026-12-12

## DF-64 [S6 · الأمان] — دالة إخفاء الأسرار مبتوصلّهاش الكلمة نفسها
- الموضع: `src/omni/connectors/dbapi.py:1422` (`scrub(text, *secrets)`) و`:1435` (النداء بدون أي سر)؛ نفس النداء في `src/omni/ui/shell/db_connect.py:142,173` و`src/omni/connectors/engines.py:168,176,189`.
- القياس: مقروء من الكود مش متشغّل.
- الأثر على محمد: كلمة سر قاعدة بيانات فيها `;` أو `&` ممكن يظهر جزء منها في رسالة الخطأ على الشاشة.
- الحالة: مفتوح — مسجّل 2026-12-12

## DF-65 [S7 · الأمان] — ملف المفتاح بيتكتب قبل ضبط صلاحياته
- الموضع: `src/omni/storage/crypto.py:127` (فتح `.tmp` والكتابة) ثم `:134` (`chmod 0o600`).
- القياس: مقروء من الكود مش متشغّل.
- الأثر على محمد: على لينكس فيه لحظة الملف فيها بصلاحيات افتراضية فيقدر غيره يقراه؛ على ويندوز chmod مش بيفعل حاجة، والمحتوى ملفوف بـDPAPI.
- الحالة: مفتوح — مسجّل 2026-12-12

## DF-66 [MONEY-10 · الحسابات] — خلية تاريخ من غير وقت بتتحول فراغ في عمود فيه وقت [مانع]
- الموضع: `src/omni/ingest/infer.py:185` (الفرع `ColumnKind.DATETIME` يبدأ في `:181`)
- القياس: شغّلت `ingest()` على نفس ملف xlsx فيه عمود تاريخ (2026-01-15، 2026-01-16 10:30، 2026-01-17): على 85041fb طلع `[2026-01-15 00:00, 2026-01-16 10:30, 2026-01-17 00:00]`، وعلى d1f656f طلع `[None, 2026-01-16 10:30, None]` والنوع لسه `timestamp[us]` ومفيش تحذير. مقاس، مش مقروء من الكود.
- الأثر على محمد: أي شيت فيه عمود تاريخ مختلط بيفقد تواريخه في صمت، فتجميع ض.ق.م. بالشهر والأعمار وفلاتر التاريخ بتتحسب على صفوف ناقصة.
- **الحالة: اتصلح في `d1f1491`** (12 ديسمبر 2026) — تست في `tests/test_release_blockers_2026_12_12.py::test_a_date_cell_in_a_datetime_column_keeps_its_midnight`

## DF-67 [MONEY-4 · الحسابات] — عملات بثلاث خانات عشرية والين بتتعرض بخانتين
- الموضع: `src/omni/format/numbers.py:254` و`src/omni/branding/money.py:18-34`
- القياس: `money_text(Decimal("1234.567"), unit="KWD")` → «1,234.57»، و`report_number(Decimal("1234.567"), "KWD", "")` → «1,234.57»، والين 1234.567 → «1,234.57»؛ بينما `Money(Decimal("1234.567"), KWD).format()` → «1,234.567 KWD». مقاس بالتشغيل.
- الأثر على محمد: في مصر صفر؛ لو باع نسخة لمكتب خليجي، الخانة الثالثة بتتشال من الشاشة والتقرير والعمود مايجمعش على الإجمالي اللي جنبه.
- **الحالة: اتصلح في `d1f1491`** (12 ديسمبر 2026) — تست في `tests/test_release_blockers_2026_12_12.py::test_a_three_decimal_currency_is_not_shown_with_two`

## DF-68 [MONEY-5 · الحسابات] — مبلغ 13 رقم صحيح أو أكتر بيفشل استيراد الشيت بخطأ إنجليزي
- الموضع: `src/omni/ingest/infer.py:32-34` (decimal128(18, 6)) و`:159-163`
- القياس: شغّلت `ingest()` على xlsx فيه 1,234,567,890,123.45 → `ArrowInvalid: Decimal type with precision 19 does not fit into precision inferred from first array element: 18`. مقاس.
- الأثر على محمد: الملف كله بيرفض، والرسالة إنجليزي مش عربية. نادر بالجنيه، بيحصل في عملات بأسعار كبيرة.
- **الحالة: اتصلح في `d1f1491`** (12 ديسمبر 2026) — تست في `tests/test_release_blockers_2026_12_12.py::test_an_amount_of_thirteen_digits_does_not_fail_the_import`

## DF-69 [MONEY-6 · الحسابات] — تقسيم مبلغ سالب بيضيّع قرش
- الموضع: `src/omni/values/money.py:299-306`
- القياس: `Money(Decimal("-100.00"), EGP).allocate([1,1,1])` → -33.33 × 3 = **-99.99**، والوعد في نفس الدالة (`:272-276`) إنها ماتضيّعش قرش. مقاس. مفيش كود في `src` بينادي `allocate` حاليًا (التستات بس).
- الأثر على محمد: صفر لحد ما حد يستخدمها لتقسيم إشعار دائن أو خصم، ساعتها القرش بيروح.
- **الحالة: اتصلح في `d1f1491`** (12 ديسمبر 2026) — تست في `tests/test_release_blockers_2026_12_12.py::test_splitting_a_negative_amount_keeps_every_piastre`

## DF-70 [MONEY-7 · الحسابات] — إجمالي مطابقة ض.ق.م. الكلي ≠ مجموع الفترات المعروضة
- الموضع: `src/omni/fiscal/vat.py:199-202`
- القياس: `reconcile_three_way` بثلاث فترات كل واحدة 140.004 → الفترات 140.00 × 3 = 420.00 والإجمالي 420.01. مقاس. مش معروض على الشاشة حاليًا (`ui/shell/assurance_screen.py` بيعرض الفترات بس).
- الأثر على محمد: صفر دلوقتي؛ بيبان أول ما حد يعرض الإجمالي، وساعتها الرقم مش هيساوي مجموع اللي فوقه.
- **الحالة: اتصلح في `d1f1491`** (12 ديسمبر 2026) — تست في `tests/test_release_blockers_2026_12_12.py::test_the_vat_total_is_the_sum_of_its_periods`

## DF-71 [TA-9 · الضرائب والالتزام] — نسبة إهلاك قيمتها «1» بتتحسب 100% في الشهر [مانع]
- الموضع: src/omni/assurance/depreciation.py:54 و:306
- القياس: حساب على مسار الكود: `_rate("1")` بيرجّع 1 لأن الشرط `rate > 1` مش بينطبق، و`monthly_rate` بيقسمه على 12 = 0.0833؛ أصل بـ120,000 بيطلع 10,000.00 في الشهر، والصواب 1% سنوي = 100.00. الكود نفسه ما اتشغّلش (البيئة عندي 3.10 والمشروع مطلوب 3.12). قبل الـdiff نفس الخلية كانت بترفض بـOMNI-ASS-005 (85041fb:292)، فالجديد إنه بقى بيطلّع رقم بدل ما يقف.
- الأثر على محمد: أصل مكتوب بنسبة 1% بيطلع إهلاك 100 ضعف، وده رقم هيتاخد في فحص ضريبي كإهلاك مبالغ فيه.
- **اتصلّح** (17 ديسمبر 2026): الشرط في `_rate` بقى `rate >= 1` (كان `> 1`)، فأي نسبة وحدة كاملة أو أكتر بتتقري نسبة مئوية سنوية. القياس: `_rate("1")` = `0.01` · `_rate("1%")` = `0.01` · `_rate("25")` = `0.25` · `_rate("0.25")` = `0.25`؛ وأصل بـ120,000 على 1% سنوي (قسط متناقص) بقى إهلاك شهره الأول **`100.00`** بدل 10,000. الحارس: `tests/test_depreciation_rate_of_one_is_one_percent.py` = **`3 passed`**؛ ومعاه `tests/test_assurance*.py` = **`348 passed`**.
- الحالة: اتصلح — 17 ديسمبر 2026

## DF-72 [TA-3 · الضرائب والالتزام] — الخصم والإضافة بيتحسب عند الحد بالظبط [مانع]
- الموضع: src/omni/fiscal/withholding.py:238
- القياس: الشرط `value < rule.threshold`. مبلغ 300 بحد 300 بيطلع 300×1% = 3.00، ونص المادة 59 المخزّن (docs/sources/eg-income-tax-law-91-2005-en.pdf، Article 59) بيقول «every amount more than three hundred pounds» يعني عند 300 الناتج 0.00؛ ونفسها عند 100 للمهن (Article 70، «in excess of 100 LE») = 5.00 بدل 0.00. مقروء من الكود + حساب بيدي، مش متشغّل.
- الأثر على محمد: فاتورة خدمات بـ300 جنيه بالظبط بيطلع عليها خصم مش مستحق، وأول فرق 3 جنيهات بيلاقيه مفتش بيشك في باقي التقرير.

- **الحالة: اتصلح** (12 ديسمبر 2026، طبقة الضريبة) — تست في `tests/test_tax_layer.py` و`tests/test_tax_screen.py`
- ما اتغيّر: الشرط بقى `value <= rule.threshold`، فالمبلغ المساوي للحد ناتجه 0.00 محسوب، وفوقه بيتحسب عادي (300.01 × 3% = 9.00). الحد مش تبعيض: النص «يزيد عن» بيتطبع مع الناتج في `withholding.THRESHOLD_NOTE_AR`.
- إعادة قياس (13 ديسمبر 2026، `a12773e`) على الـCLI نفسه: `omni tax compute --case wht_contracting_and_supplies --amount 299|300|301 --day 2026-06-15` → `0` · `0` · `3.01`، و`--case wht_non_commercial_professions --amount 99|100|101` → `0` · `0` · `5.05`. كلها exit 0.
## DF-73 [TA-5 · الضرائب والالتزام] — استبعادات المادة 42 و56 مكررًا مش قابلة للتعبير [مانع]
- الموضع: src/omni/fiscal/incometax.py:143-171 و:101-140
- القياس: 6 حالات استبعاد في نص 151/2026 المخزّن (بيع جبري إداري أو قضائي، نزع ملكية للمنفعة العامة أو التحسين، تبرع أو هبة للحكومة أو وحدات الإدارة المحلية أو الأشخاص الاعتبارية العامة أو مشروعات النفع العام، تقديم العقار كحصة عينية في شركة مساهمة بحبس الأسهم 5 سنين، التبرع للأصول والأزواج والفروع، وتوزيعات الأرباح بين الشركات المقيمة في 56 مكررًا) مقابل 0 باراميتر في الدالتين. `real_estate_tax` و`dividend_tax` بيرجعوا رقم ضريبة في كل الحالات دي. مقروء من الكود والنص المخزّن، مش متشغّل.
- الأثر على محمد: في تصرف أو توزيع القانون بيستبعده، البرنامج هيدي رقم ضريبة مكانش المفروض يطلع، والتحذير الوحيد الموجود هو «تحتاج مراجعة مهني» العام.

- **الحالة: اتصلح** (12 ديسمبر 2026، طبقة الضريبة) — تست في `tests/test_tax_layer.py` و`tests/test_tax_screen.py`
- ما اتغيّر: الست حالات بقت بيانات في الحزمة (`exclusions` في `eg-income-2026.json` 2026.1.8) بمصدرها واقتباسها، والدالتان بقى لهم باراميتر `disposal`/`recipient`: الحالة المستبعدة بترجّع `status: not_computed` و`tax: None` (مش صفر)، والاسم الغلط بيترفض بالاسم مع قايمة الأسماء المعروفة.
- إعادة قياس (13 ديسمبر 2026، `a12773e`): `--case real_estate --set disposal=forced_sale` → `not_computed`, `tax: null`, والاقتباس «المادة 43 (النص المستبدل) — فقرة البيوع الجبرية»؛ ونفس البند بـ`disposal=sale` → `computed`, `2.5%`, `25,000.00` على مليون. `--case dividend --set recipient=resident_intercompany_dividend` → `not_computed` (المادة 56 مكررًا)، و`recipient=covered` → `10,000.00` على 100 ألف. الست حالات كلها في الحزمة: ٥ تصرفات + ١ توزيعات.
- **تصحيح رقم المادة (13 ديسمبر 2026، حزمة `2026.1.9`):** الاستدراك في الوقائع المصرية العدد 32
  مكرر (2026-08-08، صفحة 8) في صف «مادة (43)»: «رقم المادة خطأ» والصواب «مادة (42)»، والخطأ
  «العقارات العينية» والصواب «العقارات المبنية». نص 91/2005 بالإنجليزية يحمل 2.5% في Article 42
  والإعفاءات في Article 43. كل استشهادات الحزمة اتصلحت (11 موضع) — والحزمة اللي كانت 2026.1.8
  محفوظة زي ما هي. الاختبار الحارس: `tests/test_tax_layer.py::test_no_active_income_rule_cites_article_43_for_the_disposal`.

## DF-74 [TA-1 · الضرائب والالتزام] — مفيش شاشة ولا أمر ولا تصدير بيوصل لأي حساب ضريبي [مانع]
- الموضع: src/omni/ui/shell/b_shell.py:51-53، src/omni/ui/shell/controller.py:224-231، src/omni/domain/registry.py:51-73
- القياس: `grep -rln "omni.fiscal.(incometax|brackets|withholding|einvoice)" src/` بيرجّع ملف واحد بره الحزمة: registry.py؛ و`omni.fiscal.specific` مستورد في fiscal/__init__.py بس؛ و`omni/reporting/statements.py` ليه 0 مستدعي في src. التابات 8 (controller.py:224-231) مفيش فيهم ضريبة، والريبون 0 زرار ضريبي، وتعليق b_shell.py:51 بيقول «الضرائب» هترجع لما شاشتها تيجي.
- الأثر على محمد: ضريبة الدخل والخصم والإضافة وضريبة الفاتورة موجودين في الكود وبيمروا في الاختبارات، ومحمد مش قادر يوصلهم من البرنامج أصلاً.

- **الحالة: اتصلح** (12 ديسمبر 2026، طبقة الضريبة) — تست في `tests/test_tax_layer.py` و`tests/test_tax_screen.py`
- ما اتغيّر: طبقة واحدة (`omni/fiscal/taxcase.py`) بندوها 16 بند، ووراها ثلاث أبواب: تاب «الضرائب» في الشريط الجانبي (`ui/shell/tax_screen.py` + `NAV_ITEMS` + الشريط)، وأوامر `omni tax cases|compute|export`، وتصدير وورد/إكسل (`reporting/tax_report.py`) بيكتب التقرير مع ملف المدخلات ونسخة المستند اللي النسبة منه. الحالة اللي مش مدعومة بتظهر «مش محسوب — محتاج قرار» مش صفر.
- إعادة قياس (13 ديسمبر 2026، `a12773e`): `omni tax cases` بيطلّع 16 بند؛ والـ16 اتجربوا: **7 محسوب** (dividend · real_estate · presumptive · natural_person · corporate · vat_invoice · tax_depreciation) و**9 provisional** (كل الخصم والإضافة).
- **سبب الـprovisional (مسجّل عشان قرار):** التسعة مش كلهم من نفس المستند، والفرق ده اتصلح هنا:
  - **٨ نسب خصم وإضافة** من قرار وزير المالية 405/2018، ومصدرهم صورتين مسح: **٢ من `docs/sources/eg-mof-405-2018/405-p1.jpg`** (`contracting_and_supplies` 1% · `purchases` 1%)، و**٦ من `405-p2.jpg`** (services 3% · cooperative_transport_members 1% · agency_and_brokerage 5% · tobacco_fertilizer_cement_grants 5% · petroleum_telecom_etc_discounts 2% · export_support_fund 2%) — في `config/packs/eg-wht-2026.json` تحت `withholding_rules`.
  - **ونسبة واحدة** (`non_commercial_professions` 5%) مصدرها **PDF إنجليزي نصّي** مش مسح: `docs/sources/eg-income-tax-law-91-2005-en.pdf`، Article (70)، بصمته `72becc61c56f5e097866dd44ff75d5132338dd91ce33bb15b107a1c266adfab8` — يعني النسبة دي مقروءة للآلة، والـprovisional بتاعها سببه إن النص إنجليزي ومحتاج مطابقة بالنص العربي الرسمي، مش إنه صورة. بصمة الملف المخزّن، مقاسة بـ`sha256sum` على `docs/sources/eg-income-tax-law-91-2005-en.pdf`، هي `72becc61c56f5e097866dd44ff75d5132338dd91ce33bb15b107a1c266adfab8` — نفس البصمة المسجلة في الحزمة (`config/packs/eg-wht-2026.json:22`، `document_sha256`). يعني النسبة **ليها مصدر وبصمة**، والـprovisional سببها إن النص إنجليزي ومحتاج مطابقة بالنص العربي الرسمي، **مش** إن المصدر مسح. (تصحيح 13 ديسمبر 2026: السطر ده كان بيقول بصمة `8ef5aa49…` و«المصدر مسح» — الاتنين غلط؛ `8ef5aa49…` بصمة مصدر تاني جوه نفس الحزمة، والملف نصّي مقروء للآلة.) ونسبة ٢٫٥٪ العقارية بالمقابل `computed` و`verified: true` لأن مصدرها PDF نصي (`docs/sources/eg-income-tax-law-151-2026-ar.pdf`، بصمة `08b56d57…`، والنص نفسه بيقول «بسعر ٢,٥٪»). الشاشة (رندر offscreen بمقاس 1440×900 وبعد `processEvents`) بتعرض الأساس 1,000,000.00 والنسبة 2.5% والضريبة 25,000.00، والحالة المستبعدة بتعرض «مش محسوب» مع السبب. `omni tax export --case real_estate --amount 1000000 --day 2026-08-01 --set disposal=sale --out report.docx` → exit 0 وطلع 3 ملفات: `report.docx` (جواه 25,000.00 EGP والمادة 42 (كان 43 قبل تصحيح الاستدراك) وبصمة المصدر؛ حجمه بالبايت اتشال من هنا ١٣ ديسمبر ٢٠٢٦ — كان مكتوبًا بإيد وبقى 40,148 بعد تصحيح 43→42، والحجم بيتغيّر مع أي تعديل في التقرير، فقيسه بالأمر نفسه)، `report-request.json`، و`report-evidence.pdf` ببصمة `08b56d57…` = نفس بصمة `docs/sources/eg-income-tax-law-151-2026-ar.pdf`.
## DF-75 [TA-6 · الضرائب والالتزام] — أساس الإهلاك مش مكتوب على الشاشة: دفتري ولا ضريبي
- الموضع: src/omni/ui/shell/month_end_screen.py:152-166، src/omni/branding/strings/ar.json:635، src/omni/assurance/depreciation.py:249-260
- القياس: 0 ذكر لكلمة «دفتري» أو «ضريبي» في مفاتيح shell.depreciation.*، والعنوان «الإهلاك»؛ والحساب من عمر الأصل ومعدله في السجل، ونسب المادة 25 (5/10/50/25) مش مستخدمة في المسار ده، والمسار الضريبي في fiscal/depreciation.py ملوش شاشة. مقروء من الكود.
- الأثر على محمد: رقم محسوب على أساس عمر الأصل اللي هو كتبه، وممكن يتاخد في فحص ضريبي كأنه جدول القانون.

- **الحالة: اتصلح** (12 ديسمبر 2026، طبقة الضريبة) — تست في `tests/test_tax_layer.py` و`tests/test_tax_screen.py`
- ما اتغيّر: شاشة قفل الشهر بقت «الإهلاك الدفتري»: عمود «الأساس» = «دفتري» على كل صف، وسطر على الكارت بيقول إن النسبة والعمر من سجل الأصل اللي المستخدم كتبه، وإن الإهلاك الضريبي بنسب المادة 25 في شاشة الضريبة — والمسار الضريبي بقى له بند «إهلاك ضريبي — المادة 25» على الشاشة.
## DF-76 [TA-4 · الضرائب والالتزام] — وصف المادة 42 في الحزمة لسه بالنص اللي الاستدراك شاله
- الموضع: src/omni/fiscal/data/eg-income-2026.json:67
- القياس: الحزمة بتقول «العقارات العينية»، وعمود «الصواب» في الاستدراك (docs/sources/eg-laws-149-150-151-2026-corrigendum-ar.pdf ص2، صف مادة 43) بيقول «العقارات المبنية». فرق كلمة واحدة، قريت الصفحة كصورة.
- الأثر على محمد: نسبة 2.5% زي ما هي، لكن وصف الوعاء اللي في الحزمة مش مطابق للنص الساري.

- **الحالة: اتصلح** (12 ديسمبر 2026، طبقة الضريبة) — تست في `tests/test_tax_layer.py` و`tests/test_tax_screen.py`
- ما اتغيّر: وصف المادة 43 بقى «العقارات المبنية» في إصدار 2026.1.8 من حزمة الدخل (الإصدار القديم 2026.1.7 محفوظ في الشجرة والسجل). الاستدراك مقروء كصورة: صفحة 8 من العدد 32 مكرر، صف «مادة 43»: الخطأ «العقارات العينية» والصواب «العقارات المبنية».
- **تصحيح رقم المادة (13 ديسمبر 2026، حزمة `2026.1.9`):** الاستدراك في الوقائع المصرية العدد 32
  مكرر (2026-08-08، صفحة 8) في صف «مادة (43)»: «رقم المادة خطأ» والصواب «مادة (42)»، والخطأ
  «العقارات العينية» والصواب «العقارات المبنية». نص 91/2005 بالإنجليزية يحمل 2.5% في Article 42
  والإعفاءات في Article 43. كل استشهادات الحزمة اتصلحت (11 موضع) — والحزمة اللي كانت 2026.1.8
  محفوظة زي ما هي. الاختبار الحارس: `tests/test_tax_layer.py::test_no_active_income_rule_cites_article_43_for_the_disposal`.

## DF-77 [TA-8 · الضرائب والالتزام] — رابط مصدر حزمة المحاسبة جذر موقع الوزارة
- الموضع: config/packs/accounting-eg-2026.json:19
- القياس: `"url": "https://www.mof.gov.eg/"` = 0 مقطع مسار، وهو مصدر نسب المادة 25 و26 و27؛ الملف المخزّن والهاش مطابقين، والنسب مطابقة للنص الإنجليزي المخزّن. مقروء من الملفات.
- الأثر على محمد: الرقم صح، بس الرابط مش بيدل على المستند، فإعادة التحقق بعد سنة بتعتمد على الذاكرة.

- **الحالة: اتصلح** (12 ديسمبر 2026، طبقة الضريبة) — تست في `tests/test_tax_layer.py` و`tests/test_tax_screen.py`
- ما اتغيّر: رابط مصدر المادة 25 بقى عنوان المستند نفسه (a-tla.org/.../Egypt - Law No. 91-2005 Income Tax Law ENGLISH.pdf)، نُزّل في 2026-12-12 وهاشه 72becc61… مطابق للملف المخزّن وللهاش اللي الحزمة بتذكره ولنفس المصدر في حزمة الخصم والإضافة. الإصدار 2026.3.1، و2026.3.0 محفوظ.
## DF-78 [TA-10 · الضرائب والالتزام] — تسجيلات التوقيع مش بتتشحن في النسخة المبنية
- الموضع: packaging/omnianalyzer.spec:56-59، src/omni/assurance/signoff.py:65-70
- القياس: الـspec بيشحن config وdocs/sources وomni/fiscal/data، و0 ذكر لـdocs/signoff؛ ومجلد omni/signoff جوه الحزمة 0 ملف. فـ`signoff.root()` مش هيلاقي مجلد في التطبيق المبني، والحالة تفضل «غير مراجَع» حتى بعد ما حزمة تتوقّع في الريبو. مقروء من الكود والـspec، مش متشغّل على بناء.
- الأثر على محمد: اتجاه آمن (بيحذّر زيادة، مش بيطمّن)، بس التوقيع مش هيقفل التحذير في النسخة اللي بيبيعها.
- الحالة: مفتوح — مسجّل 2026-12-12

## DF-79 [TL-9 · الاختبارات] [مانع] — كاتب الإكسل المباشر بيقصّ الخانات على ٤، فنفس التصدير بيطلع برقمين
- الموضع: src/omni/storage/xlsx_direct.py:50-53 (`_STYLE_NUMBERS` فيها 0..4، و`_style_for` بتعمل `min(max(places,0),4)`) مقابل src/omni/format/numbers.py:291 و330 (السقف 6)
- القياس: شغّلته. جدول فيه (0.0000123، 1250000): `export_query(..., writer="xlsxwriter")` كتب `#,##0.000000` (بيعرض 0.000012)، و`writer="direct"` كتب `#,##0.0000` (بيعرض 0.0000)؛ و`column_places([0.0000123, 1250000.0])` رجّع 6. قبل النسخة دي الكاتبين كانوا بيكتبوا `#,##0.00` واحدة (src/omni/storage/xlsx_stream.py عند 85041fb:148)، فالاتفاق انكسر هنا.
- الأثر على محمد: تصدير إكسل كبير (اللي بيستخدم الكاتب المباشر) بيطبع صفر مكان قيمة صغيرة، ونفس التصدير بالكاتب العادي بيطبع القيمة — نفس الملف، جوابين.
- **اتصلّح** (17 ديسمبر 2026): `_STYLE_NUMBERS` في `storage/xlsx_direct.py` بقى بيغطي
  `range(MAX_EXACT_PLACES + 1)` (١٢ خانة) بدل ٤، فالسقف بقى سقف وحدة الأرقام نفسها. القياس على
  نفس جدول البند (`0.0000123` و`1250000.0`): خلية `A2` في الملفين بقت صيغتها **`#,##0.000000`**
  في `xlsxwriter` وفي الكاتب المباشر — كان المباشر بيكتب `#,##0.0000` (صفر كدّاب).
  الحارس: `tests/test_df79_both_xlsx_writers_agree.py` = **`2 passed`** (بيقرا صيغة الخلية من
  `styles.xml` + `s=` بتاع الخلية، مش من قايمة الصيغ).
- الحالة: اتصلح — 17 ديسمبر 2026

## DF-80 [TL-10 · الاختبارات] — عمود رقمي فيه قيمة محتاجة ٧ خانات بيطبع صفر كدّاب على الورق
- الموضع: src/omni/format/numbers.py:291 و330 (`MAX_COLUMN_PLACES = 6` والقص) عبر src/omni/reporting/word.py:162
- القياس: شغّلته. القيمة 0.0000001: الورق (`_prepare`) طلع "0.000000"، والشاشة `number_text(Decimal("0.0000001"),"number")` طلعت "0.0000001". والمخالف صريح لقاعدة الملف نفسه في src/omni/format/numbers.py:8-12 («الرقم ما يتقرّبش لصفر»).
- الأثر على محمد: تقرير مطبوع فيه خانة تقرا صفر وهي مش صفر — نفس العيب اللي القاعدة دي اكتبت عشانه، بس في نطاق أضيق (أقل من 0.0000005).
- **إعادة القياس على 0.1.53 (٢٩ ديسمبر ٢٠٢٦): اتصلح فعلًا في الكود، والبند كان فاضل مفتوح.** مسار الورق الحقيقي (`_prepare` في `word.py`) بيتنادى على رقم واحد:
  `0.0000001` → **`0.0000001`** · `0.00000049` → `0.0000005` · `0.0000005` → `0.000001` · `1234.5` → `1,234.50`.
  يعني مفيش صفر كدّاب: التوسيع في `number_text` (فرع `_rounded(...) == 0` + `MAX_EXACT_PLACES`) هو اللي قفله. و`MAX_COLUMN_PLACES = 6` اللي البند بيشاور عليه **مابيتقراش في أي مكان** — اتشال.
- التست: المُنسّق كان متغطّي من 2026-12-12 في `tests/test_release_blockers_2026_12_12.py::test_a_value_needing_more_than_the_column_cap_is_not_shown_as_zero`. الناقص كان **مسار الورق**: `tests/test_the_paper_never_prints_a_false_zero.py` (٥ تستات: تلات قيم تحت السقف · أول خانة معتبرة · رقم عادي مااتأثرش).
- الحالة: اتصلح — ٢٩ ديسمبر ٢٠٢٦ (0.1.53)

## DF-81 [TL-1 · الاختبارات] — بوابة صور الرسوم بتقبل رسم فيه رقم غلط
- الموضع: tests/test_viz_golden_images.py:32 و248-254 و267
- القياس: شغّلته في نسخة من الشجرة (matplotlib 3.11.2): قيمة عمود واحد في رسم bullet +10% → فرق 0.572 (بيعدّي)، +30% → 3.306 (بيتلقط)؛ وإرجاع عيب تسميات المحاور → 23.055.
- الأثر على محمد: شارت في تقرير عميل فيه رقم سلسلة غلط يقدر يعدّي البوابة الخضراء.
- الإصلاح: البوابة بقت تقيس حاجتين مش المتوسط بس: `_difference` (المتوسط) زي ما هو، و`_strong_fraction` — نسبة البكسلات اللي أقوى قناة فيها اتحركت أكتر من **48** درجة، بحد **0.1%**.
- القياس اللي اتبنى عليه (matplotlib 3.11.2 على الشجرة دي): إعادة رسم مطابقة = **0** بكسل قوي · عمود واحد في bullet +10% = **3,100 من 806,400 (0.384%)** والمتوسط **0.87** (تحت السماحية 2.0 فبيعدّي) · تغيير كل القيم = 84,219 (10.4%).
- تستان: `test_a_mark_matches_its_golden_image` بقى فيه الشرطين، و`test_the_gate_rejects_one_bar_ten_percent_taller` بيثبت إن البوابة **بتلقط** التغيير الصغير ده (وبيثبت كمان إن المتوسط لوحده بيفوّته).
- ملاحظة: لو نسخة matplotlib اتغيرت والصور الذهبية اتعملت تاني، الحد ده محتاج إعادة قياس — والملف فيه `OMNI_REGEN_GOLDEN` أصلًا.
- الحالة: اتصلح — 13 ديسمبر 2026

## DF-82 [TL-2 · الاختبارات] — تست «المحركين بيطلعوا نفس النتايج» بيقارن بايثون بنفسه
- الموضع: tests/test_analysis_dedup.py:80-86 مع src/omni/analysis/dedup.py:303-304 وrust/omni_dedup/src/lib.rs:128
- القياس: شغّلته (الملف ضمن دفعة 86 passed). `backend()` بيرجّع "python" في تثبيت نضيف، فالناداءين بيروحوا لنفس المسار. مقروء من الكود: مسار Rust بياخد (values, threshold) بس، فـblock_prefix وsame_length_only وmax_comparisons بيتجاهلوا، وسقف الرفض (dedup.py:230-241) مش بيتنفّذ؛ و.github/workflows/verification.yml:41 بيعمل cargo build من غير ما يثبّت الامتداد أو يشغّل تست بعده.
- الأثر على محمد: لو الامتداد اتثبت يوم، البحث في عمود أسماء كبير مش هيرفض — هيتجمّد، ومفيش تست هيمسك الفرق.
- الإصلاح (التست): التست بقى بيتخطى برسالة صريحة لما `backend() != "rust"` — يعني على تثبيت نضيف مابيدّعيش إنه قارن حاجة. واتضاف `test_the_fallback_finds_a_known_pair_on_its_own` اللي بيقيس المسار البايثون لوحده على زوج معروف (`(0, 1)` ودرجة ≥ 0.9).
- **اللي لسه مفتوح (منتج، مش تست):** مسار Rust بياخد `(values, threshold)` بس، فـ`block_prefix` و`same_length_only` و`max_comparisons` بيتجاهلوا، وسقف الرفض (`dedup.py:230-241`) مش بيتنفّذ؛ و`verification.yml` بيعمل `cargo build` من غير تثبيت الامتداد أو تست بعده. ده محتاج امتداد مثبّت عشان يتقاس، فمش هدّعي إنه اتصلح.
- الحالة: اتصلح جزئيًا (التست) — 13 ديسمبر 2026

## DF-83 [TL-3 · الاختبارات] — تستات قواعد البيانات الحية بتأكد `>= 0`
- الموضع: tests/test_connectors_integration.py:117 و122
- القياس: شغّلته: 28 skipped (مفيش DSN متصدّر)، والادعاءين `assert ... >= 0` — أي كونكتور بيرجّع صفر صفوف بيعدّي.
- الأثر على محمد: قراءة من SQL Server/Oracle مفيش عليها فحص حقيقي، وأي عطل فيها مش هيبان في البوابة.
- الإصلاح: `test_the_connection_test_reports_ok` بقى يتأكد إن استعلام الصحة بيرجّع `int`، وإن استعلام على جدول مش موجود بيرمي `ConnectorError` — الاتنين مع بعض بيقولوا إن الاتصال وصل لسيرفر فعلًا. و`test_streaming_does_not_hold_the_result` بقى `rows == 1` (الاستعلام بيرجّع صف واحد) و`batches >= 1` بدل `>= 0`.
- **حالة التحقق: لم يُختبر على سيرفر حقيقي** — الملف بيعدّي `28 skipped` محليًا لأن مفيش `OMNI_DB_*_DSN` متصدّر. الادعاءات بقت حقيقية، بس اللي بيثبتها هو رن بـDSN.
- الحالة: اتصلح — 13 ديسمبر 2026

## DF-84 [TL-5 · الاختبارات] — تست «كل رقم = قيمة المحرك» بيقارن المحرك بنفسه، وعيب دقة مستخبّي وراه
- الموضع: tests/test_reporting_golden.py:81-97 و70-72؛ والعيب في src/omni/reporting/model.py:162-165
- القياس: شغّلته. `value_from` على 99,999,999,999,999.99 رجّع 99,999,999,999,999.98، وعلى 12,345,678,901,234,567.89 رجّع 12,345,678,901,234,568؛ ومفيش ولا تست بينادي `value_from` (فحص الشجرة كلها). الأثر صفر دلوقتي لأن `engine.formula` ملوش نداء في src خارج التستات.
- الأثر على محمد: لا شيء اليوم؛ الخطر إن أول صف مجموع يتحسب في تقرير هيطبع رقم مختلف بأقرب قرش لو المبلغ ١٥ رقم وأكتر، والتست اللي المفروض يحرسه مش هيلقطه.
- الإصلاح (العيب الحقيقي): `value_from` كان بيحقن قيمة كل خانة في **نص** التعبير (`f"({values[name]})"`) ويعيد تحليله، فالرقم بيبقى **float literal** في بايثون ويفقد الدقة. بقى بيستبدل كل اسم بـ`v0`, `v1`… ويبعت خريطة `Decimal` لـ`_evaluate`، و`ast.Name` بيتحلّ من الخريطة — مفيش نص رقمي في المسار. والعمليات الأربع اتلمّت في `_binary` عشان `_evaluate` تفضل مقروءة.
- القياس بعد الإصلاح: `99999999999999.99 + 0` = `99999999999999.99` و`12345678901234567.89 + 0` = نفسه بالظبط (قبل: `…98` و`…568`).
- تستان: `tests/test_reporting_golden.py::test_a_formula_over_a_fifteen_digit_amount_keeps_its_cent` و`test_a_formula_still_adds_subtracts_multiplies_and_divides_exactly` و`test_a_formula_refuses_a_dependency_that_is_not_in_the_rows`.
- الحالة: اتصلح — 13 ديسمبر 2026

## DF-85 [TL-4 · الاختبارات] — تستات الملفات العدائية والبطيئة خارج بوابة الـPR
- الموضع: .github/workflows/pr-checks.yml:174 مقابل .github/workflows/nightly.yml:49
- القياس: مقروء من الوركفلو مش متشغّل: 57 تست في tests/fuzz/ و7 تستات slow/benchmark بيتشغّلوا بالليل أو يدوي بس.
- الأثر على محمد: تعديل في قارئ ملفات ممكن يعدّي كل بوابة الـPR ويكسر على ملف عدائي لحد اليوم اللي بعده.
- الحالة: مفتوح — مسجّل 2026-12-12

## DF-86 [TL-11 · الاختبارات] — تست جديد بيفشل بدل ما يتخطى على جهاز من غير PySide6
- الموضع: tests/test_p1_46_negative_axis.py:96 (بيستورد omni.ui.shell.dashboard جوه التست)، وأخوه في :116 بيعمل importorskip صح
- القياس: شغّلته: `pytest tests/test_p1_46_negative_axis.py` من غير PySide6 → 1 failed, 1 skipped (ModuleNotFoundError من src/omni/ui/shell/breadcrumbs.py:5).
- الأثر على محمد: مفيش على النسخة اللي بتتسلّم (الـCI بينصّب [ui])؛ بيضر أي حد بيشغّل الشجرة بـ.[dev] بس.
- الإصلاح: `test_a_loss_bar_hangs_below_the_zero_line` بقى يبدأ بـ`pytest.importorskip("PySide6")` قبل استيراد `omni.ui.shell.dashboard` — زي أخوه في السطر ١١٦ بالظبط. على جهاز بـ`.[dev]` بس التست بيتخطى بدل ما يفشل.
- تحقق: `tests/test_p1_46_negative_axis.py` = **8 passed** على الشجرة (PySide6 مثبّت). مسار التخطي مش متشغّل هنا لأن PySide6 موجود في البيئة — نفس السطر المستخدم في التست المجاور اللي اتقاس قبل كده `1 skipped`.
- الحالة: اتصلح — 13 ديسمبر 2026

## DF-87 [TL-6 · الاختبارات] — تستان بيقارنوا القيمة بنفسها
- الموضع: tests/test_assurance_sampling.py:160 (`sample.fingerprint() == sample.fingerprint()`) وtests/test_errors_quantity_text_lineage.py:262 (`record.content_hash == record.content_hash`)
- القياس: مقروء من الكود مش متشغّل كمّيًا؛ لو الدالة رجّعت ثابت التست بيعدّي. (في test_assurance_sampling.py:126 تست حقيقي لنفس الحاجة.)
- الأثر على محمد: لا شيء مباشر — تستات بتعدّي من غير ما تقيس.
- الإصلاح: `test_the_fingerprint_is_stable` بقى يقارن عيّنة مطابقة (نفس البصمة) بعيّنة ببذرة مختلفة وعيّنة بفهارس مختلفة (بصمة مختلفة)، وبيتحقق إن البصمة = SHA-256 للـJSON القانوني — فدالة بترجّع ثابت مابقتش تعدّي. و`test_graph_accepts_records_and_renders_dot` بقى يقارن سجل مطابق (نفس `content_hash`) وسجل فيه عقدة ببصمة محتوى مختلفة (بصمة مختلفة) وطول 64.
- تستان: نفس التستين، والملفين بيمروا محليًا (`test_assurance_sampling` 31 · `test_errors_quantity_text_lineage`).
- الحالة: اتصلح — 13 ديسمبر 2026

## DF-88 [TL-7 · الاختبارات] — دالة ميتة بدون أي مستخدم وبدون تست
- الموضع: src/omni/branding/money.py:71-80 (مصدّرة في __all__ سطر 14)
- القياس: شغّلته: مفيش ولا نداء في src ولا في tests (فحص نصي)، و`number_text("-0.004","money")` رجّع "0.00" — يعني الحماية الفعلية في omni/format/numbers.py مش هنا.
- الأثر على محمد: لا شيء مباشر؛ دالة بتوهم قارئ الكود إنها هي اللي بتمنع «-0.00».
- الإصلاح: `without_negative_zero` اتشالت من `src/omni/branding/money.py` ومن `__all__`؛ الحماية الحقيقية في `omni.format.numbers` و`tests/test_format_numbers.py::test_negative_zero_is_written_without_a_sign` بيثبتها.
- تست: `tests/test_build_docs_match_the_tree.py::test_the_dead_money_helper_stays_removed` (بيمنع رجوعها).
- الحالة: اتصلح — 13 ديسمبر 2026

## DF-89 [TL-8 · الاختبارات] — توثيق قديم في ملف تستات الأعطال
- الموضع: tests/fuzz/test_fuzz_defects.py:3-15
- القياس: شغّلته: 8 passed، ومفيش ولا xfail في الملف، والـdocstring بيقول إن كل تست فيه معلّم xfail(strict=True)؛ وجدول DF-01..DF-05 قديم (tests/fuzz/test_fuzz_hypothesis.py:35-38 بيقول DF-01..DF-03 مقفولة).
- الأثر على محمد: لا شيء مباشر؛ قارئ الملف هيفتكر إن الأعطال دي لسه مفتوحة.
- الإصلاح: الـdocstring بقى يقول الحقيقة — الخمسة اتصلحوا، والمؤشرات اتشالت، والجدول بقى فيه عمود «state: fixed» كسجل مش كإدعاء إنها مفتوحة.
- تست: `tests/fuzz/test_fuzz_defects.py::test_the_file_states_the_markers_it_actually_carries` — بيفشل لو الـdocstring ادّعى `xfail(strict=True)` والملف مفيهوش مؤشرات، أو العكس.
- الحالة: اتصلح — 13 ديسمبر 2026

## DF-90 [O1 · الأداء] — [مانع] شاشة التحليل بتسحب الجدول كله في الرام بعد كل فتح ملف
- الموضع: src/omni/ui/shell/controller.py:1611؛ src/omni/ui/shell/analysis.py:182، 200، 268، 336؛ src/omni/analysis/profile.py:167
- القياس: شغّلت نفس الاستدعاءات برة الواجهة على جدول 13 عمود (duckdb 1.5.6، polars 2.0.0، نواة واحدة، ~2 جيجا): 500 ألف صف = 1,151 ميجا؛ 3 مليون = اتقتل عند سقف 1,600 ميجا في profile_frame؛ 10 مليون = اتقتل عند .pl() لوحده 1,607 ميجا.
- الأثر على محمد: يفتح ملف كبير، البرنامج يسحب الجدول كله في الرام تاني ويموت أو يتجمد قبل ما يشوف حاجة، وده بيحصل حتى لو مفتحش شاشة التحليل.
- الحالة: مفتوح — مسجّل ١٢ ديسمبر ٢٠٢٦

## DF-91 [O2 · الأداء] — [مانع] فتح إكسل بيحمّل الملف كله وكل ورقة كقوائم Python ونسخة تانية وشجرة XML للفورمولا
- الموضع: src/omni/ingest/engine.py:246، 328، 121؛ src/omni/ingest/readers.py:159؛ src/omni/ingest/reports.py:300
- القياس: مقروء من الكود مش متشغّل (مفيش ملف xlsx كبير اتقري عندي).
- الأثر على محمد: ملف إكسل كبير بيدخل بضعف حجمه كذا مرة، وعلى ٢ جيجا بيموت قبل ما الشاشة تفتح.
- الحالة: مفتوح — مسجّل ١٢ ديسمبر ٢٠٢٦

## DF-92 [O3 · الأداء] — تصدير التقرير بيكتب الجدول كله في Excel الأول، على الـUI thread، بدون إلغاء
- الموضع: src/omni/reporting/table_report.py:406؛ src/omni/ui/shell/controller.py:785
- القياس: الرقم المنشور في PERF-REPORT.md لكاتب التصدير: 10 مليون صف = 531.6 ث وملف 817 ميجا. أنا ماشغلتش التصدير نفسه.
- الأثر على محمد: يضغط تصدير تقرير على ملف مليون صف، النافذة تتجمد دقيقة تقريبًا بدون تقدم وبدون إلغاء، ويطلع ملف xlsx كبير جنب التقرير هو ما طلبهوش.
- الحالة: مفتوح — مسجّل ١٢ ديسمبر ٢٠٢٦

## DF-93 [O4 · الأداء] — تصدير Excel من الشبكة بيشتغل على الـUI thread بدون إلغاء ولا تقدم
- الموضع: src/omni/ui/shell/controller.py:745؛ src/omni/ui/grid.py:392
- القياس: مقروء من الكود مش متشغّل؛ الكاتب نفسه streaming وبذاكرة ثابتة (xlsx_stream.py:92، BATCH_ROWS=50000)، فالمشكلة في التجميد مش في الذاكرة.
- الأثر على محمد: نفس O3 بس من زر تصدير الجدول.
- الحالة: مفتوح — مسجّل ١٢ ديسمبر ٢٠٢٦

## DF-94 [O5 · الأداء] — مسار --file والـCLI بيتجاوز المسار العمودي وبيحمّل كل حاجة في الرام
- الموضع: src/omni/desktop.py:286، 241، 253، 295؛ src/omni/imports/service.py:1264، 1558
- القياس: الأرقام المنشورة في PERF-REPORT.md للمسار ده: قُتل عند 1,612 ميجا (parquet) و1,627 ميجا (CSV). ماشغلتوش.
- الأثر على محمد: اختصار فيه مسار ملف كبير بيموت. الدبل كليك العادي مش بيمشي هنا لأن المثبّت مافيهوش ربط امتدادات.
- الحالة: مفتوح — **والصورة اتغيّرت بالقياس** (٣١ ديسمبر ٢٠٢٦). اللي كان مكتوب «قُتل عند 1,612 ميجا (parquet) و1,627 (CSV)» كان **سقف قياس** مش موتًا: على `windows-2022` بسقف **٣٢٠٠ ميجا** و١٠ مليون صف، المسارين خلصوا فعلًا — `open_parquet` في **1.45 ثانية** بذروة **2653 ميجا**، و`open_csv` في **925.04 ثانية (١٥ دقيقة و٢٥ ثانية)** بذروة **670 ميجا**. يعني العيب مش إنه بيموت، العيب إن **CSV بطيء ٦٣٨× عن parquet**، وparquet بياخد **٢٫٦ جيجا** في الرام عشان يفتح. `open_csv_store` عدّى **٢٤٠٠ ثانية** (٤٠ دقيقة) واتقتل على الساعة. الرن `52836071226`، وقرار السقف ٣٢٠٠ في DF-314.
- **الرقمين جنب بعض (٣١ ديسمبر ٢٠٢٦، `windows-2022`):** رقم واحد لوحده بيضلّل، فالاتنين
  مسجّلين هنا. ملفات محمد مكتبية بآلاف الصفوف، فالسؤال الحقيقي هو الصف الصغير:

| العملية | ١٠٠ ألف صف (رن `52876861527`) | ١٠ مليون صف (وسيط ٣ رنات) | النمو |
| --- | --- | --- | --- |
| `open_csv` | **5.70 ث** (ذروة 200 ميجا) | **802.05 ث** (ذروة 675 ميجا) | **١٤١×** |
| `open_csv_store` | 12.61 ث (427 ميجا) | عدّى ٢٤٠٠ ث واتقتل | — |
| `export_xlsx` | 5.23 ث | 14.45 ث | ٢٫٨× |
| `preview` | 0.98 ث | 25.14 ث | ٢٥× |
| `scroll_random` | 0.73 ث | 66.14 ث | ٩٠× |
| `aggregate` | 0.008 ث | 0.728 ث | ٩٥× |
| `open_parquet` | 0.013 ث | 1.365 ث | ١٠٨× |
| `sort` | 0.044 ث | بيعدّي ٣٫٢ جيجا | — |

  **القراءة:** النمو فوق خطي (١٠٠× صفوف = ١٤١× وقت في CSV و٩٥× في aggregate). عند ١٠٠ ألف
  الفتح **٥٫٧ ثانية** — مش انهيار، بس ملف صغير وإكسل بيفتحه فورًا. وعند ١٠ مليون ١٣ دقيقة،
  وده **حقّه يتأجل** لأنه مش حجم ملفات محمد.
## DF-95 [O6 · الأداء] — فحص المراجعة (24 قاعدة) بيشتغل على الـUI thread بدون إلغاء
- الموضع: src/omni/ui/shell/assurance_screen.py:271، 581؛ src/omni/assurance/engine.py:1241-1267
- القياس: مقروء من الكود مش متشغّل: 24 استعلام على الجدول كله، متزامن، مفيش TaskRunner ولا إلغاء.
- الأثر على محمد: على 10 مليون صف ونواة واحدة الشاشة بتتجمد دقايق، ومش قادر يوقف الفحص.
- الحالة: مفتوح — مسجّل ١٢ ديسمبر ٢٠٢٦

## DF-96 [O7 · الأداء] — OCR بيفتح عملية Python جديدة لكل صفحة، والمحرك مش موصول بأي شاشة
- الموضع: src/omni/extract/workers.py:164؛ src/omni/extract/engine.py:143-173، 244
- القياس: قست استيراد numpy+pymupdf لوحده = 0.137 ث لكل عملية على الجهاز ده (أرضية؛ على exe مجمّد في ويندوز أعلى ومش متقاس). إن extract_document مش متنادى من أي مكان في src مقروء من الكود.
- الأثر على محمد: مسح 300 صفحة = 300 بداية عملية، والأهم إن مسح PDF مصوّر مش بيوصله OCR أصلاً من الشاشة.
- الحالة: مفتوح — مسجّل ١٢ ديسمبر ٢٠٢٦

## DF-97 [O8 · الأداء] — معالجة الدفعات بتفتح 4 ملفات كاملة في الرام في نفس الوقت
- الموضع: src/omni/batch/runner.py:108، 74
- القياس: مقروء من الكود مش متشغّل: ThreadPoolExecutor(max_workers=4)، وكل ملف بيمشي على load_table + profile_table (الملف كله، وبعدها unique على كل الصفوف).
- الأثر على محمد: 4 ملفات × 200 ميجا على ٢ جيجا = موت.
- الحالة: مفتوح — مسجّل ١٢ ديسمبر ٢٠٢٦

## DF-98 [O9 · الأداء] — كل استيراد CSV بيعمل تمريرة أنواع زيادة
- الموضع: src/omni/imports/service.py:1443؛ src/omni/storage/columnar.py:237
- القياس: مقروء من الكود مش متشغّل. قست مسح كامل عادي على 3 مليون صف = 0.15 ث (مسح بسيط، مش نفس الفحص)، فالتمريرة الزيادة صغيرة بس مالهاش لازمة.
- الأثر على محمد: وقت زيادة في كل فتح CSV من غير أي مكسب.
- الحالة: مفتوح — مسجّل ١٢ ديسمبر ٢٠٢٦

## DF-99 [O10 · الأداء] — فحص تحديد أنواع المبالغ بقى أبطأ 2.5 مرة، وبيتنفّذ تلات مرات في كل استيراد
- الموضع: src/omni/storage/columnar.py:258-283، 302-306، 228، 237؛ src/omni/imports/service.py:1443
- القياس: شغّلت نفس استعلام _money_columns قبل/بعد على 2 مليون صف / 114 ميجا / 4 أعمدة نصية: على الـCSV 4.58 و4.66 ث → 11.38 و11.44 ث، وعلى الـparquet 3.27 و3.35 ث → 7.44 و7.44 ث. الفرق ≈ +15 ث لكل 2 مليون صف، ولم أقِس إجمالي 10 مليون. التعبير بيتكرر 3-6 مرات في العمود، والفحص بيتنفّذ 3 مرات في الاستيراد.
- الأثر على محمد: فتح ملف محاسبي فيه أسماء حسابات ووصف بقى أبطأ بشكل محسوس، مع إن التعبير الجديد نفسه صح ومحتاجينه.
- الحالة: مفتوح — مسجّل ١٢ ديسمبر ٢٠٢٦

## DF-100 [DEP-1 · التبعيات والتراخيص] — PyMuPDF تحت AGPL-3.0 وبتشحن في منتج مغلق [مانع]
- الموضع: `pyproject.toml:50` · `packaging/requirements-win-build.txt:38` · `src/omni/reporting/pdf.py:83` · `packaging/omnianalyzer.spec:220-225`
- القياس: صفحة الحزمة على PyPI (قُرئت 2026-12-11) بتعلن `Dual Licensed - GNU AFFERO GPL 3.0 or Artifex Commercial License`. والمكتبة مستوردة في 6 ملفات بتشحن (`extract/pdf.py:14`، `extract/tables.py:16`، `extract/engine.py:17`، `extract/forms.py:9`، `extract/ocr.py:31`، `reporting/pdf.py:83`)، وقايمة `excludes` في الـspec مفيهاش `pymupdf`. (مقروء من الكود والـspec، مش متشغّل.)
- الأثر على محمد: أول نسخة يبيعها، المشتري من حقه يطلب كود البرنامج كله، أو يدفع ترخيص Artifex. لازم قراره: شراء ترخيص أو استبدال المكتبة.
- **القرار: (ب) استبدال** (محمد، 17 ديسمبر 2026): `pypdfium2` للعرض/التوليد، و`pypdf`+`pdfminer.six`
  للاستخراج، على مرحلتين، بشرط إن كل تستات الـPDF تعدّي ومفيش ميزة تتشال.
- **جرد التنفيذ (18 ديسمبر 2026، مقروء من الشجرة):** `fitz`/`pymupdf` مستوردة في **54 موضعًا** داخل
  **8 ملفات** بتشحن: `reporting/pdf_arabic.py` · `reporting/pdf.py` · `extract/tables.py` ·
  `extract/signatures.py` · `extract/pdf.py` · `extract/engine.py` · `extract/forms.py` · `extract/ocr.py`،
  وفي **28 ملف تست**. المكتبات البديلة **اتأكد إنها موجودة وتشتغل**: `pypdfium2 5.15.2` · `pypdf 7.4.1` ·
  `pdfminer.six 20260107` (اتسطّبت في `/tmp/deps_pdf` مش في بيئة البوابة، عشان مفيش خطر على البيئة الحالية).
- **خطة المرحلتين:** (١) التوليد/العرض في `reporting/pdf.py` و`reporting/pdf_arabic.py` على `pypdfium2`
  (رسم صفحة → صورة/تدفق، وقياس عرض النص العربي من الخط)؛ (٢) الاستخراج في `extract/*` على
  `pypdf` للنص والبنية و`pdfminer.six` للتخطيط والجداول، و`extract/ocr.py` بيرسم بـ`pypdfium2` ويسلّم
  لنفس محرك Tesseract (مفيش OCR جديد). كل مرحلة: تعديل + حارس + تشغيل تستات الـPDF + قياس أي فرق شكلي.
- **المرحلة (١) خلصت** (18 ديسمبر 2026): مسار التقارير (`reporting/pdf.py` و`reporting/pdf_arabic.py`)
  مبقاش فيهم أي استيراد لـPyMuPDF — بيقروا بـ`src/omni/reporting/pdf_reader.py` (جديد) على
  **`pypdf` 7.4.1** (BSD): `page_count` و`page_texts`. `pypdf` اتضاف في `pyproject.toml`
  و`packaging/requirements-win-build.txt`. الحارس: `tests/test_df100_reporting_reads_without_pymupdf.py`
  = **`4 passed`** (مفيش `pymupdf` في الملفين · قارئ بيقرا PDF من صفحتين ويرجّع نصهم · ملف مش PDF
  بيرمي رسالة مفهومة). تستات التقارير كلها عدّت على القارئ الجديد: `test_reporting_export` +
  `test_reporting_core` + `test_pdf_index_pages_are_distinct` + `test_pdf_text_layer_measurement` +
  `test_reporting_approval_flag` = **`61 passed`** (فهرس التقرير وترتيب العناوين بيتحسبوا من نص
  `pypdf` بنفس النتايج).
- **الباقي (المرحلة ٢):** `extract/pdf.py` · `extract/tables.py` · `extract/engine.py` · `extract/forms.py`
  · `extract/ocr.py` · `extract/signatures.py` — دول بيحتاجوا كمان **رسم** الصفحة لصورة، وده
  `pypdfium2` (Apache/BSD). لسه على PyMuPDF.
- **مواصفة التحويل (جرد دقيق، 18 ديسمبر 2026):** الـ6 ملفات بيستخدموا من PyMuPDF **12 عملية بس**،
  والبديل لكل واحدة:
  | العملية | العدد | البديل الحر |
  |---|---|---|
  | `.rect` (مقاس الصفحة) | 11 | `pypdfium2` (`page.get_size()`) |
  | `.page_count` | 6 | `pypdf` / `pypdfium2` |
  | `.get_text("words")` (كلمة + صندوقها) | 4 | `pdfminer.six` (`LTChar` → صندوق) |
  | `.get_pixmap(dpi, csGRAY)` (صورة الصفحة) | 4 | `pypdfium2` (`page.render(scale=…)`) |
  | `.widgets()` (حقول النماذج) | 3 | `pypdf` (`get_fields()` + `/Rect`) |
  | `.rotation` | 3 | `pypdfium2` (`get_rotation()`) |
  | `is_form_pdf` | 2 | `pypdf` (`/AcroForm` موجود؟) |
  | `.xref` (لكشف التوقيع) | 2 | `pypdf` (كائنات `/Sig` في الـtrailer) |
  | `.get_drawings()` (خطوط الجداول) | 2 | `pypdfium2` (`page.get_objects()` → المسارات) |
  | `.get_images(full=True)` | 2 | `pypdf` (`page.images`) |
  | `.metadata` | 1 | `pypdf` (`reader.metadata`) |
  | `.get_text("dict")` | 1 | `pdfminer.six` (تخطيط) |
  الخطوة الأولى للمرحلة دي: طبقة `src/omni/pdf/` بتوفّر نفس الـ12 عملية، وبعدها تحويل ملف ملف
  مع حارس لكل واحد. **مفيش ملف extract اتحوّل لحد الآن.**
- **الطبقة الجديدة (18 ديسمبر 2026):** `src/omni/pdf/` — الحد الوحيد اللي بيعرف مكتبة PDF، وكل
  دالة بتاخد **مسار ملف** مش كائن صفحة. المتاح دلوقتي: `page_count` · `page_size` · `page_rotation`
  · `is_form_pdf` · `form_fields` · `metadata` · `image_count` · `words` (كلمة + صندوقها بالنقاط)
  · `render_gray` (PNG رمادي بدقة الـdpi). الحارس: `tests/test_df100_pdf_layer_matches_pymupdf.py`
  = **`6 passed`** على PDF حقيقي: مقاس A4 بالنقاط (`595.28×841.89`) · كلمة `invoice` بصندوقها في
  الربع الأعلى · صورة PNG رمادية بعرض مضاعف عند 144 dpi · صورة مرسومة = صورة واحدة · ملف عادي
  مش نموذج · ملف مش PDF بيرمي رسالة مفهومة. `pypdfium2==5.15.2` و`pdfminer.six==20260107` اتضافوا
  في قايمة البناء، وmypy ليه override للنوعين (مفيش type stubs).
- **اتحوّل (18 ديسمبر 2026):** `extract/forms.py` — مبقاش فيه PyMuPDF، بيقرا من `omni.pdf`
  (`is_form_pdf` + `form_fields`)، والـengine بيمرّر **مسار الملف** بدل كائن المستند. اتضح في الطريق
  إن `pypdf.get_fields()` مابيرجّعش `/Rect` (الصندوق على تعليق الـwidget مش على قاموس الحقل)،
  فالصندوق والصفحة بيتقراوا من `/Annots`؛ وإن إحداثيات PDF من تحت لفوق، فاتحوّلت في الطبقة لنظام
  «من فوق لتحت» زي PyMuPDF مرة واحدة — والاختبار اللي بيسأل عن `bbox.y0 == 40` هو اللي كشف الفرق.
  الحارس: `test_df100_pdf_layer_matches_pymupdf.py` بقى **`7 passed`** (فيه لستة الملفات المتحوّلة)،
  و`test_p1_31_coordinates_on_every_path.py` + `test_extract_pipeline.py` = **`24 passed`**.
- **الطبقة اتكمّلت** (18 ديسمبر 2026): `drawings` (خطوط وأشكال متجهة بصندوقها، بنفس شكل
  `get_drawings()` اللي `tables.py` كان بيستناه) و`image_boxes` (مواضع الصور). الاتنين من
  `pdfminer.six` مش من pypdfium2 — `LTCurve`/`LTImage` بيدّوا النقط والصندوق جاهزين، والصور
  بتطلع جوه `LTFigure` فلازم المشي المتداخل. الحارس بقى **`8 passed`**: 3 خطوط مرسومة (٢ أفقيين)،
  وصورة واحدة في مكانها الصح.
- **اتحوّل كمان (18 ديسمبر 2026):** `extract/signatures.py` — كل الدوال بتاخد **مسار** بدل صفحة:
  حقول التوقيع من `read_form_fields` (`/FT` = `/Sig`)، والصور من `image_boxes`، والكلمات من
  `words`. `digitally_signed` بقى بيسأل: حقل توقيع ليه قيمة في `/V`؟ وفي الطريق اتضاف
  `PdfReadError` في الطبقة: أي فشل من المكتبات التلاتة بيتحوّل لنوع واحد، و`find_marks` بيرجّع
  `()` لملف مش مقروء بدل ما يرمي استثناء غير متوقع (ده اللي كان بيسقّط `test_extract_fuzz`).
  والحارس: `test_extract_signatures` + `test_extract_signature_wiring` = **`19 passed`**.
- **الباقي:** 4 ملفات لسه على PyMuPDF: `pdf` · `engine` · `tables` · `ocr`. **وحدّ مقيس** (18 ديسمبر
  2026): جرّبت تحويلهم فعليًا على نفس الطبقة، و`text_dict` رجّع بلوكات وسطور وقطع صح، لكن
  **تجميع السطور والبلوكات في `pdfminer` مش مطابق لتجميع PyMuPDF**، ومسار استخراج الحقول بيعتمد
  على التجميع ده: `test_the_invoice_items_are_found_with_the_face_the_build_ships` سقط بـ
  `KeyError: 'total'` (الحقل نفسه مبقاش يتلقط)، ومعاه 5 تستات في `test_extract_orientation`.
  يعني التحويل مش «استبدال دالة بدالة» — لازم الأول قياس تكافؤ للتخطيط (سطور/بلوكات/ترتيب)
  قبل ما الـengine يتنقل. رجّعت الملفات الأربعة للحالة الخضرا، والطبقة الجديدة
  (`text_dict` · `pages_info`) اتسابت لأنها مضافة ومتقاسة لوحدها (`9 passed`).
- **حد تاني ظهر في التشغيل** (18 ديسمبر 2026، تشغيل `50197661587`): السويت على ويندوز سقطت على
  **Timeout** جوه `pdfminer.pdftypes.decode` (فك ضغط zlib). السبب: `text_marks` كانت بتنده `words()`
  لكل صفحة، و`words()` بتفتح الملف وتمشي على الصفحات من الأول كل مرة، فملف من ألف صفحة بيتقرا
  ملايين المرات. اتصلح بـ `pages_words()` في الطبقة (مرور واحد على الملف يرجّع كلمات كل الصفحات)
  + كاش للملف في `extract/signatures.py`. محليًا: `test_extract_signatures` + `test_extract_signature_wiring`
  + `test_df100_pdf_layer_matches_pymupdf` = **`28 passed`**، و`test_pdf_thousand_pages` + `test_extract_pipeline`
  + `test_extract_fuzz` = **`40 passed, 1 xfailed`**.
- **ونفس العيب في مكان تاني** (18 ديسمبر 2026): `image_marks` كانت بتنده `image_boxes` لكل صفحة،
  و`image_boxes` بتفتح الملف وتمشي من أول صفحة كل مرة — و`_signature_fields` كانت بتقرا النموذج
  لكل صفحة كمان. على `nist-sp811-2008.pdf` (90 صفحة) قياس `find_marks` محليًا: **أكتر من 100 ثانية**
  (قطع الـtimeout)، وبعد `pages_image_boxes` + كاش للنموذج والمقاسات في `extract/signatures.py`:
  **7.59 ثانية و14 علامة**. السويت: `test_extract_dotted_leader_pages` + `test_extract_signatures` +
  `test_extract_signature_wiring` + `test_df100_pdf_layer_matches_pymupdf` = **`37 passed`**.
- الحالة: مفتوح — مسجّل 2026-12-12 · **قرار (ب) 17 ديسمبر · المرحلة (١) خلصت 18 ديسمبر · طبقة `omni.pdf` جاهزة**

## DF-101 [DEP-2 · التبعيات والتراخيص] — التزامات Qt/LGPL مش منفّذة في اللي بيتوزّع [مانع]
- الموضع: `packaging/requirements-win-build.txt:48` · `packaging/installer.nsi:25-28` · `packaging/omnianalyzer.spec` (قايمة `datas`)
- القياس: بحث نصي على `src` و`packaging` عن LGPL/GPL/AGPL = **0 نتيجة**. قايمة `datas` في الـspec مفيهاش أي ملف ترخيص، والمثبّت فيه 4 صفحات (`directory`, `instfiles`, `uninstConfirm`, `instfiles`) ومفيش صفحة ترخيص، ومفيش شاشة «حول» في `src`. ترخيص الحزمة على PyPI: `LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only`. (مقروء، مش متشغّل.)
- التبعية التانية اللي بتشحن: `python-bidi==0.6.12` كمان LGPL، وبتتستورد في مسار الـPDF العربي (`reporting/pdf_arabic.py`). مفيش استبدال ممكن ليها، فالمطلوب الإشعار وإتاحة المصدر زي Qt بالظبط.
- الأثر على محمد: LGPL مسموحة في منتج مغلق بس بالإشعار ونص الترخيص وإمكانية استبدال Qt، وتلاتتهم مش موجودين.
- **اتصلح** (18 ديسمبر 2026): التلاتة موجودين. `docs/legal/THIRD-PARTY-NOTICES.txt` بيفتح بإشعار
  عربي بيسمّي Qt/PySide6 (LGPL-3.0) وpython-bidi (LGPL-2.1)، وفيه سطر الاستبدال بالحرف:
  «مكتبات Qt في مجلد اسمه `PySide6` جنب ملف التشغيل… استبدل الملفات هناك وافتح البرنامج تاني —
  مفيش إعادة بناء ومفيش مفتاح»، وبعده **نص LGPL-3.0 كامل** ونص **GPL-3.0 كامل** (اللي الـLGPL-3
  بتحيل عليه) من `gnu.org` محفوظين في `docs/legal/`. الملف بيتحزّم جنب ملف التشغيل
  (`packaging/omnianalyzer.spec` → `datas`)، وشاشة «التراخيص» جوه البرنامج
  (`src/omni/ui/licenses_ui.py`) بتقراه من هناك، وقايمة «مساعدة» ← «التراخيص» بتفتحها.
  الحارس: `tests/test_df101_licences_screen.py` = **`4 passed`** — بيرفض إن الشاشة تفتح بنص
  فاضي أو إن زرار «التراخيص» مايفتحش الشاشة (كونترول سلبي: النص بيتبدّل فورًا لو الشاشة اتغيّرت).
  الصورة: `df101-licences-980x620.png`.
- ملاحظة مقصودة: صفحة ترخيص في مثبّت NSIS **مش** مضافة — قرار محمد (أ) طلب الشاشة والنص
  والإشعار، والمثبّت شغال (DF-194) ومش هيتلمس من غير سبب.
- الحالة: اتصلح — 18 ديسمبر 2026

## DF-102 [DEP-3 · التبعيات والتراخيص] — مفيش نصوص تراخيص بتشحن مع أي حزمة [مانع]
- الموضع: `packaging/omnianalyzer.spec:34-60` · `packaging/installer.nsi:25-28`
- القياس: قايمة `datas` بتاعت الـspec اتراجعت سطر بسطر: صفر مدخل LICENSE/COPYING/OFL/NOTICE. والمثبّت بينسخ `dist\OmniAnalyzer\*` زي ما هو. (مقروء، مش متشغّل.)
- الأثر على محمد: pyarrow وTesseract وopencv (Apache) وnumpy وpandas (BSD) وعشرات MIT بيشحنوا بلا الإشعار المطلوب. أرخص بند يتصلّح: ملف واحد في مجلد التثبيت.
- **اتصلح** (18 ديسمبر 2026): `scripts/gen_third_party_notices.py` بيولّد الملف من
  `packaging/requirements-win-build.txt` (36 حزمة مثبّتة) + نصوص التراخيص اللي جوه كل حزمة
  مثبّتة على جهاز التوليد. الناتج `docs/legal/THIRD-PARTY-NOTICES.txt` = **16,771 سطر · 815,258 بايت**،
  وفيه قسم لكل حزمة باسمها وإصدارها المثبّت وترخيصها ونص ترخيصها (opencv وpyarrow وpandas وduckdb…)،
  والحزم اللي مش شايحة ملف ترخيص جوّاها (PySide6-Essentials وshiboken6) بيقول كده وبيحوّل على نص
  LGPL/GPL الكامل في آخر الملف. `pyinstaller` مش مثبّتة على جهاز التوليد فقسمها بيقول كده بالحرف.
  الحارس: `tests/test_df102_third_party_notices_are_generated.py` = **`5 passed`** — بيقارن الملف
  بالناتج المولّد سطر بسطر، وبيرفض أي حزمة من قايمة البناء مش في الملف، وبيتأكد إن الملف جوه الحزمة
  (`spec`). كونترول سلبي: شيلت سطر الـspec → `1 failed`، وغيّرت إصدار pyarrow في الملف → `2 failed`.
- الحالة: اتصلح — 18 ديسمبر 2026

## DF-103 [DEP-4 · التبعيات والتراخيص] — `docs/sources` كله بيتحزّم، وجوّاه وثيقة GPL ونص AICPA محمي [مانع]
- الموضع: `packaging/omnianalyzer.spec:59` · `src/omni/fiscal/integrity.py:77`
- القياس: `du -sb docs/sources` = **10,566,587 بايت** (القياس على 84b3705؛ كان 9,434,458 على رأس أقدم) بتتحزّم كاملة، والبرنامج بيقرأ `source-manifest.json` بس. جوّاها: `spc-cran-sixsigma-shewhart-constants.pdf` (vignette حزمة CRAN SixSigma، وصفحة CRAN بتعلن `License: GPL (>= 2)`، قُرئت 2026-12-11)، و`aicpa-mus-appendix-c.txt` (نص AICPA Audit Guide من viewpoint.pwc.com)، و`spc-mit-2-810-control-chart-constants.pdf` (جدول كورس MIT 2.810 ومكتوب جوّاه "ref : AIAG manual for SPC").
- الأثر على محمد: بيبيع منتج مغلق وجوّاه وثيقة GPL ونص محمي بحقوق AICPA. الحل: يتحزّم `source-manifest.json` لوحده.
- **اتصلّح** (17 ديسمبر 2026): `packaging/omnianalyzer.spec` بقى يشحن **`docs/sources/source-manifest.json`
  بس** بدل المجلد كله (١٠٫٥ ميجا). البرنامج مش بيقرا غيره: `fiscal/integrity.py:84` بيفتح المانيفست،
  و`fiscal/taxcase.py` لو مالقاش الملف بيتحسب البصمة من ملف الـpack نفسه (مسار صحيح، مش فشل).
  الحارس: `tests/test_df103_only_the_manifest_ships.py` = **`3 passed`** — بيرفض أي مدخل بيحزّم المجلد
  كله، ويتأكد إن المانيفست لسه في الحزمة وإنه موجود في الشجرة. `test_packaging_completeness.py` =
  `8 passed` بعد التغيير.
- الحالة: اتصلح — 17 ديسمبر 2026

## DF-104 [DEP-5 · التبعيات والتراخيص] — `psutil` مستخدمة وغير معلنة، فحماية الذاكرة مقفولة على ويندوز [مانع]
- الموضع: `src/omni/storage/budget.py:422` و`:504` · `src/omni/storage/budget.py:301-310` · `src/omni/ui/window.py:226`
- القياس: `import psutil` جوّه `try` في موضعين، ومش موجودة في `pyproject.toml` (الوحيد `:367` وهو override لـmypy مش اعتمادية) ولا في `requirements-win-build.txt`. البديل `/proc/self/statm` مش موجود على ويندوز، فـ`rss_probe()` بترجّع 0، و`level()` بتعتبر 0 = `ok`. (مقروء من الكود مش متشغّل على ويندوز.)
- الأثر على محمد: الميزة اللي بيبيعها (ملفات ضخمة على لابتوب عادي) مش شغالة على جهازه، لأن البرنامج مش حاسس بالرام اللي بياخدها.
- **اتصلّح جزئيًا** (17 ديسمبر 2026): `psutil>=5.9,<8` بقت اعتمادية معلنة في `pyproject.toml`،
  ومثبّتة `psutil==7.2.2` في `packaging/requirements-win-build.txt` (نفس النسخة اللي الاختبارات
  اشتغلت عليها هنا: `psutil 7.2.2`). الحارس: `tests/test_df104_psutil_is_declared.py` = **`4 passed`** —
  بيرفض الحزمة لو `psutil` اتشالت من `dependencies` (الكونترول السلبي: شيلت السطر → `1 failed`)،
  وبيتأكد إن `rss_probe()` بترجّع رقم أكبر من صفر، وإن `level()` بتتغيّر مع القراءة
  (`95/100` ميجا = `hard`، `1/100` = `ok`).
- **التحذير المرئي** (17 ديسمبر 2026): `pressure_note()` في `storage/budget.py` بترجّع جملة
  لكل مستوى (`ok` = فاضي)، و`MainWindow.set_memory_note` / `refresh_memory_note` بيحطوها في
  شريط الحالة كـwidget دايم، ومؤقّت 5 ثواني بيقرا الضغط من `manager_for()`. النص عند `hard`:
  «تقدر تفتحه على مسؤوليتك — مفيش حاجة مقفولة — أو تقفل ملف تاني الأول»، وعند `soft`:
  «بيبطّأ التحميل عشان ميزنقش الجهاز». الحارس: `tests/test_df104_memory_warning_not_refusal.py`
  = **`6 passed`** — بيرفض أي كلمة رفض في النص، وبيتأكد إن نافذة حقيقية عند أقصى ضغط لسه
  بتعرض صفوفها (`rowCount() == 12`) وكل تبويباتها. كونترول سلبي: غيّرت نص `hard` لـ«ممنوع
  تفتحه» → `2 failed`، ورجّعت النص.
- صورة القياس: `df104-memory-warning-1356x847.png` (النافذة كاملة) و`df104-statusbar.png`
  (الشريط مكبّر) — السطر ظاهر والجدول زي ما هو.
- الحالة: اتصلح — 17 ديسمبر 2026

## DF-105 [DEP-6 · التبعيات والتراخيص] — خطوط Cairo وTajawal من غير نص OFL
- الموضع: `src/omni/ui/assets/theme/assets/fonts/` · `packaging/omnianalyzer.spec:40`
- القياس: المجلد فيه 5 ملفات ttf وصفر ملف نصي؛ `find` على المجلد لـ`*.txt`/`*.md` = 0. والخطين هما اللي الواجهة بتستخدمهم (`src/omni/ui/b_theme.py:89`). IBM Plex عنده نصه (`src/omni/ui/fonts/OFL-plex-sans.txt`). (مقروء، مش متشغّل.)
- الأثر على محمد: OFL بتطلب إن نص الترخيص يسافر مع الخط، والخطين دول بيشوفهم كل مستخدم.
- الحالة: اتصلح — ٣٠ ديسمبر ٢٠٢٦. اتكتب `OFL-cairo.txt` و`OFL-tajawal.txt` جنب الخطوط في `src/omni/ui/assets/theme/assets/fonts/`، ونص الترخيص نفسه هو OFL 1.1 اللي بيشحنه IBM Plex (`src/omni/ui/fonts/OFL-plex-sans.txt`)، وسطر الحقوق في كل ملف **مقروء من name table بتاع الخط نفسه** مش مكتوب بالإيد: Cairo «Copyright 2009 The Cairo Project Authors (https://github.com/Gue3bara/Cairo)»، وTajawal «(c) 2017 by Boutros International. All rights reserved.». الحارس: `tests/test_fonts.py::test_every_theme_font_carries_its_licence_text` — `5 passed in 1.31s`، والضابط السالب: شيلت `OFL-tajawal.txt` → التست سقط بـ`AssertionError` على `test_fonts.py:51`؛ رجّعته → `5 passed`. الحزمة: `packaging/omnianalyzer.spec:76` بيشحن المجلد كله كـdata، فالنصين بيسافروا مع الخطوط من غير تغيير في البناء.

## DF-106 [DEP-7 · التبعيات والتراخيص] — تقرير التراخيص اللي بيشحن بيتولد من بيئة تطوير، مش من بيئة البناء
- الموضع: `docs/sources/gen_licenses.py:15` · `packaging/omnianalyzer.spec:59`
- القياس: `SITE = ".venv/lib/python3.12/site-packages"` والهيدر بيقول التثبيت `-e .[dev]`. عدّيت جدول `docs/sources/licenses.md`: **98 صف**، فيهم pytest وmypy وruff وhypothesis (مش بتشحن)، ومفيهوش سطر لـPySide6 (82 ميجا ويل، أكبر مكوّن بيشحن). (مقروء، مش متشغّل.)
- الأثر على محمد: الورقة اللي المفروض تتعرض على مشتري غلط في الاتجاهين.
- الحالة: مفتوح — مسجّل 2026-12-12

## DF-107 [DEP-8 · التبعيات والتراخيص] — مفيش lock ولا hashes، و31 من 64 حزمة مش مثبّتة عند حد
- الموضع: `packaging/requirements-win-build.txt` · `packaging/build-win.ps1:64` · `docs/dependencies.md:34` و`:40`
- القياس: ملف التثبيت فيه 31 اسم؛ الشجرة الفعلية 64 حزمة (حسبتها من PyPI على نسخ ويندوز cp312 في 2026-12-11)، منها **31 مش مثبّتة**، وأكبر واحد مش مثبّت `pillow` اللي بيتحلّ لـ13.0.0 بينما التقرير بيقول 11.3.0. مفيش ملف lock في الشجرة، والتثبيت بـ`--only-binary=:all:` من غير `--require-hashes`.
- الأثر على محمد: نسختين بفارق شهر ممكن يبقوا كود مختلف، ومش هيقدر يعيد بناء نفس النسخة اللي باعها.
- الحالة: مفتوح — مسجّل 2026-12-12

## DF-108 [DEP-9 · التبعيات والتراخيص] — مسارين بناء ليهم مخرَجين مختلفين
- الموضع: `.github/workflows/build-windows.yml:24` و`:247` · `.github/workflows/windows.yml` (خطوة تثبيت التبعيات + Inno) · `packaging/build-win.ps1:64`
- القياس: `build-windows.yml` بينزّل `pip install -e ".[ui]"` (نطاقات مفتوحة) ويحزّم بـNSIS؛ `windows.yml` بينزّل `requirements-win-build.txt` ويحزّم بـInno. والـmetapackage `PySide6` بقى بيسحب `PySide6-WebEngine` (132.0 ميجا ويل ويندوز) و`PySide6-Pdf` (3.0) و`PySide6-Addons` (40.5) حسب PyPI في 2026-12-11، و`excludes` بتشيل موديول واحد بس (`packaging/omnianalyzer.spec:225`).
- الأثر على محمد: «النسخة» مش حاجة واحدة؛ على حسب السكربت اللي اتشغّل، المثبّت ممكن يزيد 175 ميجا مكتبات مش مستخدمة.
- الحالة: مفتوح — مسجّل 2026-12-12

## DF-109 [PKG-1 · البناء والتغليف] — مسارات حزم الدخل والليدجر ببادئة `src/` مش بتتحل في المبنية [مانع]
- الموضع: src/omni/fiscal/integrity.py:43-44 · :63-73 · :75 · packaging/omnianalyzer.spec:55 · src/omni/core/frozen.py:56-77
- القياس: محاكاة لشكل `_internal` بنفس destinations الـspec (مش exe): `config/packs/eg-vat-2026.json` = موجود، `src/omni/fiscal/data/eg-income-2026.json` = مش موجود، `omni/fiscal/data/eg-income-2026.json` = موجود. يعني 2 من 5 حزم + `pack-ledger.json` مش بيتحلّوا في المبنية، واللوج بيقول `packs: tax 3/5` بدل 5/5. مقروء من الكود + محاكاة مسارات، مش متشغّل.
- الأثر على محمد: تقرير سلامة الحزم الضريبية في النسخة اللي هيسلّمها بيقول إن حزمتين ناقصين وهما متحزمين فعلًا، فأي تشخيص ليه بيبدأ من معلومة غلط.
- الحالة: مفتوح — مسجّل 2026-12-12

## DF-110 [PKG-2 · البناء والتغليف] — مجلد `docs/signoff` مش بيتحزم، فالحزم بتظهر «غير مراجَع» [مانع]
- الموضع: src/omni/assurance/signoff.py:65 · packaging/omnianalyzer.spec:58-59 · src/omni/ui/shell/month_end_screen.py:162-169 · src/omni/ui/shell/assurance_screen.py:331-342
- القياس: في نفس شجرة المحاكاة `(bundle/'docs/signoff').exists()` = False، والبديل `_internal/omni/signoff` مش موجود كمان. الـspec بيحزم `docs/sources` بس. مقروء من الكود + محاكاة مسارات، مش متشغّل.
- الأثر على محمد: في النسخة المبنية كل حزمة متراجَعة بتطلع للعميل مكتوب عليها «غير مراجَع»، يعني البرنامج بيقول كلام غلط عن حالة مراجعة نفسه.
- الحالة: اتصلح — ٣٠ ديسمبر ٢٠٢٦. الـspec بيشحن المجلد فعلًا: `packaging/omnianalyzer.spec` فيه `(str(ROOT / "docs" / "signoff"), "docs/signoff")` (دخل في `d1f1491`)، و`signoff.root()` بيسأل الـbundle عن `docs/signoff` **الأول** — يعني التسمية في الـspec هي نفس المسار اللي الكود بيدوّر عليه. الحارس الجديد `tests/test_the_bundle_carries_its_signoff_records.py` (٣ تستات): الـspec بيشحن السطر، والمجلد فيه تسجيلات مش فاضي، و`root()` بيلاقي `<bundle>/docs/signoff`. والضابط السالب: علّقت سطر الـspec → التست سقط؛ رجّعته → عدّى (والحارس بيقرا السطر بالبداية عشان سطر معلّق مايتقريش كإنه شاحن). **اللي مش متحقّق:** مش متأكد من جوه exe مبني — محتاج رن بناء.

## DF-111 [PKG-3 · البناء والتغليف] — دليل بناء ويندوز بيقف عند PyInstaller: مفيش خطوة Tesseract [مانع]
- الموضع: packaging/omnianalyzer.spec:74-85 · packaging/WINDOWS-BUILD-STEPS.md:7-15 · :26-36 · packaging/build-win.ps1:55-70
- القياس: مقروء من الكود مش متشغّل. الـspec بيرفع SystemExit لو `vendor/tesseract` مش موجود، والمجلد مش في الشجرة، والدليل مبيذكرهوش خالص، والسكربت مش بيفحصه قبل تنزيل ~150 ميجا من PySide6. (الـCI بيعمل الـvendor في وظيفة منفصلة: .github/workflows/windows.yml:150-214.) وفي نفس الدليل: `type COMMIT` (:19-24) بيفشل لأن الملف مش في الحزمة (.gitignore:17)، والنسخة المتوقعة 0.1.0 (:64) والشجرة 0.1.7 (src/omni/__init__.py:22).
- الأثر على محمد: لو بنى بنفسه بالدليل ده هيوصل لآخر خطوة ويقف، وبعدها هيفتكر إن الحزمة نفسها غلط مش إن خطوة ناقصة.
- الحالة: مفتوح — مسجّل 2026-12-12

## DF-112 [PKG-4 · البناء والتغليف] — ميزانية الذاكرة بتتحسب من ملفات لينكس، فبتنزل لـ1 جيجا على ويندوز
- الموضع: src/omni/storage/budget.py:500-520 · :267 · src/omni/ui/window.py:226-232 · src/omni/ui/grid.py:499-514
- القياس: مقروء من الكود مش متشغّل. `manager_for()` بيجرّب psutil وإلا `/proc/meminfo`، وpsutil مش في pyproject ولا في packaging/requirements-win-build.txt (grep = 0)، فالمجموع 0 والحد بيرجع 1024 MiB، وDuckDB بياخد 512 ميجا (window.py:230)، والشبكة بتقرا 25% من الدفعة وبتطرد نص الكاش عند 92% من الجيجا.
- الأثر على محمد: نفس الملف اللي بيجري سريع على جهاز التطوير هيبقى بطيء ويرشح على ويندوز، من غير أي رسالة تقول ليه.
- الحالة: مفتوح — مسجّل 2026-12-12

## DF-113 [PKG-5 · البناء والتغليف] — مثبتين بقواعد صلاحيات متعاكسة، والموثّق محتاج أدمن
- الموضع: packaging/installer.nsi:20-22 · .github/workflows/windows.yml:576-584 · src/omni/desktop.py:339
- القياس: مقروء من الكود مش متشغّل. الـNSIS بيركّب في `$PROGRAMFILES64` بـ`RequestExecutionLevel admin`، والـInno بيركّب `{autopf}` بـ`PrivilegesRequired=lowest` (وهو اللي اتقاس في BUILD-RECORD:48-50). والتحديث الذاتي بيكتب جنب الـexe (desktop.py:339)، فمع الـNSIS بيفشل والفشل بيتسجل في اللوج بس (desktop.py:377-385).
- الأثر على محمد: لو سلّم نسخة الـNSIS، مكتب بأكونت مش أدمن مش هيعرف يثبّتها، والتحديث مش هيشتغل عند حد من غير ما حد يعرف.
- الحالة: مفتوح — مسجّل 2026-12-12

## DF-114 [PKG-6 · البناء والتغليف] — النسخة المدفوعة مفيهاش مفتاح المزوّد، وبديله مجلد المستخدم [مانع للنسخة المدفوعة]
- الموضع: src/omni/commercial/activation.py:205 · :218-224 · packaging/build-win.ps1:74-80 · packaging/omnianalyzer.spec:60-65
- القياس: `src/omni/commercial/trusted_keys` مش موجود في الشجرة (ls = No such file)، فـ`load_trusted_keys` بيرجع مجموعة فاضية إلا لو المستخدم حط المفتاح في مجلد الحالة أو متغير بيئة. الـspec بقى بيحزم المجلد لو موجود، والسكربت بقى بيحذّر بصوت عالي. مقروء من الكود مش متشغّل.
- الأثر على محمد: أي نسخة تجارية يبعها مش هتقدر تتحقق من ترخيص، والطريق الوحيد إنه يحط المفتاح في مكان المشتري بيقدر يكتب فيه، يعني يقدر يوقّع ترخيص لنفسه.
- الحالة: مفتوح — مسجّل 2026-12-12

## DF-115 [PKG-7 · البناء والتغليف] — الـexe مفيهوش أيقونة ولا بيانات نسخة
- الموضع: packaging/omnianalyzer.spec:247
- القياس: `icon=None` ومفيش `version=`، و`find . -iname "*.ico"` = صفر ملف. مقروء من الكود مش متشغّل.
- الأثر على محمد: أيقونة PyInstaller الافتراضية في التسك بار والاختصار، وخصائص الملف فاضية، والـSmartScreen/AV بيقسّى على باينري غير موقّع ومن غير ميتاداتا.
- الحالة: اتصلح — ٣٠ ديسمبر ٢٠٢٦. الأيقونة `packaging/omnianalyzer.ico` (٧ طبقات: 16 · 24 · 32 · 48 · 64 · 128 · 256)، والـspec بقى `icon=str(_ICON)` و`version=str(_VERSION_FILE)`. النسخة بتتقري من `src/omni/__init__.py` وقت البناء، فالرقم اللي في خصائص الملف = `omni.__version__` من غير تعديل يدوي. الحارس `tests/test_the_exe_carries_an_icon_and_a_version.py` (٣ تستات) بيقرا **الـspec** مش القرص: بيرفض `icon=None`، وبيتأكد إن `version=` موجود، وبيشغّل دالتين الـspec نفسهم ويتأكد إن الناتج = `omni.__version__`. الضوابط السالبة: `icon=None` → سقط؛ شيل `version=` → سقط؛ والرجوع → `3 passed`. والـspec بيتصرّف (`py_compile`) بعد التعديل. **العلامة:** «O» بخط Cairo Bold أبيض على `#0F2C49` (لون الـsidebar الغامق) — بصّ عليها محمد وأبوي قبل ما تتحفظ، وكل طبقة مرسومة بمقاسها عشان الـ16 تفضل تخينة. **اللي مش متحقّق:** الأيقونة والنسخة مش متشافين في exe مبني — محتاج رن بناء.

## DF-116 [PKG-8 · البناء والتغليف] — كل تشغيل بيسيب مجلد عينة في %TEMP%
- الموضع: src/omni/desktop.py:238
- القياس: `tempfile.mkdtemp(prefix="omni-sample-")` من غير atexit ولا تنضيف، فنفس المسار بيتكرر كل تشغيل. مقروء من الكود مش متشغّل.
- الأثر على محمد: مجلدات صغيرة بتتراكم في Temp مع كل فتح للبرنامج، ومحدش هيلاحظها غير لما يفتح المجلد.
- الإصلاح: `_sample_directory()` في `desktop.py` بيسجّل `shutil.rmtree(..., ignore_errors=True)` مع `atexit`، فالمجلد بيتشال لما البرنامج يقفل بدل ما يتراكم مجلد مع كل تشغيل.
- تست: `tests/test_desktop.py::test_the_sample_folder_is_removed_when_the_program_exits` (بيمسك التسجيل نفسه: الدالة، المسار، و`ignore_errors`).
- الحالة: اتصلح — 13 ديسمبر 2026

## DF-117 [REG-1 · السجل] — جدول حالات السجل بيعلن أرقام مش موجودة في صفوفه [مانع]
- الموضع: `docs/register/OMNI-PROMPTS-REGISTER-370-items.md:20-25` (الجدول) و`:27` (الملاحظة) مقابل الصفوف `:475` P17-15، `:492` P18-02، `:516` P19-15، `:542` P21-09، `:545` P21-12، `:546` P21-13، `:555` P21-22، `:565` P21-32، `:595` P21-62، `:596` P21-63، `:441` P15-13.
- القياس: عدّاد بايثون على الصفوف في `d1f656f` طلّع **خلص 315 · جزئي 18 · ناقص 1 · لم يُختبر 6 · قاعدة 29 · مرفوض 2 = 370**، والجدول بيقول **304 · 22 · 2 · 10 · 30 · 2**. الصف الوحيد اللي اتغيّر في الـdiff هو P1-46 (`:136`). وكمان جدول ملخص البرومبتات لسه قديم (`:65` بيعطي P18 ثلاثة خلص، والصح اتنين).
- الأثر على محمد: السجل هو مرجعيته، والرقم اللي هيقراه في الجدول مش موجود في الملف نفسه، والملاحظة اللي تحت الجدول بتقول إن 11 صف نزلوا وهم لسه زي ما هما.
- **اللي ناقص:** الهيدر بقى بيتولد من السكربت، بس **التست اللي الإدخال ده بيقول عليه مش موجود**:
  دوّرت في `tests/` على `register_inventory` وعلى اسم السجل — مفيش أي تست بيقارن الهيدر بعدّ الصفوف.
  الموجود سكربت (`scripts/register_inventory.py --write`) بيكتب الأرقام، وده مش حارس.
  **الناقص:** تست بيشغّل العدّ ويقارنه بالهيدر. العايق إن `collected_nodes()` بينادي
  `pytest --collect-only` على الشجرة كلها وبيعدّي دقيقتين (قِسته: الأمر اتقطع عند 118 ثانية)،
  فالتست محتاج كاش أو قايمة مجموعات محفوظة قبل ما يدخل السويت. مسجّل 2026-12-12، اتفتح تاني 13 ديسمبر 2026.

- **الحالة: اتصلح** (12 ديسمبر 2026, كوميت `8c0d814`) — هيدر الجدول بقى من عدّ سكريبت على الصفوف: **304 خلص · 23 جزئي · 1 ناقص · 10 لم يُختبر · 30 قاعدة · 2 مرفوض = 370**، والملاحظة اللي تحته بتقول إن الهيدر بيتبع الصفوف.
## DF-118 [REG-2 · السجل] — مثبت عربي/إنجليزي مكتوب «خلص» والمثبت إنجليزي بالكامل [مانع]
- الموضع: `docs/register/OMNI-PROMPTS-REGISTER-370-items.md:492` (P18-02 = خلص) · `packaging/wix/OmniAnalyzer.wxs:10,32` · `packaging/wix/OmniAnalyzer-peruser.wxs:10,32` · `packaging/COMMERCIAL-INTEGRATION.md:349`
- القياس: مقروء من الكود مش متشغّل. المثبتين `-culture en-US` و`Language="1033"`، و`find` على الشجرة كلها ملقاش أي `ar-SA.wxl`، و`packaging/wix` فيه 3 ملفات بس (`OmniAnalyzer.wxs`، `OmniAnalyzer-peruser.wxs`، `license.rtf`). والمستودع نفسه بيقول في `COMMERCIAL-INTEGRATION.md:349` إن واجهة المثبت إنجليزية والترجمة الكاملة تحتاج `ar-SA.wxl` و«خارج نطاق هذه الجولة».
- الأثر على محمد: هيوزّع مثبت إنجليزي على عملاء عرب، والسجل بيقول البند ده منتهي.
- الحالة: مقفول — **البند بيوصّف مسار مش بيُسلَّم** (٣١ ديسمبر ٢٠٢٦). المثبت اللي بيتسلّم هو **NSIS** (`packaging/installer.nsi`)، وفيه `!insertmacro MUI_LANGUAGE "Arabic"` مع `"English"`، وشاشة اختيار لغة، وبيقرا `/LANG=` من سطر الأوامر. ورن تسليم 0.1.56 (`52698689604`) جوب `installer` فيه الخطوة **«Prove the installer's own Arabic text is really in the file» = success**، ومعاها التثبيت الصامت والتشغيل والإزالة. يعني المثبت اللي محمد بيبعته **بيطلع عربي** ومُثبت بالدليل. أما `packaging/wix/*.wxs` (الإنجليزية) فمفيش أي وركفلو بيبنيها — `rg 'wix|makensis' .github/workflows` مابيلاقيش غير NSIS. فالسجل بيقول P18-02 «خلص» عن المثبت الصح. **اللي فاضل قرار مش عيب:** مجلد `packaging/wix` ميت ومستحق يتشال.

## DF-119 [REG-3 · السجل] — الشغل الليلي والسوك: السجل بيقول فحص + سوك + بنشمارك، والموجود فحص بس
- الموضع: `.github/workflows/nightly.yml:18,49` · `docs/register/OMNI-PROMPTS-REGISTER-370-items.md:555` (P21-22 = خلص) و`:441` (P15-13 = جزئي) · المطلوب في `SPEC.md:45`
- القياس: مقروء من الكود مش متشغّل. `nightly.yml` كله 49 سطر وجوب واحد اسمه `fuzz` (`:18`) وخطوة pytest واحدة (`:49`)؛ مفيش جوب سوك ولا جوب بنشمارك ولا مقارنة بالـbaseline. والسجل نفسه في `:717` بيقول إن السوك 24 ساعة «لم يُختبر، مش خلص».
- الأثر على محمد: لو البرنامج بدأ يبطأ أو ياكل ذاكرة مع الاستخدام الطويل، مفيش حاجة بترن جرس، وهو اللي طالب السوك والبنشمارك الليلي بنفسه.
- إعادة قياس (1 يناير 2027) — **البند مش بيتكرر:** `nightly.yml` فيه أربع جوبات: `fuzz` · `benchmarks` (بيقيس، بيحفظ الـartifact، وبيقارن بالحدود) · `soak-smoke` (عشر دقايق) · `soak-24h` (self-hosted، [self-hosted, linux, soak])، والكرون يومي 02:17 + سبت 03:23. و`soak-windows.yml` أسبوعي (اتنين 04:00) للـ`reporting-libreoffice` و`session-windows`.
- الحارس: `tests/test_ci_doc_names_the_jobs_it_claims.py` — كل وركفلو مذكور في `CI.md` لازم يكون موجود، وجوباته في الجدول لازم تكون **بالضبط** الجوبات اللي في `jobs:` في الملف. الضابط السلبي: شلت `soak-24h` من صف الليلية في `CI.md` → التست سقط.
- اللي مش متحقّق: جوب `soak-24h` بيتخطّى على مشغّل ويندوز (محتاج مشغّل `soak` لينكس)، ورن السوك الأسبوعي الحقيقي لسه ما جاش (مجدول 2027-01-04).
- الحالة: اتصلح — 1 يناير 2027

## DF-120 [REG-4 · السجل] — صور ذهبية للواجهة وصور RTL: مش موجودة
- الموضع: `scripts/capture_shell.py:26-28` · `tests/test_ui_screenshots.py:16-22` · `docs/register/OMNI-PROMPTS-REGISTER-370-items.md:475` (P17-15 = خلص) و`:516` (P19-15 = خلص)
- القياس: مقروء من الكود مش متشغّل. `THEMES = ("light", "dark")` بس (الثيم عالي التباين مش بيتصوّر)، ومفيش أي `setLayoutDirection` في مسار التصوير، والاختبار بيتأكد إن فيه PNG اتكتب وحجمه أكبر من 1 كيلو وبس. و`tests/golden` فيه 10 ملفات: 9 صور رسوم بيانية و`report_golden.json`، مفيش ولا صورة واجهة، وكلمة `golden` مش موجودة في أي `tests/test_ui_*.py`.
- الأثر على محمد: أي كسر في شكل الشاشات بيمر من غير ما حد يلاحظ، ومفيش صورة واحدة تثبت إن الواجهة بتترسم صح بالعربي RTL.
- **إعادة قياس ٣٠ ديسمبر ٢٠٢٦:** `scripts/check_baseline.py` بيسرد أربع صور ذهبية
  ناقصة أو متغيّرة بالاسم: `tests/golden/shell/posix/home-light.png` ·
  `tests/golden/shell/win32/home-light.png` · `tests/golden/shell/posix/home-dark.png` ·
  `tests/golden/shell/win32/home-dark.png`. التوليد له أداة (`goldens-windows.yml` بـ
  `regen=true`)، بس الصور دي قرار بصري مش رقم، فمحتاجة عين قبل ما تتحفظ كمرجع.
- **إعادة قياس ٣١ ديسمبر ٢٠٢٦ — الصور موجودة، والبصمات هي اللي كانت قديمة.** الأربعة
  موجودين فعلًا، و`sha256` بتاعهم **مش** اللي في `tests/BASELINE.json`، فالسكربت كان بيقول
  «Missing or changed golden» عن ملفات سليمة. السبب: الصور اتولّدت من جديد في `fc906f9`
  (شريط ١٢ بكسل) و`81ee55c` (رن `51810065355`) من غير ما البصمات تتحدّث. **بصّيت على
  `tests/golden/shell/win32/home-light.png` بالعين:** 1356×847، شريط + سايدبار + شاشة رئيسية
  + جدول بأرقام وترويسات عربية + تذييل — صورة كاملة مش مقصوصة. فحدّثت البصمات الأربعة،
  و`python scripts/check_baseline.py` مابقاش بيشتكي من أي صورة ذهبية.
- **إعادة قياس ١ يناير ٢٠٢٧ — ثيم عالي التباين بقى بيتصوّر كمان:** `THEMES` في
  `scripts/capture_shell.py` كان `("light", "dark")` بتعليق إن ستايل عالي التباين «مش
  مبني» — والستايل موجود (`omnianalyzer-b-high_contrast.qss`) والمحرك بيرسمه. بقى
  `("light", "dark", "high_contrast")`، فالتصوير بيطلّع **١٢ صورة** (٤ شاشات × ٣ ثيمات)
  بدل ٨، و`tests/test_ui_screenshots.py` بيعدّي على التلاتة.
  **بصّيت على `shell-home-high_contrast.png` (1356×847) بالعين:** شريط + سايدبار فيه
  `OmniAnalyzer` باين، تحيّات عربية RTL، كروت KPI، وجدول بأرقام وترويسات عربية — صورة
  كاملة مش مقصوصة.
- **اللي لسه مفتوح:** `tests/BASELINE.json` بيقارن `home-light` و`home-dark` بس (posix
  وwin32)؛ شاشة لوحة المعلومات والصور التانية بتتولّد ومفيش حد بيقارنها بمرجع. توسيع
  البازلاين قرار بصري محتاج عين + رن توليد على ويندوز.
- الحالة: جزئي — التصوير بقى يغطي التلات ثيمات والاتجاه؛ البازلاين لسه على شاشة واحدة
## DF-121 [REG-5 · السجل] — حاجز البنشمارك مش شغال: مفيش حد أداء متعرّف، والبازلاين «not measured»
- الموضع: `tests/BASELINE.json:52` (`"gates": []`) و`:37` (`"status": "not measured"`) · `scripts/check_baseline.py:84-93` · `docs/register/OMNI-PROMPTS-REGISTER-370-items.md:545` (P21-12 = خلص) و`:546` (P21-13 = خلص)
- القياس: شغّلت `python scripts/check_baseline.py` على الشجرة فطبع `Reference-machine benchmarks: not measured; no active benchmark threshold` وخرج بكود 0. يعني شق «CI بيفشل على انحدار بنشمارك» مش ممكن يفشل أصلاً.
- الأثر على محمد: أي تباطؤ في الأداء بيعدّي من غير حاجز، وأرقام الأداء اللي هيعرضها على عميل مالهاش حد مرجعي متفق عليه.
- الحالة: اتصلح — ٣١ ديسمبر ٢٠٢٦. الحاجز بقى شغّال بـ**٦ بوابات** في `tests/BASELINE.json`: `filter` (0.14) و`aggregate` (1.17) على ١٠ مليون صف، و`sort` (0.81) و`aggregate` (0.13) و`preview` (5.76) و`scroll_seq` (1.54) على ١ مليون — كل واحدة ١٫٦× وسيط ٣ رنات، والوسيط والفرق مسجّلين جنبها. الضوابط السالبة: قيمة بطيئة → `Benchmark filter: 0.5 exceeds 0.14` · مكنة غلط → `Missing comparable benchmark` · ملف فاضي → كل البوابات حمرا. الأدوات: `scripts/benchmark_metrics.py` بيحوّل ملف البنشمارك لشكل البوابة، وخطوة «Compare the two gated metrics» في `benchmarks-windows.yml` بتشتغل لما الصفوف = ١٠ مليون. الباقي (٨ عمليات) مقاس ومش محكوم لأن فرقه بين الرنات ١٦–٢٩٪، ومكتوب في `measured_2026_12_31`.
- **إعادة قياس ٣٠ ديسمبر ٢٠٢٦:** `python scripts/check_baseline.py` لسه بيطبع
  `Reference-machine benchmarks: not measured; no active benchmark threshold`. لكن
  **المواضع اللي البند بيستشهد بيها اتغيّرت**: `tests/BASELINE.json` مابقاش فيه
  `"gates": []` ولا `"status"`، مفاتيحه دلوقتي `source_commit · head_commit ·
  nodes_from_run · head_run · tracked_paths · run_url · tests · goldens`. يعني الخلاصة
  صح والاستشهاد قديم. **اللي ناقص قرار مش كود:** مين المكنة المرجعية، وإيه نسبة
  التباطؤ اللي تفشّل الرن — لحد ما يتحددوا الحاجز مش ممكن يفشل أصلًا.
- **قرار ٣٠ ديسمبر ٢٠٢٦:** المكنة المرجعية **`windows-2022`**، ٣ رنات نضيفة، **الوسيط**،
  تحذير عند **١٫٣×** وفشل عند **١٫٦×**، وبازلاين غير صالح لو الفرق بين الرنات > **١٥٪**.
  والقياس بيتسجّل **أداء + ذروة ذاكرة** مع بعض. لابتوب محمد **٨ جيجا**، فالـ١٦٠٠ ميجا سقف
  تحفّظ مش شرط جهازه.
- **الـ٣ رنات اتعملوا (٣١ ديسمبر ٢٠٢٦):** `52836071226` (٦٧ د) · `52852979292` (٦٤ د) ·
  `52866589001` (٦١ د)، كلهم success على `windows-2022` (٤ أنوية)، سقف ٣٢٠٠، ١٠ مليون صف:

| العملية | رن ١ | رن ٢ | رن ٣ | الوسيط | الذروة | الفرق |
| --- | --- | --- | --- | --- | --- | --- |
| `filter` | 0.09 | 0.08 | 0.09 | 0.087 | 2759 | **4.7%** |
| `aggregate` | 0.73 | 0.82 | 0.72 | 0.728 | 2740 | **14.4%** |
| `scroll_seq` | 1.06 | 1.04 | 0.89 | 1.037 | 2785 | 16.4% |
| `open_parquet` | 1.45 | 1.36 | 1.18 | 1.365 | 2666 | 20.3% |
| `first_paint` | 1.54 | 1.48 | 1.25 | 1.478 | 2757 | 19.7% |
| `export_xlsx` | 15.96 | 14.45 | 11.91 | 14.448 | 2894 | 28.0% |
| `preview` | 27.05 | 25.14 | 21.24 | 25.140 | 142 | 23.1% |
| `scroll_random` | 75.34 | 66.14 | 57.48 | 66.139 | 2748 | 27.0% |
| `open_csv` | 925.04 | 802.05 | 686.09 | 802.050 | 675 | 29.8% |
| `sort` | قُتل 3241 | قُتل 3208 | 6.63 | — | 3199–3241 | على الحد |
| `open_csv_store` | قُتل ٢٤٠٠ث | قُتل ٢٤٠٠ث | قُتل ٢٤٠٠ث | — | 645 | — |
| `open_store` | unavailable ×٣ (محتاج الـstore) | | | — | 53 | — |

  **الحكم: العتبة مش صالحة** — ٧ من ٩ فوق ١٥٪، والانحراف **منظم** (الرن التالت أسرع من التاني
  أسرع من الأول في كل عملية تقريبًا)، مش ضوضاء. فمفيش بازلاين اتسجّل. المقترح المعلّق: حاجز على
  `filter` و`aggregate` فقط، وقياس الباقي على ١ مليون صف قبل أي عتبة.
## DF-122 [REG-6 · السجل] — تلات بنود «خلص» دليلها وكيل ومش متحقق في الريبو
- الموضع: `docs/register/OMNI-PROMPTS-REGISTER-370-items.md:565` (P21-32)، `:595` (P21-62)، `:596` (P21-63) مقابل قاعدة الإسناد `:8-10`
- القياس: مقروء من الكود مش متشغّل. التلات صفوف مكتوب في دليلهم بالحرف «**دليل وكيل التحليل — مش متحقق منه في الريبو**»، والسجل نفسه بيعتبر ده شهادة مش سجل.
- الأثر على محمد: لو قال لعميل إن صيغ الضرائب والتدقيق متحققة من مرجع مستقل، مش هيبقى فيه دليل في الشجرة يسند الكلام ده.

- الحالة: اتصلح (12 ديسمبر ٢٠٢٦، كوميت `8c0d814`) — التلات صفوف (P21-32 · P21-62 · P21-63) اتحوّلوا من «خلص» لـ«لم يُختبر»، ودليلهم بقى يقول إن الكود موجود ومفيش قياس في الشجرة، فمفيش «خلص» بدليل وكيل.
## DF-123 [REG-7 · السجل] — تقرير المرحلة 15 رابط ميت
- الحالة: مقفول (14 ديسمبر 2026) — `docs/00-phase15-report.md` اتكتب بنفس شكل `00-phase13B-report.md`، و`docs/phase-15-report.md` بقى إشارة ليه فمفيش رابط ميت.
- الموضع: `docs/phase-15-report.md:3` · `docs/register/OMNI-PROMPTS-REGISTER-370-items.md:542` (P21-09 = خلص)
- القياس: مقروء من الكود مش متشغّل. `docs/phase-15-report.md:3` بيقول «See the [phase report](00-phase15-report.md)» و`docs/00-phase15-report.md` مش موجود في الشجرة، وتقارير المراحل 0…13B كلها موجودة.
- الأثر على محمد: مرحلة كاملة من غير تقرير مقروء، وأي حد بيتابع من التقارير هيتوه عند آخر مرحلة.

## DF-124 [REG-8 · السجل] — صفوف في السجل مش مقروءة أو قديمة
- الموضع: `docs/register/OMNI-PROMPTS-REGISTER-370-items.md:151` (P1-61) و`:480` (P17-20)
- القياس: مقروء من الكود مش متشغّل. صف P1-61 فيه 7 خانات لأن اقتباس البرومبت فيه `\|`، فخانة الحالة فيها نص البند بدل الحالة (الحالة الحقيقية «خلص»، وهي مقروءة من الخانة الخامسة). وصف P17-20 لسه «ناقص» والنسخة دي فيها `scripts/persona_tasks.py` و`src/omni/personas/tasks.py` (16 معيار نجاح/فشل وخروج بكود 1) و`tests/test_persona_tasks.py`، والـ12 تست بتاعته عدّوا في أرتيفاكت الرن.
- الأثر على محمد: صف حالته مش مقروءة، وصف تاني بيقول «ناقص» على حاجة الكود بتاعها موجود ومتست، فالثقة في الجدول كمرجع بتقل.

- **الحالة: اتصلح** (12 ديسمبر 2026, كوميت `8c0d814`) — صف P1-61 بقى عنوانًا عاديًا بلا `\|` فخانة حالته مقروءة، وP17-20 بقى **خلص** بدليل `src/omni/personas/__init__.py` + `scripts/persona_tasks.py` + `tests/test_persona_tasks.py`.
## DF-125 [R02-HTML · التقارير والتصدير] — عمود الفلوس في تقرير HTML بيتطبع بصيغتين في نفس العمود ومش زي الشاشة [مانع]
- الموضع: src/omni/reporting/html.py:150 (ومسار الحفظ src/omni/ui/shell/controller.py:813)
- القياس: نفس جدول ض.ق.م عبر `word._prepare` بيطلع `1,250,000.00` و`1,249,875.50` و`0.00`؛ وعبر `html.to_html` بيطلع `1,250,000` و`1,249,875.50` و`0` (مستخرج من خلايا `span.num` في الملف الناتج). الشاشة بتقول `1,250,000.00` (`number_text(v,"money")`).
- الأثر على محمد: نفس التقرير لو اتحفظ HTML للعميل بيرجع يعرض رقمين بصيغتين في عمود واحد، وغير اللي على الشاشة، وده اللي العميل بيقارنه ويسأل عليه.

- **الحالة: اتصلح** (12 ديسمبر 2026) — `money_column_places` للعمود الفلوس بقت خانات العملة نفسها، فـHTML بيطبع `1,250,000.00` و`1,249,875.50` و`0.00` زي الورد والشاشة (`tests/test_money_places_everywhere.py`).
## DF-126 [R16 · التقارير والتصدير] — خانات العمود في إكسل بتتحسب من أول 50,000 صف، فكسر بعدهم بيتعرض صحيح [مانع]
- الموضع: src/omni/storage/xlsx_stream.py:210-211 و src/omni/storage/xlsx_direct.py:357
- القياس: جدول 50,001 صف، أول 50,000 قيمتهم 1.0 والأخير 0.5، صدّرته بالكاتبين وقرأته بـopenpyxl: خانة الصف 50002 قيمتها 0.5 وفورماتها `#,##0` في الاتنين، يعني إكسل بيعرضها 1. على 85041fb نفس الخانة كانت `#,##0.00` (0.50).
- الأثر على محمد: في تصدير كبير، عمود أرقام صحيحة في أوله وكسور بعدين بيطلع الكسور مدوّرة لصحيح في الملف اللي بيبعته، من غير أي إشارة.
- **اتصلّح** (17 ديسمبر 2026): الكاتبان بقوا بيحسبوا خانات العمود من **كل** صفوفه (`_whole_column_places` بتقرا الاستعلام مرة للحساب ومرة للكتابة) مش من أول دفعة. القياس على `81bf842`: عمود (1.0 · 1.0 · 1.0 · 0.5) بدفعتين (batch_rows=2) → الخلية الأخيرة قيمتها 0.5 وفورماتها `#,##0.00` في الكاتبين. الحارس: `tests/test_xlsx_format_uses_every_row.py` (الكاتب المتدفّق · الكاتب المباشر).
- الحالة: اتصلح — 17 ديسمبر 2026

## DF-127 [R03 · التقارير والتصدير] — ترويسة التقرير (اسم العميل والعنوان) بتغيب عن صفحات الأقسام الأخيرة [مانع]
- الموضع: src/omni/reporting/word.py:222 مع :453-466
- القياس: تقرير 9 صفحات (فيه جدول عريض + ملحق): الصفحات 2-7 عليها «شركة النور للتجارة تقرير طويل»، والصفحة 8 (بالعرض) والصفحة 9 (ملحق المصادر) مفيهمش ترويسة. في الـdocx ثلاث `sectPr`، اتنين فيهم `titlePg` وبدون `headerReference`.
- الأثر على محمد: آخر ورقة، اللي فيها الملحق والمصادر، بتوصل للعميل من غير ما تقول تبع مين ولا عنوان إيه.
- **اتصلّح** (17 ديسمبر 2026): `_continues_the_header` في `src/omni/reporting/word.py` بيتنادى على كل قسم جديد (`_wide_page` · `_narrow_page`): بيشيل `titlePg` اللي `add_section` بينسخه، وبيوصل الترويسة والتذييل باللي قبله. القياس: تقرير 3 صفحات (ميزان + جدول عريض + ملحق) — قبل: 4 صفحات، الأولى بلا ترويسة (صح) والتانية والتالتة بلا ترويسة خالص و`sectPr` 2 و3 فيهم `titlePg` وبلا `headerReference`؛ بعد: `titlePg` على القسم الأول بس، واسم العميل ظاهر في ترويسة كل صفحة بعد الأولى. الحارس: `tests/test_report_header_on_every_page.py` (الـXML + قياس PDF حقيقي) — تجربة عكسية بشيل النداء: `2 failed`، وبيه: `2 passed`.
- الحالة: اتصلح — 17 ديسمبر 2026

## DF-128 [R04 · التقارير والتصدير] — تقرير HTML بلا اسم عميل وبلا تاريخ، والواجهة مبتمرّرش اسم عميل أصلًا [مانع]
- الموضع: src/omni/reporting/html.py:301-334 و src/omni/ui/shell/controller.py:816-823
- القياس: صدّرت HTML لتقرير فيه `client_ar="شركة النور للتجارة"` و`stamp="2026-12-11"`؛ اسم العميل مش موجود في الملف خالص، والتاريخ الوحيد الموجود هو نص عنوان القسم. ومقروء من الكود: `build_from_table` بينادي بدون `client=`.
- الأثر على محمد: تقرير بيتبعت للعميل من غير اسمه ومن غير تاريخ، ولو حب يضيفهم مفيش مكان بيتمرّر فيه.
- **اتصلّح** (17 ديسمبر 2026): `to_html` بقى بيكتب سطر `report-meta` فيه اسم العميل والتاريخ من `Report.client_ar/client_en` و`Report.stamp`، و`controller.export_report` بقى بيمرّر اسم المشروع كاسم عميل (`client=…`). الحارس: `tests/test_html_report_header.py` (4 تستات: الاسم والتاريخ في العربي · الاسم الإنجليزي في الإنجليزي · تقرير بلا اسم مابيطلعش سطر فاضي · `write_html` بيكتبهم على القرص) و`tests/test_ui_export_report.py::test_the_export_passes_the_project_name_as_the_client`.
- الحالة: اتصلح — 17 ديسمبر 2026

## DF-129 [R11 · التقارير والتصدير] — جدول اللوحة في ملف HTML بيقف عند أول 100 صف ومش بيقول [مانع]
- الموضع: src/omni/ui/shell/dashboard_export.py:224 و:255 (والعنوان في src/omni/branding/strings/ar.json:352)
- القياس: مقروء من الكود مش متشغّل: `export_html(..., limit=100)` و`LIMIT 100` في الاستعلام، والجدول عنوانه «الصفوف اللي الأرقام دي طالعة منها»، والبصمة بتذكر المشروع والتاريخ والنسخة وبصمة الشريحة بس.
- الأثر على محمد: لوحة فيها آلاف الصفوف تتبعت كملف، والعميل يشوف 100 صف وهو فاكرهم كل البيانات.
- **اتصلّح** (17 ديسمبر 2026): `export_html` بقى بيحسب عدد الصفوف الكلي بنفس فلتر الشاشة (`_total_rows`) وبيتمرّره للجدول، وعنوان الجدول بقى `… — 100/150` لما الملف يحمل جزء من الجدول بس. القياس: جدول 150 صف → الملف فيه 100 صف والعنوان `100/150`؛ وجدول 3 صفوف → مفيش كسر في العنوان. الحارس: `tests/test_dashboard_export_row_count.py` (الحالة الطويلة · الحالة القصيرة).
- الحالة: اتصلح — 17 ديسمبر 2026

## DF-130 [R05 · التقارير والتصدير] — الورق بيطلب خط Noto Naskh Arabic مش متحطوط مع البرنامج ومش على ويندوز [مانع]
- الموضع: src/omni/reporting/word.py:50 (والخطوط المتحطوطة: packaging/omnianalyzer.spec:36 و:40، ومفيش تركيب خطوط في packaging/wix/*.wxs)
- القياس: `pdffonts` على PDF مولَّد عندي على لينكس بيسرد `NotoNaskhArabic-Regular` و`DejaVuSansMono` (طلب Consolas اتعوّض). الخطوط اللي البرنامج بيحطها هي Tajawal وIBM Plex Sans Arabic جوه البناء، والـHTML بيستخدم Tajawal من tokens.final.json. لم يُختبر على ويندوز.
- الأثر على محمد: التقرير اللي بيفتحه على جهازه هيطلع بخط تاني غير البرنامج، وتقدير ارتفاع السطور والأعمدة محسوب على Noto فالصفحات ممكن تتقسم غير المتوقع.
- **اتصلّح** (17 ديسمبر 2026): الخط نفسه بقى متحطوط مع البرنامج — `src/omni/reporting/fonts/NotoNaskhArabic-Regular.ttf` (**175,792 بايت**، النسخة الثابتة الرسمية لعيلة «Noto Naskh Arabic») مع `OFL.txt`. **قياس مهم**: أول نسخة كانت مبنية من الملف المتغيّر (جدول `fvar`) بوزن 400 — ولما اتثبّتت على الجهاز طلعت طبقة نص الـPDF بحروف مكرّرة («شش ركةة النن يل» بدل «شركة النيل») و**٥ تستات وقعت** في `tests/test_reporting_export_defects.py`؛ بالملف الثابت الرسمي عدّت الـ**٧٠**. عشان كده الحارس بيفشل لو أي خط متحطوط فيه جدول `fvar`.، وداخل في بيانات البناء (`packaging/omnianalyzer.spec:72` → `omni/reporting/fonts`). و`src/omni/reporting/fonts.py` بقى بيقرا المجلد ده كمان (`REPORT_FONT_DIR`) فبيثبّت الخط على ويندوز بنفس الكود المتجرّب (نسخ لمجلد المستخدم + مفتاح HKCU + `AddFontResourceW`)، و`to_docx` بينادي `ensure_report_fonts()` قبل ما يكتب المستند. (أول محاولة كانت موديول تاني مكرر؛ اتشال واستخدم الموجود.) القياس على لينكس: بعد شيل الملف من مجلد المستخدم `fc-match "Noto Naskh Arabic"` رجّع `/usr/share/fonts/truetype/noto/…` (نسخة النظام، مش موجودة على ويندوز)، وبعد التثبيت رجّع `/home/sandbox/.local/share/fonts/NotoNaskhArabic-Regular.ttf` — يعني التثبيت بيفرض الملف المتحطوط. الحارس: `tests/test_report_font_is_shipped.py` (اسم العيلة جوه الملف == `word.ARABIC_FONT` · المجلد داخل في بيانات البناء · مسار ويندوز بينسخ ويسجّل والتكرار آمن · `to_docx` بينادي التثبيت والـdocx بيسجّل اسم الخط) — التجربة العكسية بشيل ملف الخط: التستات بتقع. **لسه مش متجرّب على ويندوز** (تسجيل الريجستري ومسار مجلد الخطوط).
- **دليل ويندوز النهائي** (رن `50126516297`، نفس جوب صورة الميزان): `FONTS IN THE PDF: NotoNaskhArabic-Regular · NotoNaskhArabic-Bold · Consolas`، و`REPORT FONTS.installed` فيه `NotoNaskhArabic-Regular.ttf` في `C:\Users\runneradmin\AppData\Local\Microsoft\Windows\Fonts`. يعني الخط بيتثبّت والـPDF بيستخدمه على ويندوز فعلًا. القصّ اللي كان باين في الصورة كان سببه **ارتفاع السطر** مش الخط، وده اتصلّح في DF-273.
- الحالة: اتصلح — 17 ديسمبر 2026 (الخط متحطوط · متثبّت · مستخدم في الـPDF على ويندوز)
- **قياس 17 ديسمبر 2026 (رن `50124586346`، `trial-balance-page-1.png` من ويندوز)**: النص العربي في جدول الميزان بيطلع على ويندوز بارتفاع **18.7–21.2 نقطة** بينما ارتفاع الصف **11.15 نقطة** (خطوط الجدول على `152.8 · 164.0 · 175.1 · 186.3 · 197.4 · 208.6 · 219.7`)، فالكلام بيتقصّ من تحت («الإجمالي» في صف المجموع مقطوعة). على لينكس نفس المستند بيعطي **8.5–11.0 نقطة** في نفس الصفوف — يعني الخط اللي LibreOffice بيستخدمه على ويندوز مش هو اللي التقديرات اتحسبت عليه. اتضاف تشخيص للجوب بيطبع الخطوط اللي الـPDF بيستخدمها فعلًا و`REPORT FONT DIR` على الجهاز (رن `50126516297`) — النتيجة هي اللي هتحدد الإصلاح.


## DF-131 [R09 · التقارير والتصدير] — صفوف الميزان المطبوعة مش بتجمع على الإجمالي المطبوع لو القيم فيها أكتر من خانتين [مانع]
- الموضع: src/omni/reporting/statements.py:89 مع الفحص في :100-111
- القياس: صفين قيمتهم 0.005: كل خانة بتتقرّب لخانتين فتطبع `0.01` و`0.01`، والإجمالي 0.010 بيطبع `0.01`، والفحص الداخلي بيمرّ لأنه بيقارن القيم الخام قبل التقريب. (محتاج مدخلات بثلاث خانات، زي فروق عملة أو سعر وحدة.)
- الأثر على محمد: ميزان مطبوع صفوفه مش بتجمع على إجماليه، وهو اللي هيشرح ده للعميل.
- **اتصلّح** (17 ديسمبر 2026): التقريب بقى بيحصل مرة واحدة **قبل** الجمع والطباعة (`_q` · `_rounded_line` · `_rounded_customer`)، والمجاميع بتتحسب من نفس الأرقام المطبوعة، والفحص الداخلي بيتعاد على المقرّب. القياس: ٣ صفوف مدين كل واحد 0.005 → المطبوع `0.01` لكل صف والإجمالي المطبوع `0.03` (قبل الإصلاح: `0.02`)؛ ونفس القاعدة في كشف العميل (الافتتاحي + الحركات المطبوعة = الختامي المطبوع). الحارس: `tests/test_statements_round_before_summing.py` — التجربة العكسية على الكود القديم: `2 failed`، وعلى الجديد: `2 passed`.
- الحالة: اتصلح — 17 ديسمبر 2026

## DF-132 [R06 · التقارير والتصدير] — فهرس الـPDF بيدي كل الأقسام نفس رقم الصفحة لما العناوين تختلف في الرقم بس
- الموضع: src/omni/reporting/pdf.py:76-78 و:102-115
- القياس: تقرير 9 صفحات بأقسام «القسم 1..6»: الفهرس بيقول كلهم صفحة 2 وهم في 2 و3 و4 و5 و6 و7؛ «الجدول العريض 8» و«ملحق المصادر 9» صح لأن عناوينهم مختلفة حروفها. (مسار PDF مش موصول بالواجهة بقصد.)
- الأثر على محمد: أي تقرير عناوينه مرقّمة بيطلع بفهرس بيودّي كل الأقسام لصفحة واحدة.
- **اتصلّح** (17 ديسمبر 2026): `_heading_pages` في `src/omni/reporting/pdf.py` بقى يمشي **بترتيب العناوين** من الموضع اللي العنوان اللي قبله وقف عنده (صفحة + إزاحة داخل الصفحة)، مش من أول الملف لكل عنوان؛ والمقارنة بتفضل على الحروف بس زي ما كانت (المستخرج بيرتّب الأرقام في مكان تاني في السطر). القياس: تقرير 13 صفحة بأقسام «القسم 1..6» + ملحق مصادر — قبل: الفهرس `2 · 2 · 2 · 2 · 2 · 2 · 13`؛ بعد: `2 · 4 · 6 · 8 · 10 · 12 · 13`، وكل رقم مطابق للصفحة اللي العنوان طالع فيها فعلًا. الحارس: `tests/test_pdf_index_pages_are_distinct.py` — تجربة عكسية على الكود القديم: `2 failed`، وعلى الجديد: `2 passed`.
- الحالة: اتصلح — 17 ديسمبر 2026

## DF-133 [R08 · التقارير والتصدير] — تقرير محفوظ بيرجع بلا علامة «أرقام غير معتمدة» وبلا فواصل صفحات
- الموضع: src/omni/reporting/project_report.py:290-297 و:298-307
- القياس: مقروء من الكود مش متشغّل: `to_dict` بيحفظ `approval_flag` و`break_before`، و`load_report` بيبني `Section` و`Report` بدونهم، فبيرجعوا بقيمهم الافتراضية.
- الأثر على محمد: تقرير مؤرشف يترجع ويتصدّر تاني بيطلع أرقامه بلا تحذير الاعتماد، وكشف كل عميل مش هيبدأ صفحة.
- **اتصلّح** (17 ديسمبر 2026): `load_report` في `src/omni/reporting/project_report.py` بقى يقرا `break_before` على كل قسم و`approval_flag` و`cited` على التقرير — نفس الحقول اللي `to_dict` بيحفظها. القياس: تقرير فيه حزمة غير مراجَعة وقسمين أولهم بفاصل صفحة — قبل: `approval_flag` رجع فاضي و`break_before` رجع `[False, False]`؛ بعد: التحذير رجع بنصه الكامل (`غير معتمد — القاعدة لم تُراجع — حزم لم يراجعها مختص مؤهل: …`) والفاصل `[True, False]`، والتحذير ظاهر في صفحة الـHTML بعد الدورة. الحارس: `tests/test_saved_report_keeps_its_warnings.py` — تجربة عكسية على الكود القديم: `3 failed`، وعلى الجديد: `3 passed` (+ `tests/test_report_build.py` ‎`10 passed`).
- الحالة: اتصلح — 17 ديسمبر 2026

## DF-134 [R10 · التقارير والتصدير] — ميزان المراجعة وكشف الحساب مبنيين ومختبَرين ومفيش طريق ليهم من البرنامج
- الموضع: src/omni/reporting/statements.py:119 و:207
- القياس: مقروء من الكود مش متشغّل: بحثت في src/ وscripts/ عن `trial_balance` و`customer_statement`، مفيش مستدعي بره الملف. نفس الحالة لـ`to_xlsx` في src/omni/reporting/xlsx.py.
- الأثر على محمد: التقارير اللي الملف نفسه بيقول إنها بتتقري أكتر من غيرها مفيش زرار ولا أمر بيوصلها؛ المتاح من الشاشة تقرير الجدول المفتوح بس.
- **اتصلّح** (17 ديسمبر 2026): البند بقى قديم — الطريق اتعمل في نفس اليوم: زرارين في الشريط (`trial_balance` و`account_statement`) في `src/omni/ui/shell/controller.py:475-482`، والتوجيه `:719-720`، والتنفيذ `export_trial_balance` `:949` و`export_account_statement` `:980` على `trial_balance_from_table` / `customer_statement_from_table`. و`to_xlsx` موصول عبر `tax_screen.py:479` → `write_tax_report` → `xlsx.to_xlsx` (`tax_report.py:305`) ومن الـCLI (`cli/main.py:1216`). الحارس: `tests/test_ui_statement_reports.py` = **`4 passed`** (الزرارين في مكانهم · الميزان بيكتب مجاميعه من الجدول · كشف الحساب بيرصّ الرصيد · عمود ناقص بيقول للمستخدم بدل ما يكتب تقرير فاضي).
- الحالة: اتصلح — 17 ديسمبر 2026 (البند كان بيقول «مفيش مستدعي» وهو مش صح بعد شغل نفس اليوم)

## DF-135 [R13 · التقارير والتصدير] — أرقام الفلوس في خلايا الوورد بتطلع محاذية للشمال فالفاصلة العشرية مش على خط واحد
- الموضع: src/omni/reporting/word.py:644
- القياس: من صورة صفحة الـPDF: في عمود «مدين» القيم `15,000.00` و`0.00` بيبدأوا من نفس الحد الشمال للخانة، يعني محاذاة شمال مش يمين، والفاصلة العشرية مش على خط واحد.
- الأثر على محمد: عمود فلوس مش بيتقري بالعين بسرعة زي ما بيقراه في أي كشف بروفشنال.
- **اتقاس على ويندوز واتصلّح/اتقفل** (17 ديسمبر 2026): جوب `pdf-text-windows` (رن `50124586346`) ولّد الميزان PDF على `windows-2022` وحوّل الصفحة PNG بـ`pdftoppm` (`scripts/trial_balance_png.py`). القياس من نفس الملف: **٢٠ خانة فلوس كلها بتقف على ٤ حدود يمين بالظبط** — `146.77` · `243.27` · `316.27` · `396.37` (عمود لكل حد، وصفر خلية شاذة)، والفاصلة العشرية على خط واحد في الصورة كمان. يعني الأرقام محاذية يمين على ويندوز زي لينكس. اللي اتعمل برضه: اتجاه خانة الفلوس اتثبّت `LTR` صريح (`_set_ltr` في `src/omni/reporting/word.py`: `bidi=0` + `jc=right`) عشان ما يبقاش معتمد على اتجاه الجدول، والحارس `tests/test_word_money_cells_are_pinned_ltr.py` (`1 passed`).
- الحالة: اتصلح — 17 ديسمبر 2026 (دليل: أرتيفاكت `trial-balance-page` في رن `50124586346`)

## DF-136 [R12 · التقارير والتصدير] — جدول اللوحة في HTML بيحوّل كل عمود عشري لفلوس
- الموضع: src/omni/ui/shell/dashboard_export.py:266-271
- القياس: مقروء من الكود مش متشغّل: كل عمود float بيتنسّق بـ`number_text(value,"money")`، والصحيح بـ`"count"`.
- الأثر على محمد: عمود كمية 12.5 يطلع 12.50، وعمود معدّل 15.5 يطلع 15.50، بينما الشاشة بتعرض القيمة زي ما هي.
- **اتصلّح** (17 ديسمبر 2026): `_frame` في `src/omni/ui/shell/dashboard_export.py` بقى ينسّق كل عمود قيمه أرقام بـ`display_value(value, column)` — نفس الدالة اللي الشاشة بترسم بيها، والقاعدة فيها بتقرا **اسم العمود** مش نوعه. كمان الأعمدة اللي جاية من DuckDB كـ`Decimal` (dtype `object`) كانت بتفلت من التنسيق خالص، وبقت داخلة. القياس: جدول فيه `الكمية = 12.5` و`المبلغ = 1500.0` — قبل: خلايا الملف `12.5` و`1500.0` خام؛ بعد: خلية الكمية `‎12.5` وخلية المبلغ `‎1,500.00`، مطابقة لـ`display_value` في الاتنين. الحارس: `tests/test_dashboard_export_formats_like_the_screen.py` — تجربة عكسية على الكود القديم: `1 failed`، وعلى الجديد: `1 passed`.
- الحالة: اتصلح — 17 ديسمبر 2026

## DF-137 [R07 · التقارير والتصدير] — كاتب إكسل التقرير بيرمي على عنوان فيه نقطتين أو شرطة، وخلايا المعادلات بلا فورمات رقم
- الموضع: src/omni/reporting/xlsx.py:166 (مقابل :53-58) و:137-144
- القياس: `to_xlsx` على تقرير عنوانه «تقرير: 2026/12» بيرمي `ValueError: Invalid character : found in sheet title`؛ وخانة المعادلة B8 فورماتها `General` مش فورمات قيمتها. (المسار ده مش موصول بواجهة ولا CLI دلوقتي.)
- الأثر على محمد: أي تصدير إكسل لتقرير عنوانه فيه «:» أو «/» بيفشل برسالة إنجليزي، ولو نجح فخانة الإجمالي بتظهر بأرقامها العشرية كاملة.
- **اتصلّح** (17 ديسمبر 2026): (أ) العنوان اللي فيه «:» **مابقاش بيفشل** — الورقة الأولى بقت «الملخص» مش عنوان التقرير، فالتحقق من الاسم الممنوع بقى على عنوان الجدول بس (اختبار حقيقي: `to_xlsx` على «تقرير: 2026/12» بينتج ملف). (ب) خانة المعادلة كانت `General`؛ `_number_format` بقت بتاخد (الوحدة، الملاحظة، القيمة) وبتتنادى على خانات المعادلات كمان. القياس: خانة `A4` = `=A2 + A3` فورماتها بقت `#,##0.00 "جنيه";(#,##0.00) "جنيه"` بدل `General`. الحارس: `tests/test_xlsx_formula_cells_keep_the_page_format.py` — تجربة عكسية على الكود القديم: `1 failed` (الجزء ب) و`1 passed` (الجزء أ، لأنه كان اتصلح ضمنيًا)، وعلى الجديد: `2 passed`.
- الحالة: اتصلح — 17 ديسمبر 2026

## DF-138 [R14 · التقارير والتصدير] — حاشية المعادلة في HTML بتتفرض LTR على جملة عربية
- الموضع: src/omni/reporting/html.py:215
- القياس: الملف المصدَّر بيحتوي `<p class="formula-note" dir="ltr">المعادلة: ...` على جملة عربية. (بيظهر بس لما التقرير يكون فيه معادلة، ومفيش بانِي حالي بيحط معادلات.)
- الأثر على محمد: سطر عربي في تقرير عربي بيتقرا من الشمال.
- **اتصلّح** (17 ديسمبر 2026): اتجاه الحاشية بقى من لغة التقرير (`rtl` للعربي، `ltr` للإنجليزي) في `src/omni/reporting/html.py`. القياس: صفحة عربية فيها معادلة → `<p class="formula-note" dir="rtl">المعادلة: …` (كانت `dir="ltr"`)، وصفحة إنجليزية لسه `dir="ltr"`. الحارس: `tests/test_html_formula_note_follows_the_language.py` — تجربة عكسية على الكود القديم: `1 failed`، وعلى الجديد: `2 passed`.
- الحالة: اتصلح — 17 ديسمبر 2026

## DF-139 [A5 · الاستيراد والمدخلات] — فاصلة عشرية بأكتر من منزلتين بتتحوّل لرقم صحيح أكبر عشرة آلاف مرة [مانع]
- الموضع: `src/omni/storage/columnar.py:281`
- القياس: ملف `name,rate` / `Ali,"48,5678"` / `Sara,"50,1234"`. المعاينة: 48.5678 و50.1234. الجدول: BIGINT 485678 و501234. اتنفّذ على d1f656f، duckdb 1.5.6.
- الأثر على محمد: سعر بوحدة أو معدل صرف بأربع منازل بيتضرب في عشرة آلاف، والإجمالي يطلع غلط من غير أي تحذير.

- **سابقًا:** اتصحح جزئيًا في `558b336`+ (12 ديسمبر 2026) — المعاينة بقت تقرا العمود كله مرة واحدة
  (`imports/service.py:_decimal_hint`) بنفس قاعدة الجدول: فاصلة لوحدها وبعدها ١–٢ منزلة عشرية،
  وإلا آلاف؛ نقطة لوحدها عشرية. اتقاس على العمودين اللي في البند: «48,5678» بقت 485678 في المعاينة
  زي الجدول، و«1.234» بقت 1.234 في المعاينة زي الجدول (٣ تستات في
  `tests/test_release_blockers_2026_12_12.py`).
  **نصّ تاني اتقفل (13 ديسمبر 2026):** لما العمود ميبقاش ليه قاعدة واحدة، المعاينة
  بقت بتقرا كل قيمة بنفس الـCASE اللي في `storage/columnar.py` (`_value_hint` في
  `imports/service.py`): الفاصلتين والفاصلة بعد النقطة = فاصلة عشرية، فاصلة لوحدها
  ومش ٣ منازل = عشرية، غير كده النقطة عشرية. القياس على عمود فيه «1.234» و«48,5678»
  و«12,500» و«1.234,50»: المعاينة كانت **1234 · 48.5678 · 12500 · 1234.50** والجدول
  **1.2340 · 48.5678 · 12500.0000 · 1234.5000** — دلوقتي الاتنين **1.234 · 48.5678 ·
  12500 · 1234.50**. تست: `tests/test_df140_preview_matches_the_table.py` (8 حالات).
  **اللي لسه:** عمود فيه الفاصلتين بمعنيين في نفس الوقت، زي «(1,234)» و«(900,00)»:
  المعاينة بتقرا -1.234 والجدول -1234. الحل المتفق عليه (قاعدة على مستوى العمود في
  `_unformatted` + كل تعبيرات `columnar`) اتجرب واتشال مؤقتًا لأن مسار الاستيراد
  كله بيتغيّر معاه؛ الـWIP محفوظ في `/tmp/df140-wip-column-rule.patch` (321 سطر).
  **إعادة قراءة (13 ديسمبر 2026، `cdca051`):** البند لسه مفتوح. القاعدة لسه لكل قيمة
  (`_unformatted` بيبني CASE لكل صف)، والتغيير المطلوب بيمسّ `_money_columns` ·
  `_types_clause` · `retype_parquet` · `_probe_expressions` · `_decimals` ·
  `_cleaned_source` — أي مسار استيراد CSV كله. محتاج جولة لوحده.
  **اتقفل بقيّة البند (17 ديسمبر 2026):** القاعدة على مستوى العمود نزلت في الاتنين
  (`_column_rules` في `storage/columnar.py` و`_decimal_hint` في `imports/service.py`)، ومبقى فيه
  عمود بيتقرا بقاعدتين — التفاصيل والقياس في DF-140.

- **الحالة: اتصلح** (12 ديسمبر 2026) — بالقياس: «48,5678»→48.5678 و«1,2345»→1.2345 على الفاصلة والمنقوطة، في المعاينة والجدول.
## DF-140 [A6 · الاستيراد والمدخلات] — النقطة كفاصل آلاف بتتقري كسر عشري [مانع]
- الموضع: `src/omni/storage/columnar.py:259-289`
- القياس: ملف `name,amount` / `Ali,1.234` / `Sara,12.500`. المعاينة: 1234 و12500. الجدول: DECIMAL(38,3) بقيم 1.234 و12.500. اتنفّذ على d1f656f، duckdb 1.5.6.
- الأثر على محمد: ملف بيكتب الألف بنقطة (أوروبي أو مصري) بيتقري كسر عشري، فالمبلغ بيبقى أصغر ألف مرة.
- **اتصلّح** (17 ديسمبر 2026): القاعدة بقت **على مستوى العمود مرة واحدة**، ونفس القاعدة في
  المعاينة والجدول — `storage/columnar.py:_column_rules` للجدول و`imports/service.py:_decimal_hint`
  للمعاينة. مصدر القاعدة أقوى دليل في العمود: فاصلة وبعدها مش ٣ منازل («48,5678» · «900,00»)،
  أو مجموعتا آلاف بالنقطة («1.234.567») → النقطة آلاف في العمود كله. القياس على ١٢ شكل،
  المعاينة = الجدول في الـ١٢:
  `dot_three 1.234/12.500 · dot_two 1.23/12.50 · comma_three 1234/12500 · comma_two 1.23/12.50 ·
  contradict -1.234/-900.00 · mixed 1234/48.5678/12.5/1234.50 · european 1234.50/900.00 ·
  grouped_dot 1234567/12500 · grouped_comma 1234567/12500 · euro_millions 1234567.89/2000.00 ·
  us_millions 1234567.89/2000.00 · three_decimals 0.125/0.5`.
  قبل الإصلاح كان العمود الواحد بيتقرا بقاعدتين: «mixed» كانت **1.234 · 48.5678 · 12500 · 1234.50**
  (نقطة عشرية في قيمة وفاصلة عشرية في التانية)، و«grouped_dot» كان **نص**.
  الحارس: `tests/test_df140_preview_matches_the_table.py` = **`16 passed`**؛ التجربة العكسية على
  الكود القديم = **`3 failed`**.
  **اللي بيفضل بوعي:** عمود كله نقطة وبعدها ٣ منازل بالظبط ومفيش أي دليل تاني في العمود
  («1.234» · «12.500») بيتقرا **1.234 · 12.500** زي إكسل — دي الحالة الوحيدة اللي القراءتين فيها
  واردتين، وأي دليل أوروبي في العمود (فاصلة عشرية أو مجموعتا آلاف) بيقلبه لآلاف.
- الحالة: اتصلح — 17 ديسمبر 2026

- **سابقًا:** اتصحح جزئيًا في `558b336`+ (12 ديسمبر 2026) — المعاينة بقت تقرا العمود كله مرة واحدة
  (`imports/service.py:_decimal_hint`) بنفس قاعدة الجدول: فاصلة لوحدها وبعدها ١–٢ منزلة عشرية،
  وإلا آلاف؛ نقطة لوحدها عشرية. اتقاس على العمودين اللي في البند: «48,5678» بقت 485678 في المعاينة
  زي الجدول، و«1.234» بقت 1.234 في المعاينة زي الجدول (٣ تستات في
  `tests/test_release_blockers_2026_12_12.py`).
  **اللي لسه مفتوح:** عمود فيه الشكلين مع بعض (فاصلة آلاف ونقطة عشرية في قيمة، وفاصلة لوحدها في
  قيمة تانية) — القرار فيه لسه لكل قيمة في الجدول، فممكن يختلف عن المعاينة. الحل الكامل: الجدول
  ياخد القاعدة على مستوى العمود (`_unformatted` بمُعامل قاعدة) + رفض العمود لو الشكلين بيتناقضوا.

## DF-141 [D1 · الاستيراد والمدخلات] — حارس قنابل الزيب مش مطبّق على ملفات إكسل [مانع]
- الموضع: `src/omni/ingest/readers.py:131-179` (مسار المصنفات مابيستدعيش `readers/bounds.py`، اللي مستخدم في `readers/ooxml.py:193` و`readers/mail.py:196` بس)
- القياس: على 85041fb: xlsx حجمه 150 كيلوبايت بيفك لـ157 ميجا. المعاينة قبلته (477 ميجا رام)، والتحميل وصل 1.25 جيجا وفشل بـMemoryError بعد 14.6 ثانية. على d1f656f المعاينة قبلته ورفعت الذاكرة 384 ميجا. نفس الملف كـdocx بيترفض فورًا بـOMNI-RDR-015.
- الأثر على محمد: ملف صغير الحجم ممكن يوقف الجهاز أو يقتل البرنامج، وبعدها الرسالة بتقول له إن الملف تالف.
- **اتصلّح** (17 ديسمبر 2026): الحارس اللي كان ناقص على مسار المصنفات **موجود دلوقتي** —
  `refuse_an_expanding_archive` في `src/omni/ingest/readers.py:135`، بيتنادى قبل فتح المصنف
  (`readers.py:175`) وفي مسار المعاينة (`imports/service.py:692`)، وبيقرا الحجم المعلن من
  الـcentral directory قبل فك أي بايت. اللي كان ناقص هو **الدليل**: مفيش تست كان بيشاور عليه.
  القياس: مصنف **`16,310` بايت** على القرص فيه عضو بيفك لـ**`16,777,216` بايت** (نسبة **`1028`**):
  قارئ المصنف بيرفضه بـ**`OMNI-ING-047`**، والمعاينة بترفضه كمان ونفس الحارس هو اللي رفض
  (الكود الأصلي في `context.detail`). التجربة العكسية: بشيل `expansion_problem` نفس الملف
  بيترفض بـ`OMNI-ING-041` (مش المصنف)، يعني التست بيقيس الحارس مش أي رفض.
  الحارس: `tests/test_df141_workbook_zip_bomb.py` = **`3 passed`**.
- الحالة: اتصلح — 17 ديسمبر 2026

## DF-142 [B1 · الاستيراد والمدخلات] — كل رسالة رفض بتتحوّل لجملة واحدة "تالف أو محمي بكلمة سر"
- الموضع: `src/omni/ui/shell/failures.py:22-23` و`src/omni/ui/shell/controller.py:1548`
- القياس: `explain()` على أربع رسائل مختلفة (OMNI-IO-011 «مافيهوش صفوف»، OMNI-IO-003 «صيغة غير مدعومة»، OMNI-IO-012 «OCR غير متاح»، OMNI-IO-010 «أكبر من حد القارئ») رجّعت نفس الجملة: «مش قادر أقرأ الملف: ممكن يكون تالف أو محمي بكلمة سر». اتنفّذ على d1f656f.
- الأثر على محمد: أي ملف بيترفض، مهما كان السبب، بيسمع إن ملفه تالف أو محمي، ويضيع وقته في تصدير ملف سليم من جديد.
- الإصلاح: أربع جمل جديدة في الكتالوجين (`shell.failure.empty` · `unsupported` · `ocr_missing` · `too_big`) وأربع أكواد مربوطة بيها في `failures.py` قبل الـcatch-all: `OMNI-IO-011` · `003` · `012` · `010`. القياس بعد الإصلاح: كل كود بيرجّع جملته، والخمس جمل مختلفة، والكود المجهول لسه بيرجع `unreadable`. تست في `tests/test_ui_failure_messages.py`.
- الحالة: اتصلح — 13 ديسمبر 2026
- **دليل إضافي (17 ديسمبر 2026):** مصنف قنبلة اترفض بالحارس الصح (`OMNI-ING-047`)
  لكن اللي المستخدم بيشوفه «تعذّر قراءة المصنف: قد يكون تالفاً أو محمياً بكلمة مرور» —
  نفس جملة العموم اللي في البند، على رفض سببه معلوم ومقيس.

## DF-143 [C2 · الاستيراد والمدخلات] — ملف CSV بترميز UTF-16 من إكسل بيتعاين صح وبيترفض عند التحميل
- الموضع: `src/omni/ingest/encoding.py:21-22` و`src/omni/storage/columnar.py:225-232`
- القياس: ملف UTF-16LE بعلامة BOM: المعاينة قرأته صح، والتحميل فشل بـ`The CSV Reader does not support the encoding: "utf-16-le"`. واسم أول عمود طلع فيه BOM. اتنفّذ على d1f656f.
- الأثر على محمد: تصدير «Unicode Text» من إكسل بيتشاف في المعاينة وبيترفض عند التحميل.
- الإصلاح: `duckdb_encoding` بتحوّل اسم الترميز اللي الكشف بيطلّعه لأسم من التلاتة اللي قارئ CSV بيقبلها (`utf-16-le/be` و`utf-32-*` ← `utf-16`)، والنداءين في `write_parquet` بيمروا عليها. وعلامة BOM اتشالت من أول اسم عمود في المعاينة وفي `parquet_columns`. القياس بعد الإصلاح على نفس الملف: `rows=1` والأعمدة `('الاسم','المبلغ')` من غير `\ufeff`. تست `test_a_utf16_export_from_excel_can_be_imported` بقى بيمشي عادي (اتشال عنه `xfail`)، وكذلك E1 وE2 بتوع DF-152 وDF-153.
- الحالة: اتصلح — 13 ديسمبر 2026

## DF-144 [C3 · الاستيراد والمدخلات] — ملف cp1256 بيتقال عليه utf-8 بثقة 100%، ومفيش مكان يختار فيه الترميز
- الموضع: `src/omni/ingest/encoding.py:73-83` و`src/omni/ui/shell/import_screen.py:99-126`
- القياس: ملف 4000 صف أولهم ASCII والعربي في آخر صف. المعاينة قالت «الترميز: utf-8 (تلقائي، ثقة 100%)»، والتحميل فشل بـ`Invalid unicode`. اتنفّذ على d1f656f.
- الأثر على محمد: ملف من ويندوز بالعربي بيترفض، والبرنامج بيقول إنه واثق إنه UTF-8، ومفيش في الشاشة اختيار للترميز.
- قياس (13 ديسمبر 2026): **نص الكشف ما اتكررش**. ملف مكتوب فعليًا بـcp1256 فيه عربي: المعاينة قالت «الترميز: cp1256 (تلقائي، ثقة 93%)» وقرأت أول صف `('أحمد', Decimal('900.00'))` صح. يعني الكشف بيعرف الفرق؛ اللي لسه ناقص هو **إن المستخدم يختار الترميز بنفسه** لما الكشف يغلط، وده شغل واجهة محتاج تصميم مش إصلاح سطر.
- الإصلاح (1 يناير 2027) — الجزء اللي كان بيتقال فيه «utf-8 بثقة ١٠٠٪» وبعدها بيفشل التحميل:
  1. الكشف بقى بياخد الذيل كدليل تاني. `_detect_file_encoding` في `src/omni/imports/service.py`: لو أول ٦٤ كيلو كلهم ASCII والملف أطول منهم، آخر ٦٤ كيلو بيروح للمكتشف (`detect_encoding(head, tail=...)` في `src/omni/ingest/encoding.py`)، والذيل بيتحكم لوحده: UTF-8 صارم الأول، وبعده أقرب كود بيدّي حروف عربية.
  2. النسبة في مسار الذيل بقت بين الحروف اللي **مش ASCII**، مش بين كل الحروف — الذيل ٦٤ كيلو معظمهم أرقام إنجليزية، فالنسبة على الكل كانت بتطلع صفر والعربي يضيع.
  3. التحميل: قارئ DuckDB بيفك UTF-8 بس، فملف cp1256 كان بيسقط بـ`Invalid unicode` بعد معاينة صح. `_execute_text` بقى يودّي أي ملف مش UTF-8 على محرّك التدفق اللي بيفك بترميز الكشف.
- القياس بعد الإصلاح على الملف الأصلي نفسه (4000 صف إنجليزي + `أحمد,900.00` في آخر صف، 65,804 بايت cp1256): المعاينة «الترميز: cp1256 (تلقائي، ثقة 99%)» بدل «utf-8، ثقة ١٠٠٪»؛ آخر سطر بيتفك `أحمد,900.00`؛ والتحميل رجّع **4001 صف** وفيه صف عربي واحد، في المسارين (in-memory وstorage). الضوابط: نفس الشكل محفوظ UTF-8 لسه «utf-8» والتحميل 4001؛ ملف ASCII بحت لسه «utf-8، ثقة ١٠٠٪».
- الضابط السلبي: شيل تمرير الذيل → المعاينة ترجع «utf-8، ثقة ١٠٠٪» وتستين يسقطوا؛ شيل تحويل الملفات القديمة لمحرّك التدفق → التحميل يسقط بـ`OMNI-IO-010` («Invalid unicode»).
- تست: `tests/test_a_file_whose_arabic_is_at_the_end_is_read_as_cp1256.py` (٥ تستات: الكشف، الجملة على الشاشة، ضابط UTF-8، ضابط ASCII، والتحميل نفسه).
- قرار المالك (١ يناير ٢٠٢٧): **قايمة ترميز صغيرة جنب المعاينة**، مش زرار «جرّب ترميز تاني».
- الإصلاح (١ يناير ٢٠٢٧) — القايمة: `encodingChooser` في `src/omni/ui/shell/import_screen.py` فيها «تلقائي» (الكشف) · UTF-8 · Windows-1256 · UTF-16، والافتراضي «تلقائي». أي تغيير بيعيد قراءة **نفس** الملف فورًا من غير ما يعيد اختياره. القايمة مخفية على الملفات غير النصية (إكسل/PDF) لأنها مالهاش ترميز. و`_previewer` في `src/omni/desktop.py` بقى ياخد `encoding` ويحطه في `ImportRequest`. اختيار غلط بيرجّع جملة واحدة: «الملف مش بيتقرا بالترميز {encoding}. جرّب «تلقائي».» بكود `OMNI-ING-013`.
- القياس بعد الإصلاح (نافذة الشاشة نفسها، `QT_QPA_PLATFORM=offscreen`، والقارئ الحقيقي `_previewer`): الملف الأصلي → «الترميز: cp1256 (تلقائي، ثقة 99%)» والقايمة ظاهرة على «تلقائي»؛ اختيار Windows-1256 → «الترميز: cp1256 (اختيارك)»؛ اختيار UTF-16 (غلط عن قصد) → «الملف مرفوض — الملف مش بيتقرا بالترميز utf-16. جرّب «تلقائي». — OMNI-ING-013»؛ الرجوع لـ«تلقائي» → cp1256 تاني. ملف xlsx → القايمة مخفية.
- صورة: `/downloads/df144-encoding-chooser.png` (١١٠٠×٦٢٠) — القايمة «الترميز: تلقائي» تحت على الشمال، وسطر الملاحظات فوق بيقول «الترميز: cp1256 (تلقائي، ثقة 99%)»، والجدول 4001 صف.
- تست: `tests/test_the_import_screen_offers_an_encoding_choice.py` (٥ تستات: عناصر القايمة والافتراضي · مخفية على إكسل · الاختيار بيعيد القراءة بنفس الملف · الاختيار الغلط بجملته · الترميز بيوصل للقارئ الحقيقي).
- الحالة: اتصلح — 1 يناير 2027

## DF-145 [C1 · الاستيراد والمدخلات] — خلية أكبر من 1 ميجا في CSV بتمنع الملف من الدخول
- الموضع: `src/omni/ingest/readers.py:32` و`:209`، و`src/omni/ui/window.py:213-215`
- القياس: خلية 1.5 ميجا: المعاينة فشلت والتحميل فشل، ومحرك التحميل نفسه (duckdb) قرأ نفس الملف عادي (صفين). اتنفّذ على d1f656f.
- الأثر على محمد: ملف فيه عمود نص طويل (ملاحظات أو JSON) بيترفض، والرسالة بتقول الترميز أو الفاصل.
- الإصلاح: `CSV_FIELD_LIMIT` بقى ١٦ ميجا بدل ١ ميجا. القياس بعد الإصلاح: ملف فيه خلية ١.٥ ميجا بقى `columns=('id','note')` و`row_count=2`. تست في `tests/test_imports.py`.
- الحالة: اتصلح — 13 ديسمبر 2026

## DF-146 [C4 · الاستيراد والمدخلات] — ملف CSV بامتداد xlsx. بيترفض كإنه مصنف تالف
- الموضع: `src/omni/imports/service.py:243-282`
- القياس: ملف CSV باسم `actually_csv.xlsx`: رفض بـOMNI-IO-010 «تعذّر قراءة المصنف: قد يكون تالفاً أو محمياً بكلمة مرور». اتنفّذ على d1f656f.
- الأثر على محمد: تصدير بنك أو نظام قديم بامتداد xlsx. بيترفض رغم إن البرنامج عنده قارئ CSV شغال.
- الإصلاح: `detect_kind` بيسأل المحتوى قبل ما يثق في الامتداد: لو الامتداد من اللي لازم يكون أرشيف zip (`xlsx`/`xlsm`/`xlsb`/`ods`/`docx`/`pptx`) والملف مش أرشيف (أول ٤ بايتات مش `PK\x03\x04`)، النوع بييجي من البصمة بالبايتات. تست `test_a_csv_named_xlsx_is_read_as_csv` بقى بيمشي عادي (اتشال عنه `xfail`).
- الحالة: اتصلح — 13 ديسمبر 2026
- التغطية: `tests/test_import_lens_gate.py::test_a_csv_named_xlsx_is_read_as_csv` (اتظبط في الاختبار ده)

## DF-147 [C5 · الاستيراد والمدخلات] — ملف PDF محمي بكلمة سر: مفيش خطوة يعملها المستخدم جوه البرنامج
- الموضع: `src/omni/extract/pdf.py:83-89`، وخيار كلمة السر موجود في `src/omni/cli/main.py:828` بس
- القياس: PDF محمي: رفض بـOMNI-EXT-013 «the PDF is password protected»، ومفيش حقل كلمة سر في شاشة الاستيراد. اتنفّذ على d1f656f.
- الأثر على محمد: ملف محمي بكلمة سر طريق مسدود، والرسالة اللي بتوصله بتقول إن الملف تالف.
- الحالة: مفتوح — مسجّل 12 ديسمبر 2026

## DF-148 [D3 · الاستيراد والمدخلات] — حد duckdb المعلن في pyproject بيمنع أي استيراد CSV
- الموضع: `pyproject.toml:26` (`duckdb>=1.0,<2`) مقابل `src/omni/storage/columnar.py:226-227`
- القياس: duckdb 1.0.0 و1.1.3: كل استيراد CSV بيفشل بـ`Binder Error: Invalid named parameter "encoding" for function read_csv`. على 1.2.2 و1.5.6 شغال.
- الأثر على محمد: لو البيئة ركّبت الحد المعلن، كل ملف CSV بيترفض، والرسالة بتقول ترميز أو فاصل.
- الإصلاح: الحد المعلن في `pyproject.toml` بقى `duckdb>=1.2,<2` (النسخة اللي `read_csv(encoding=?)` موجودة فيها؛ المثبّت على 1.5.6 أصلًا). تست في `tests/test_packaging_completeness.py` بيقرا الحد من الملف ويرفض أي حد أقدم من 1.2.
- الحالة: اتصلح — 13 ديسمبر 2026

## DF-149 [D2 · الاستيراد والمدخلات] — مفيش حد لحجم المدخلات غير JSON وPDF
- الموضع: `src/omni/ingest/engine.py:246` و`:328`، و`src/omni/imports/service.py:1018`، و`src/omni/readers/structured.py:537`
- القياس: مقروء من الكود مش متشغّل. الحجم بيتفحص في JSON (64 ميجا، `structured.py:215`) وPDF (128 ميجا، `extract/pdf.py:59`) بس؛ مفيش حد لـCSV أو XML أو DXF أو الصور، والمصنف بيتقرا كله في الرام مرتين.
- الأثر على محمد: ملف ضخم بيوصل للرام قبل أي رفض، والفشل بيطلع كرسالة "تالف".
- الإصلاح (DF-149): `src/omni/imports/limits.py` فيه سقف واحد `INPUT_MAX_BYTES` = 512 ميجا، و`check_input_size` بيقيس بـ`stat` واحدة قبل أي قراءة. النداء الأول في `preview` و`_preview_inline` في `src/omni/imports/service.py` بقى قبل `detect_kind`، فالرفض بيحصل قبل ما الملف يتفتح. الكود `OMNI-RDR-046` والجملة من الكتالوج (`import.limit.too_big`) في العربي والإنجليزي: اسم الملف وحجمه والحد والخطوة اللي بعدها.
- القياس بعد الإصلاح: ملف CSV مساحته 600.0 ميجا (sparse، 629,145,600 بايت) — `preview` رفضه في 0.00 ثانية بكود `OMNI-RDR-046` ورسالة «الملف «d149_big.csv» حجمه 600.0 ميجا، والحد اللي البرنامج بيقراه هو 512.0 ميجا…»، والعملية كلها (بايثون + الاستيراد + الرفض) 0.46 ثانية. ملف 2 صف عادي لسه بيتعاين بـ`row_count=2`.
- تست: `tests/test_a_huge_file_is_refused_before_it_is_read.py` (٣ تستات: الرفض بالحجم والحد، الرفض من مسار الاستيراد نفسه، والملف العادي لسه شغال). الضابط السلبي: شيل النداء من `preview` → التست التاني بيسقط (`1 failed, 2 passed`)، وبرجوعه `3 passed`.
- اللي لسه مفتوح في البند: السقف على مسار الاستيراد (CSV/XML/DXF/الصور/parquet)؛ JSON عنده سقفه الخاص 64 ميجا وPDF 128 ميجا زي ما هما، ما اتغيّروش.
- الحالة: اتصلح — 1 يناير 2027

## DF-150 [B2 · الاستيراد والمدخلات] — زر المعاينة بيفشل بصمت على ملف تالف
- الموضع: `src/omni/ui/shell/import_screen.py:145` و`:148-161`
- القياس: مقروء من الكود مش متشغّل. الـpreviewer بيتنادى من غير try، والاستثناء بيروح للـexcepthook اللي بيكتب في اللوج بس (`src/omni/desktop.py:213-229`).
- الأثر على محمد: يدوس «معاينة» على ملف تالف ومفيش أي حاجة بتحصل على الشاشة.

- **الحالة: اتصلح** (12 ديسمبر 2026) — بالكود: المعاينة بقت بتمسك `OmniError` وتعرض الكود والرسالة (تست في `tests/test_ui_import_measurement.py`).
## DF-151 [B3 · الاستيراد والمدخلات] — الجملة العربية اللي بتقول السبب بتتبدّل في الواجهة قبل ما توصل
- الموضع: `src/omni/ui/shell/controller.py:1548` مقابل `src/omni/imports/service.py:914`
- القياس: مقروء من الكود مش متشغّل. الواجهة بتبعت `explain(message)` بدل نص الخطأ، فالرسالة اللي الخدمة بتبنيها مش بتتعرض.
- الأثر على محمد: نص فيه السبب والخطوة موجود في الكود وبيضيع قبل الشاشة.
- الإصلاح: `user_reason(message)` في `failures.py`: لو النص فيه حروف عربية فهو جملة الخدمة المكتوبة للمستخدم وبتوصل زي ما هي، وغير كده بيمشي على `explain` زي الأول. و`controller._on_load_failed` بقى بينادي `user_reason` بدل `explain`. تست في `tests/test_ui_failure_messages.py`: نص الخدمة العربي بيرجع زي ما هو، والاستثناء الإنجليزي لسه بيتترجم.
- الحالة: اتصلح — 13 ديسمبر 2026

## DF-152 [E1 · الاستيراد والمدخلات] — عدّاد الصفوف في المعاينة بيعدّ سطور مش صفوف
- الموضع: `src/omni/imports/service.py:386-390` و`:432`
- القياس: ملف فيه خلية بثلاث سطور: المعاينة قالت 4 صفوف، والجدول فيه 2. اتنفّذ على d1f656f.
- الأثر على محمد: رقم الصفوف اللي بيشوفه قبل التحميل غلط.
- الإصلاح (510be8a): العدّاد بيمشي على نفس القارئ اللي التحميل بيمشي عليه (`iter_text_rows`) بدل ما يعدّ سطور الملف، فخلية فيها سطرين بقت صف واحد زي ما هي في الجدول.
- الحالة: اتصلح — 13 ديسمبر 2026

## DF-153 [E2 · الاستيراد والمدخلات] — سطور فاضية قبل الهيدر بتخلي المعاينة تقول صفر أعمدة
- الموضع: `src/omni/imports/service.py:404-445`
- القياس: ملف بثلاث سطور فاضية قبل الهيدر: المعاينة عرضت 0 أعمدة و3 ملاحظات بتقول «غالبًا فاصلة آلاف مش مقتبسة»، والتحميل نفسه نجح بصفين وأعمدة صحيحة. اتنفّذ على d1f656f.
- الأثر على محمد: المعاينة بتقول له إن ملفه بايظ وهو سليم.
- الإصلاح: السطور الفاضية قبل الهيدر بتتخطّى في المعاينة وفي عدّ الصفوف (نفس اللي التحميل بيعمله). القياس بعد الإصلاح على ملف بيبدأ بتلات سطور فاضية: `columns=('name','amount')`، `row_count=2`، صفر ملاحظة «فاصلة آلاف». تست في `tests/test_imports.py`.
- الحالة: اتصلح — 13 ديسمبر 2026

## DF-154 [E4 · الاستيراد والمدخلات] — فلتر نافذة الفتح بيخفي معظم الصيغ المدعومة
- الموضع: `src/omni/branding/strings/ar.json:179` و`src/omni/branding/strings/en.json:179`
- القياس: الفلتر = «ملفات بيانات (*.csv *.tsv *.txt *.xlsx *.xls *.parquet)»، والـPDF وDXF وJSON وXML والصور والكشوف البنكية (ofx/mt940/camt) وeml/msg/sqlite كلهم في `SUPPORTED_KINDS`. اتنفّذ على d1f656f.
- الأثر على محمد: بيدوّر على ملف PDF في نافذة الفتح ومش لاقيه، ولازم يختار «كل الملفات» كل مرة.
- الإصلاح: الفلتر مابقاش نص مكتوب بالحرف. `supported_file_patterns()` في `imports/service.py` بيتولّد من `SUPPORTED_KINDS` (٣١ امتداد)، والنافذتين (`controller.py` و`import_screen.py`) بيمرّروه في الجملة `shell.controller.file_filters` = «ملفات بيانات ({patterns});;كل الملفات (*)». فمستحيل الفلتر والقارئ يفترقوا تاني.
- تست: `tests/test_import_lens_gate.py::test_the_open_dialog_offers_every_supported_extension` — كل امتداد في `SUPPORTED_KINDS` لازم يكون في الفلتر، والجملة لازم تحمل `*.pdf` و`*.dxf` و`*.mt940` و`*.png`.
- الحالة: اتصلح — 13 ديسمبر 2026

## DF-155 [E3 · الاستيراد والمدخلات] — تعليمات تحويل DWG مش بتوصل للمستخدم
- الموضع: `src/omni/readers/dxf.py:57-62` و`:248-249` مقابل `src/omni/imports/service.py:59-95`
- القياس: ملف `plan.dwg`: رفض بـOMNI-IO-003 بقائمة امتدادات مدعومة، مش خطوات التحويل المكتوبة في `dxf.py`. اتنفّذ على d1f656f.
- الأثر على محمد: التعليمات اللي بتقول له يحوّل الملف من AutoCAD أو Revit مابتوصلهوش.
- الإصلاح: `detect_kind` في `imports/service.py` بيرفض `.dwg` بـ`DWG_STEPS` اللي في `readers/dxf.py` (خطوات AutoCAD وRevit) بدل الرفض العام بقايمة الامتدادات. الاستيراد بيستوردها جوّه الفرع عشان `ezdxf` بيتحمّل مع القارئ.
- تست: `tests/test_readers_dxf.py::test_the_import_screen_gets_the_same_dwg_steps` — الرسالة فيها «Save As» و«DXF» و«Revit»، ومفيهاش «المدعوم:» (يعني مش قايمة الامتدادات).
- الحالة: اتصلح — 13 ديسمبر 2026

## DF-156 [UX-1 · الواجهة] — التشغيل العادي بيعرض بيانات وشاشات بتقول «مفيش جدول» [مانع]
- الموضع: src/omni/desktop.py:298 (فرع المشروع النموذجي) مقابل src/omni/desktop.py:318 (توصيل الشاشات بيحصل بس لو الملف جاي من سطر الأوامر أو --demo)
- القياس: شغّلت البرنامج من غير وسائط على d1f656f: شبكة البيانات 36 صفًا، و`shell.assurance._source = None`، و`analysis.source = None`، و`review._model = None`، و`cross_source._source = None`؛ ودوسة `assurance.run_scan()` رجّعت «لا جدول مفتوح بعد.»
- الأثر على محمد: يفتح البرنامج، يشوف بيانات، يروح يفحص فيقاله مفيش جدول — يفتكره بايظ أو يستورد الملف كل مرة.
- **اتصلّح** (17 ديسمبر 2026): النداء اللي بيوصل الشاشات (`Shell._after_load`) كان محبوس على
  مسارين بس (`--file` و`--demo`)؛ بقى بيتنادى على **كل** مسار، ومنهم المشروع النموذجي الافتراضي.
  القياس على نفس الحالة اللي في البند (تشغيل من غير وسائط، `ledger-sample`): الشبكة **٣٦ صفًا ·
  ٦ أعمدة**، والتحليل بيقول **«٣٦ صفًا · ٥ أعمدة · مفيش صفوف مكررة»** (كان `analysis.source = None`)،
  و`review._model` موجود، و`assurance._source = (connection, 'src')`، و`cross_source._connection`
  اتصال حقيقي. الحارس: `tests/test_df156_plain_run_wires_the_screens.py` = **`2 passed`** —
  وفيه تجربة عكسية بشيل النداء، فالشاشات بترجع فاضية زي البند بالظبط.
- الحالة: اتصلح — 17 ديسمبر 2026

## DF-274 [UI-4 · الواجهة] — بناء النافذة بيكسر العملية على ويندوز (`access violation`) [مانع]
- الموضع: `src/omni/ui/shell/trust.py:62-64` (`ConfidenceBadge.__init__`) مع `src/omni/ui/window.py:519`.
- القياس: رن `50152814098` على `windows-2022`، جوب «Which UI file kills the interpreter» (السويت كلها في عملية واحدة): **`Windows fatal exception: access violation`**، والمكدس `trust.py:86 _refresh` ← `trust.py:64 __init__` ← `window.py:519 _build_ribbon` ← `window.py:155 __init__` ← `app.py:120 main_window`. العملية بتقف، فباقي الملفات مابشتغلش خالص (`2 skipped, 1 error`).
- الأثر على محمد: البرنامج بيقفل من غير رسالة في نص فتح النافذة — على ويندوز، ومع التستات في عملية واحدة.
- السبب: `__init__` كان بيكتب `self._confidence` وبينادي `self._text()`/`self._tone()` **قبل** `super().__init__()`، فأول `self.style()` جوه `_refresh` بيقرا كائن Qt لسه مش متولّد.
- **اتصلّح** (17 ديسمبر 2026): الكلام واللون بقوا بيتحسبوا من القيمة في دالة مستقلة (`_score_text`) قبل `super().__init__()`، و`self` مابيتلمسش غير بعد ما الكائن يتولّد. القياس محليًا: `ConfidenceBadge(None)` = «بدون درجة ثقة»/`neutral`، و`ConfidenceBadge(Confidence(score=0.87, source="المحرك"))` = «درجة الثقة 87%»/`success`. الحارس: `tests/test_no_self_access_before_super_init.py` = **`2 passed`** — بيمسح كل `__init__` في `src/omni/ui` ويرفض أي إسناد لـ`self.<attr>` قبل `super().__init__()`، والتجربة العكسية على نسخة `HEAD` من نفس الملف: بيرصد السطر **62** قبل **63**.
- الحالة: اتصلح — 17 ديسمبر 2026 (**التحقق النهائي**: جوب «Which UI file kills the interpreter» على ويندوز لازم يبقى أخضر)

## DF-157 [UX-2 · الواجهة] — صف الإجمالي بيركب فوق سطر التذييل في جداول الشاشات [مانع]
- الموضع: src/omni/ui/components/data_table.py:1310-1338 (`_snap_view_height`) مع 1029-1031 (ترتيب الشبكة وصف الإجمالي والتذييل في التخطيط)
- القياس: شاشة التحليل على ملف العينة (36 صفًا)، نافذة 1440×900 (نفس المقاس اللي desktop._run بيحطّه): صف الإجمالي «2,545,485.54» مترسوم فوق سطر التذييل «عرض 1 إلى 12 من 36 صفًا · لكل صفحة 50 صفًا»، والاتنين مش مقروئين. مفيش تست على الهندسة دي في tests/test_ui_components_table.py.
- الأثر على محمد: مش شايف إجمالي العمود ولا هو واقف فين من الجدول.
- **اتصلّح** (17 ديسمبر 2026): الهندسة الحالية سليمة على نفس الحالة اللي في البند — شاشة التحليل،
  ٣٦ صفًا، نافذة ١٤٤٠×٩٠٠، والإجمالي `2,545,485.54` مربوط: **الشبكة `0..590` · الإجمالي `590..616` ·
  التذييل `616..636`**، مفيش تقاطع ولا تراكب. والاتنين اللي كانوا في البند (٣٦ صفًا و٣ صفوف) مفحوصين.
  الحارس: `tests/test_df157_total_row_sits_above_the_footer.py` = **`3 passed`** — وفيه تجربة عكسية
  بتحرّك الإجمالي على التذييل وتتأكد إن التقاطع بيتمسك.
- الحالة: اتصلح — 17 ديسمبر 2026

## DF-158 [UX-3 · الواجهة] — فشل البدء مش بيوصل للمستخدم في نسخة ويندوز
- الموضع: src/omni/desktop.py:489-500 (الرسالة بتتكتب على stderr) مع packaging/omnianalyzer.spec:232 (`console=False`)
- القياس: شغّلت `python -m omni.desktop --file /tmp/broken.xlsx` (ملف نصي بامتداد xlsx): exit=1، والجملة العربية «تعذّر قراءة المصنف… (OMNI-IO-010)» طلعت على stderr بس. البناء نافذة بدون كونسول، فالمستخدم مشافش لا نافذة ولا رسالة.
- الأثر على محمد: يدوس على ملف بـ«افتح بواسطة» ومفيش أي حاجة تحصل، ومش عارف السبب.
- الحالة: اتصلح (١ يناير ٢٠٢٧) — **الفشل بقى بيطلع في نافذة، مش على stderr بس.**
  **اللي اتعمل:** `tell_the_user_failure(message, code)` في `omni/desktop.py`: بيعرض صندوق رسالة Qt (`QMessageBox.critical`) فيه الجملة والكود ومسار اللوج، ولو Qt نفسها هي اللي وقعت بينزل لـ`MessageBoxW` من ويندوز مباشرة، ولو مفيش الاتنين بيرجّع False. والفرعين اللي بيفشلوا في `main` (خطأ مقصود `OmniError` وخطأ غير متوقع) بينادوا عليها بعد ما يكتبوا على stderr وفي اللوج — يعني اللوج فضل زي ما هو والرسالة بقت توصل.
  **القياس:** `main(["--file", broken.xlsx])` (ملف نصي بامتداد مصنف) → exit **١**، والنافذة اتعرضت بالجملة والكود `OMNI-…`، واللوج فيه `OMNI-STARTUP-FAILED` والكود. وقبل التغيير نفس النداء كان بيكتب على stderr بس.
  **حارس:** `tests/test_a_startup_failure_reaches_the_user.py` (٣ تستات: نافذة عند الفشل · الفشل في اللوج · الدالة نفسها بتعرض صندوق رسالة فيه الكود). **النفي:** شلت النداءين من `main` → `1 failed`؛ رجّعت → `3 passed`. ومعاها **٤٤ passed · ١ skipped** على `-k "desktop or startup or launcher"`.
  **اللي لسه مش متحقّق:** **مفيش تشغيل على ويندوز بعد التغيير** — التست بيثبت إن الدالة بتتنادى وإنها بتعرض صندوق، مش إن الصندوق بيظهر على نسخة مبنية بلا كونسول. ده يحتاج رن على ويندوز (أو صورة من نسخة مبنية).

## DF-159 [UX-4 · الواجهة] — أي عطل في الفحص بيتشخّص «عمود أرقام فيه نص»
- الموضع: src/omni/ui/shell/assurance_screen.py:605-610 (`except Exception` → `shell.assurance.scan_failed`)
- القياس: مقروء من الكود مش متشغّل — ماقدرتش أطلّع استثناء غير اللي النص بيوصفه من مسار الفحص. النص نفسه ثابت في branding/strings/ar.json: «الفحص ما اشتغلش: عمود المفروض يكون أرقام فيه قيم مش أرقام. نظّف العمود أو استبعده وجرّب تاني.»
- الأثر على محمد: عطل تاني (اتصال، عمود ناقص، ملف مقفول) بيوديه ينضّف عمود سليم.
- الحالة: اتصلح (١ يناير ٢٠٢٧) — **الشاشة بقت تقول السبب اللي جه، مش جملة واحدة لكل عطل.**
  **اللي اتعمل:** `run_scan` بقى يمسك الاستثناء نفسه ويبني الحصيلة بـ`arabic_reason(error, fallback_ar=str(error))` عبر مفتاح جديد `shell.assurance.scan_failed_reason` («الفحص ما اشتغلش: {reason}» في العربي، «The scan did not run: {reason}» في الإنجليزي). المفتاح القديم `shell.assurance.scan_failed` سايب زي ما هو (مش مستخدم في المسار ده، ومش بنمسح نص ممكن حد تاني بيستدعيه).
  **القياس:** شاشة فحص على جدول حقيقي، والفشل متزرّع باستثناءات مختلفة: `PermissionError("الملف مقفول في برنامج تاني")` → الحصيلة فيها «مقفول» · `ConnectionError("الاتصال بالخدمة اتقطع")` → فيها «اتقطع»، والجملتين **مختلفين**، والجملة الثابتة القديمة مش موجودة في أي منهما.
  **حارس:** `tests/test_a_scan_failure_names_its_reason.py` (٢ تستات). **النفي:** رجّعت الجملة الثابتة → `2 failed`؛ رجّعت → `2 passed`. ومعاها **٤٧٣ passed · ٥ skipped** على `-k "assurance or scan or strings or catalog"` (الكاتالوج في اللغتين لسه متسق).
  **اللي لسه مش متحقّق:** مفيش عطل حقيقي من مسار المستخدم (ملف مقفول فعلًا على ويندوز) اتجرّب — الفشل متزرّع في التست. النص الجديد نفسه بيستقبل أي رسالة من `arabic_reason`، ولو الرسالة إنجليزي على شاشة عربية هتطلع إنجليزي — مسجّل هنا كي ما يتقراش كإنه متحقّق.

## DF-160 [UX-5 · الواجهة] — أقل مقاس للنافذة أكبر من لابتوب 1366×768
- الموضع: مقاس من `window.minimumSizeHint()` = 1395×850 على d1f656f (النافذة بترفض تصغر: طلبت 1366×768 فرجّعت 1395×890، وطلبت 1280×800 فرجّعت 1395×890)
- القياس: probe5.py على d1f656f، تلات مقاسات مطلوبة، والناتج المقاس مطبوع لكل واحد.
- الأثر على محمد: على شاشة 1366×768 النافذة مش بتدخل، والتذييل وصف الإجمالي بيقعوا برّه الشاشة.
- الحالة: اتصلح — ٣٠ ديسمبر ٢٠٢٦. **مقاس على الشجرة الحالية:** `minimumSizeHint()` بقى **734×563** (كان 1395×850 على `d1f656f`)، و`minimumSize()` **900×0**. طلبت 1366×768 → رجّعت **1366×768**؛ 1280×800 → **1280×800**؛ 1280×720 → **1280×720**. وعلى 1366×768 بعد `show()`: **165 عنصر ظاهر جوّه النافذة وصفر برّاها** — فالتذييل وصف الإجمالي مش واقعين برّه الشاشة. الحارس: `tests/test_ui_window.py::test_the_window_opens_inside_a_1366x768_laptop_screen` و`test_the_window_really_shrinks_to_1280x720` و`test_n6_the_window_stays_inside_the_screen_after_show` و`test_the_content_scroll_has_no_horizontal_bar` — الأربعة **PASSED على `windows-2022`** في الرن `52789139253` (الملفين مع بعض: `24 passed in 31.83s`).

## DF-161 [UX-6 · الواجهة] — النسخة الإنجليزية هتطلع نص LTR في تخطيط RTL (سؤال مش عيب مثبت)
- الحالة: مفتوح — كان الإدخال ده بلا سطر حالة، فالسطر اتضاف (12 ديسمبر 2026)
- الموضع: ui/app.py:32 و ui/brand.py:62-67 بيحددوا الاتجاه من اللغة، لكن ui/window.py:95، ui/grid.py:782، ui/inspector.py:62، ui/rules_panel.py:68، ui/shell/palette.py:39، ui/shell/onboarding.py:112، ui/designer.py:142/226/325/549/656، ui/pipeline.py:197، ui/shell/b_shell.py:233 بيفرضوا RightToLeft من الكود
- القياس: مقروء من الكود مش متشغّل — ماجرّبتش بناء `locale: "en"` من ملف هوية.
- الأثر على محمد: مالوش أثر دلوقتي؛ بيبقى عيب لحظة ما حد يبيع نسخة إنجليزية.
## DF-162 [WIRE-2 · التوصيل] — الفحوص المحاسبية مكتوبة ومش موصولة، والمحرك فيه نسخة تانية منها
- الموضع: src/omni/assurance/sod.py:85، src/omni/assurance/threeway.py:164، src/omni/assurance/vendors.py:61، src/omni/assurance/aging.py:78، src/omni/assurance/workingpaper.py:54، src/omni/assurance/sampling.py:119,167؛ والمكرر: src/omni/assurance/engine.py:435,737,934,960
- القياس: grep على src/omni/ui وsrc/omni/cli = صفر نداء لـ check_sod / threeway.match / duplicate_vendors / age / workingpaper / mus_sample / stratified_sample. الشاشة بتنادي run_assurance بس (ui/shell/assurance_screen.py:21,593). ومقروء من الكود مش متشغّل: المحرك بيستخدم try_cast (engine.py:449)، فعمود ترقيمه نصي زي INV-000123 بيخرج من فحص الفجوات.
- الأثر على محمد: ممكن يقول لعميل عنده فصل مهام ومطابقة ثلاثية وأوراق عمل، ومش هيلاقي زرار يعملها.
- الحالة: مفتوح — مسجّل 12 ديسمبر 2026 [مانع]

## DF-163 [WIRE-3 · التوصيل] — ميزان المراجعة وكشف الحساب والنسب والانحرافات: دوال بلا أي نداء
- الموضع: src/omni/reporting/statements.py:119,207؛ src/omni/fiscal/ledger.py:126؛ src/omni/fiscal/ratios.py:74,205؛ src/omni/fiscal/variance.py:135
- القياس: grep على src/omni/ui وsrc/omni/cli لـ trial_balance( / customer_statement( / compute_ratios( / variance_report( = صفر.
- الأثر على محمد: المحرك بيطلع ميزان ونسب، ومفيش شاشة ولا أمر بيطلعهم للمحاسب.
- الحالة: مفتوح — مسجّل 12 ديسمبر 2026 [مانع]

## DF-164 [WIRE-1 · التوصيل] — 82 موديول بلا طريق للمستخدم، والسجل بيعدّهم «خلص»
- الموضع: docs/register/OMNI-PROMPTS-REGISTER-370-items.md:20-25
- القياس: python3 scripts/access_map.py على d1f656f = 420 موديول، 338 موصول، 82 غير موصول (13,289 سطر). وعدّ صفوف السجل = 313 «خلص» مقابل 304 في جدول الحالات، و18 جزئي مقابل 22.
- الأثر على محمد: السجل اللي بيتبعتله بيقول «خلص» على بنود كودها مفيش طريق ليه، وجدول الحالات بيناقض صفوفه.
- إعادة قياس (1 يناير 2027) على `22646b4` بخريطة الوصول المتولّدة: **60 موديول غير موصول** (كان 82 على d1f656f)، **9,272 سطر** فيهم. التوزيع: analysis 9 · viz 6 · ui 6 · fiscal 4 · engineering 4 · datasci 4 · assurance 3 · batch 3 · service 3 · assistant 3 · reporting 2 · rules 2 · storage 2 · notebook 2 · personas 2 · business 1 · api 1 · plugins 1 · launcher 1 · readers 1.
  وأكبر الستة: `omni.ui.views.dashboards` 757 · `omni.viz.entry` 550 · `omni.assistant.commands` 366 · `omni.analysis.cross_source.benchmark` 339 · `omni.rules.jurisdictions` 310 · `omni.analysis.linkage` 307.
  **وشقّ التاني من البند اتقفل:** جدول الحالات بقى بيطابق الصفوف (`scripts/register_inventory.py --check` بيعدّي).
- الحارس (1 يناير 2027): `docs/access-map-orphans.baseline` فيه الـ60 بالاسم، و`tests/test_no_new_module_is_unreachable.py` بيمنع أي موديول جديد من غير طريق، وبيجبر القايمة تتقلّص لما موديول يتوصل (مطابقة تامة، مش حد أقصى).
  الضوابط السلبية: سطر زيادة في البازلاين → التست التاني بيسقط · شيل `omni.viz.entry` من البازلاين → التست الأول بيسقط.
- اللي لسه مفتوح: **التوصيل نفسه** — كل موديول يا إما ياخد طريق من شاشة/أمر يا إما يتشال. ده شغل بند-بند (‏9,272 سطر)، مش دفعة واحدة.
- الحالة: جزئي — الرقم متقاس ومحمي بحارس، والتوصيل لسه

## DF-165 [WIRE-4 · التوصيل] — وضع الخدمة والـAPI والدفعات بلا نقطة تشغيل
- الموضع: src/omni/service/server.py:140؛ src/omni/cli/main.py:94,108,118,824؛ pyproject.toml:129-132
- القياس: make_server مش متنادية في أي مكان في src، ومفيش __main__ في service/، والـCLI فيه 4 أوامر. (السجل بيسجّل P1-28 وP14-03..P14-06 «خلص».)
- الأثر على محمد: وضع الخدمة اللي ممكن يتباع كترخيص مش ممكن يتشغّل من أي حاجة في الشيب.
- الحالة: مفتوح — مسجّل 12 ديسمبر 2026 [مانع]

## DF-166 [WIRE-5 · التوصيل] — المساعد العربي/الإنجليزي مكتوب ومش موصول
- الموضع: src/omni/assistant/commands.py:167
- القياس: grep لـ omni.assistant في src بره مجلده = صفر. (السجل P21-54..57 «خلص».)
- الأثر على محمد: «الأوامر بالعربي» مش موجودة في البرنامج.
- الحالة: مفتوح — مسجّل 12 ديسمبر 2026 [مانع]

## DF-167 [WIRE-6 · التوصيل] — قارئ البنك متكرر مرتين، وشاشة داشبورد كاملة ميتة
- الموضع: src/omni/bank/read.py:1 مقابل src/omni/readers/bank.py:425؛ src/omni/ui/views/dashboards.py:202
- القياس: omni/bank (619 سطر، 3 صيغ) بلا مستورد في src (orphan في access_map)؛ الشغال readers/bank.py عبر imports/statement.py:17. ui/views/dashboards.py (757 سطر) بلا مستورد، والسبب مكتوب في ui/shell/controller.py:233-236.
- الأثر على محمد: إصلاح في قارئ البنك مش بيوصل للتانى، وتستات بتطمن على كود مش شغال.
- الحالة: مفتوح — مسجّل 12 ديسمبر 2026

## DF-168 [WIRE-7 · التوصيل] — موديول قياس اتشحن جوه الحزمة، وتسمية الأعمدة في SQL ليها تلات إجابات
- الموضع: src/omni/personas/tasks.py:1؛ src/omni/core/sql_ident.py:1-8؛ src/omni/assurance/engine.py:232؛ src/omni/viz/aggregate.py:76
- القياس: personas مستدعاة من scripts/persona_tasks.py:17 والتستات بس، والـorphans زادوا من 80 لـ82 في النسخة دي. sql_ident.py بيقول إنه «المكان الوحيد» للتسمية، وفيه اتنين تانيين شغالين بقواعد مختلفة (engine بيرفض الاسم، viz بيقتبسه بشرط).
- الأثر على محمد: كود قياس بيتشحن في المثبّت، واسم عمود فيه علامة تنصيص بيتعامل معاه تلات طرق.
- الحالة: مفتوح — مسجّل 12 ديسمبر 2026

## DF-169 [WIRE-8 · التوصيل] — خريطة الوصول أرقامها قديمة
- الموضع: docs/access-map.md:3-4
- القياس: الملف بيقول 393 موديول / 310 موصول / 83 غير موصول؛ نفس الأداة على d1f656f بتطلع 420 / 338 / 82.
- الأثر على محمد: الخريطة اللي بيتعتمد عليها لتقييم «إيه اللي شغال» مش محدّثة.
- الإصلاح (1 يناير 2027): الملف اتولّد تاني من الأداة نفسها على الشجرة الحالية: **494 موديول · 434 موصول · 60 غير موصول** (كان 393 / 310 / 83)، و«مفيش شاشة أو أمر بيستوردها مباشرة» بقى **267** (كان 262). الجدول بالباك اتولّد كله، فكل صف بيتطابق مع الشجرة.
- الحارس: `scripts/access_map.py --check` بقى يقارن الملف اللي في `docs/` بما بتطلع الأداة من الشجرة، وتست `tests/test_the_access_map_counts_the_tree.py` بيشغّله. الضابط السلبي: رجّعت رقم `393` في الملف → التست سقط.
- الحالة: اتصلح — 1 يناير 2027

## DF-170 [DOC-1 · التوثيق وإعادة البناء] [مانع] — بناء الـexe المكتوب بيقف على OCR ناقص، والتوثيق ساكت عنه
- الموضع: `README-BUILD.md:79`، `packaging/omnianalyzer.spec:74-85`، `packaging/ocr_bundle.py:30`، `packaging/build-win.ps1:68`
- القياس: `pyinstaller packaging/omnianalyzer.spec` على d1f656f → exit 1: `this build would ship without OCR: vendor/tesseract is missing`. و`ocr_bundle.problems(Path('.'))` → `['vendor/tesseract is missing']`. و`README-BUILD.md` و`packaging/WINDOWS-BUILD-STEPS.md` فيهم صفر إشارة لـ`vendor/tesseract` أو `BUNDLED-OCR.md` أو `OMNI_ALLOW_NO_OCR`
- الأثر على محمد: أي حد بيبني من المكتوب بيوقف في الخطوة الخامسة ويرجّعله «الملفات ناقصة»، والحل موجود في ملف جوه نفس الزيب ومحدش بيوصله.
- **اتصلّح** (17 ديسمبر 2026): `README-BUILD.md` بقى بيقول قبل خطوة البناء إن الـspec بيرفض يبني بلا `vendor/tesseract`، وبيسمّي `BUNDLED-OCR.md` و`OMNI_ALLOW_NO_OCR` كمسارين. الحارس: `tests/test_build_docs_are_true.py::test_the_build_doc_names_what_the_spec_requires` و`::test_the_spec_really_refuses_without_the_ocr_folder`.
- الحالة: اتصلح — 17 ديسمبر 2026

## DF-171 [DOC-2 · التوثيق وإعادة البناء] [مانع] — أمر التسطيب المكتوب بيخلّي الاختبارات تستحيل
- الموضع: `README.md:29`، `Makefile:6`، `docs/START-HERE.md:77`، `docs/dev/guide.md:56` مقابل `.github/workflows/pr-checks.yml:54` و`.github/workflows/ci.yml:55`
- القياس: `pip install -e ".[dev]"` ثم `pytest --collect-only -q` على d1f656f → **36 خطأ تجميع** و6312 اختبار؛ كل الأخطاء `No module named 'PySide6'`/`shiboken6`. وبعد `-e ".[dev,ui]"` → **7225 اختبار، صفر أخطاء**
- الأثر على محمد: اللي بيتبع README أو الـMakefile مش بيقدر يشغّل ولا اختبار، ويفتكر الكود بايظ.
- **اتصلّح** (17 ديسمبر 2026): `README.md` · `Makefile` · `docs/START-HERE.md` · `docs/dev/guide.md` كلهم بقوا `pip install -e ".[dev,ui]"`، والحارس بيمنع رجوع الأمر القديم في أي ملف منهم: `tests/test_build_docs_are_true.py::test_the_install_command_brings_the_ui_with_it` (وبيتأكد إن `ui` لسه في `pyproject.toml`).
- الحالة: اتصلح — 17 ديسمبر 2026

## DF-172 [DOC-3 · التوثيق وإعادة البناء] [مانع] — خطوات التحقق من الإصدار مكتوبة على 0.1.0 والفعلي 0.1.7
- **اتصلّح** (17 ديسمبر 2026): أمثلة الناتج في `START-HERE.md` (سطرين: `omni 0.1.8` كان) وفي
  `docs/dev/guide.md` بقت على **`omni 0.1.10 (engine 0.1.0)`** — نفس رقم بلوك الأرقام المولّد من
  الحزمة — و`guide.md` بقى بيقول اسم المثبّت **`OmniAnalyzer-Setup-<الإصدار>.exe`** بإصدار الشجرة
  الحالية بدل رقم قديم، وبيوضّح إن التحقق بيحصل في جوب المثبّت في الـCI.
  الحارس: `tests/test_docs_version_matches_the_package.py` = **`3 passed`** — بيقارن كل
  `omni X.Y.Z (engine …)` في الوثائق التشغيلية بـ`omni.__version__`، ويرفض اسم مثبّت بإصدار قديم
  إلا في سطر تاريخي (بيشاور على `BUILD-RECORD` أو سطر مقتبس). التجربة العكسية على الوثائق القديمة:
  **`3 failed`**.
- الموضع: `packaging/WINDOWS-BUILD-STEPS.md:64,73,76,89`، `README-BUILD.md:58`، `docs/START-HERE.md:92,146,152`، `docs/dev/guide.md:81,180` مقابل `src/omni/__init__.py:22`
- القياس: `omni version` → `omni 0.1.7 (engine 0.1.0)`؛ `omni-desktop --version` → `OmniAnalyzer 0.1.7`. والوثيقة بتقول «لو طلع أي حاجة غير 0.1.0 بلاش تكمل للمثبت»
- الأثر على محمد: الباني بيشوف 0.1.7، يقارن بـ0.1.0، يفتكر البناء غلط ويوقف الشغل وهو سليم.
- **اتصلّح** (2026-12-12 على `691c94d`): كل المواضع بقت 0.1.8، والقياس من الشجرة (والتبويبات بقت **14** بعد ما اتضاف تاب الضريبة، وده المقاس الفعلي على الرأس الحالي): — من الهيستوري القديم قبل إعادة تكوين الريبو ١١ ديسمبر — مش قابل للتحقق من الشجرة الحالية
  `omni version` → `omni 0.1.8 (engine 0.1.0)` · `omni-desktop --version` → `OmniAnalyzer 0.1.8` ·
  `--check` → `OmniAnalyzer 0.1.8: دفتر أستاذ تجريبي • 36 صفًا • 6 عمودًا • 14 تبويبًا • المظهر light`.
  و`packaging/test-kit/اقرا-قبل-الاختبار.md:13` كان لسه بيقول `OmniAnalyzer 0.1.0` واتصلّح لـ`0.1.8`،
  وسطر «6 تبويبات» فيه بقى 14 بالاسم بعد ما اتعّدت التبويبات على الشجرة
  (`window.tabs.count()` = 14، زي ما `--check` بيطبع «14 تبويبًا» — الرقم 13 كان من قبل تاب الضريبة). وادعاء إن رن `48486316272` أنتج `Setup-0.1.8` في (مصدره اتلاشى في إعادة تكوين الريبو ١١ ديسمبر)
  `docs/START-HERE.md` و`docs/dev/guide.md` كان غلط — الرن ده أنتج `Setup-0.1.0`.
- الحالة: **مقفول** — 2026-12-12 (التحقق: الأوامر اللي فوق على `691c94d`). — من الهيستوري القديم قبل إعادة تكوين الريبو ١١ ديسمبر — مش قابل للتحقق من الشجرة الحالية
## DF-173 [DOC-4 · التوثيق وإعادة البناء] [مانع] — بوابة الأنواع `make types` حمرا
- الموضع: `README.md:44-50`، `docs/START-HERE.md:115-140` مقابل `src/omni/extract/tables.py:242,244,252,254,275,276`، `src/omni/reporting/pdf.py:85,106,107,128,177`، `src/omni/assurance/threeway.py:202,208`، `src/omni/storage/columnar.py:142`، `src/omni/ui/shell/analysis.py:154`، `src/omni/core/licence.py:63`، `src/omni/viz/axis.py:71`، `src/omni/bank/model.py:47`، `src/omni/bank/read.py:42`، `src/omni/validation/confidence.py:91`، `src/omni/reporting/table_report.py:285`
- القياس: `python -m mypy` على 84b3705 (mypy المثبّت في `[dev]`، 432 ملف) → **48 خطأ في 12 ملف** (أكبر مصدر `reporting/pdf_arabic.py` بـ22 و`extract/signatures.py` بـ3). الرقم القديم («31 لـ23») كان مقاس على **الملفات المتغيّرة** زي `pr-checks`، والبوابة المكتوبة `make types` = `python -m mypy` على الشجرة كلها. القرار: البوابة تفضل على الشجرة كلها، والرقم في الوثيقة هو 48.
- و`ruff check` على `src` و`tests` و`scripts` أخضر
- **اتصلّح** (17 ديسمبر 2026): `make types` بقى بينادي `scripts/check_mypy_baseline.py` بدل `python -m mypy`، فالبوابة بتمسك **زيادة** الدين مش وجوده. القياس على `9faa2c1`: `mypy debt: 66 error(s) in 19 file(s); baseline 66 in 19` و exit 0. والوثيقة (`README.md` · `docs/START-HERE.md`) بقت بتقول «على خط أساس `ci/mypy-baseline.txt`» بدل «مفيش أخطاء»، وسطر «`make types` لم يُختبر» اتشال وبقى فيه القياس. الحارس: `tests/test_build_docs_are_true.py::test_the_types_gate_runs_on_the_baseline` و`::test_the_docs_describe_the_types_gate_as_a_baseline` و`::test_the_baseline_file_exists_and_is_counted`.
- الحالة: اتصلح — 17 ديسمبر 2026

## DF-174 [DOC-5 · التوثيق وإعادة البناء] — سطر الناتج المتوقع في README-BUILD غلط في النسخة والتبويبات
- الموضع: `README-BUILD.md:56-59` مقابل `src/omni/desktop.py:507-513`
- القياس: `QT_QPA_PLATFORM=offscreen omni-desktop --check` → `OmniAnalyzer 0.1.7: دفتر أستاذ تجريبي • 36 صفًا • 6 عمودًا • 13 تبويبًا • المظهر light` وسطر تاني `commercial=False licence=open`. المكتوب: 0.1.0 و4 تبويبات وسطر واحد
- الأثر على محمد: أي مقارنة بين الناتج والمكتوب بتطلع فرق، فيفتكر فيه عيب.
- الإصلاح: `README-BUILD.md` بقى يقول «المتوقع سطرين» وبيوري السطر التاني `commercial=False licence=open` ومعناه. الناتج المقاس على الشجرة: `OmniAnalyzer 0.1.8: دفتر أستاذ تجريبي • 36 صفًا • 6 عمودًا • 14 تبويبًا • المظهر light`.
- تست: `tests/test_build_docs_match_the_tree.py::test_the_build_readme_shows_both_lines_of_the_startup_check`.
- الحالة: اتصلح — 13 ديسمبر 2026

## DF-175 [DOC-6 · التوثيق وإعادة البناء] — أمر في README مش موجود
- الموضع: `README.md:35` مقابل `src/omni/cli/main.py:94-97`
- القياس: `omni --version` → exit 2، `No such option: --version`. الصح `omni version`
- الأثر على محمد: أول أمر في قسم الاستخدام بيفشل.
- الإصلاح: `README.md` بقى `omni version` بدل `omni --version` (اللي بيرجع `No such option: --version`).
- تست: `tests/test_build_docs_match_the_tree.py::test_readme_does_not_promise_an_option_the_cli_does_not_have`.
- الحالة: اتصلح — 13 ديسمبر 2026

## DF-176 [DOC-7 · التوثيق وإعادة البناء] — الزيب المسلَّم مش من السكربت اللي دليل البناء بيشترطه
- الموضع: `packaging/WINDOWS-BUILD-STEPS.md:17-24` مقابل `scripts/make_source_zip.sh:21,28-34` و`.gitignore:17` و`docs/START-HERE.md:6`
- القياس: الزيب المسلَّم مفيهوش ملف `COMMIT`، والوحيد اللي بيكتبه هو `make_source_zip.sh`، والاسم اللي بيطلّعه `omnianalyzer-src-<sha>.zip` مش `omnianalyzer-source.zip` اللي في `README-BUILD.md:27`
- الأثر على محمد: الخطوة صفر في دليل البناء («اتأكد إن الحزمة هي الكوميت الصح») مستحيلة من الزيب اللي في إيده.
- الحالة: اتصلح (٣١ ديسمبر ٢٠٢٦) — **السبب الحقيقي كان أكبر من الاسم:** `scripts/make_source_zip.py` (اللي `windows.yml:223` و`azure-pipelines.yml:258` بينادوا عليه) كان بيقرا `COMMIT` من الشجرة، و`COMMIT` في `.gitignore:17` ومش متتبَّع — فالسكربت كان **بيرمي `FileNotFoundError` على أي كلون نضيف**، يعني الحزمة اللي فيها COMMIT مكانت جاية من الطريق ده أصلًا. **القياس قبل:** `python scripts/make_source_zip.py` → `FileNotFoundError: .../n537/COMMIT`, exit 1. **الإصلاح:** السكربت بقى يكتب الـCOMMIT بنفسه (`sha`/`short`/`tree`/`oneline`/`cut_at` زي `.sh` بالحرف)، والاسم بقى `omnianalyzer-src-<short>.zip` والفولدر جوّه `omnianalyzer/` — نفس اللي `.sh` بيطلّعه. **القياس بعد:** `.py` → `omnianalyzer-src-a482596.zip` ١٨٠٤٧٥٨١ بايت، COMMIT واحد جوّاه بيقول `sha: a4825965188…` · `.sh` → `/downloads/omnianalyzer-src-a482596.zip` ١٦٠٨٠٠٤١ بايت، sha256 `9c4c619f…`، ونفس الـCOMMIT. `README-BUILD.md` بقى بيسمّي الاسم الحقيقي، وبيقول `cd C:\OmniAnalyzer\omnianalyzer` + `type COMMIT` (كان بيقول `cd C:\OmniAnalyzer` والفولدر جوّه اسمه `omnianalyzer`). **حارس:** `tests/test_source_zip_names_agree.py` (٣ تستات: الاسم والفولدر في الاتنين، والسكربت مبيقراش COMMIT من الشجرة، والدليل بيسمّي الاسم الحقيقي). **النفي:** رجّعت `omnianalyzer-source.zip` في الدليل → `1 failed`، ورجّعت → `3 passed`. **اللي لسه مش متحقّق:** الحزمة اللي اتسلّمت فعلًا لمحمد مكانت من الطريق ده؛ مفيش إعادة بناء حزمة وتسليمها في البند ده.

## DF-177 [DOC-8 · التوثيق وإعادة البناء] — أرقام مكتوبة كأنها على الشجرة الحالية وهي من شجرة أقدم
- الموضع: `docs/START-HERE.md:104-113`، `docs/dev/guide.md:112-122,150`
- القياس: على d1f656f: `pytest --collect-only` (بـ`[dev,ui]`) = 7225 (المكتوب 4820 و11 خطأ)؛ `ruff format --check` = 952 ملف (المكتوب 739). وعلى 85041fb: `pytest tests/fuzz -q` = 1062 اتجمعوا / 1060 نجحوا / 2 فشلوا (المكتوب 656/654/2)
- الأثر على محمد: الأرقام اللي بيتباهى بيها أو بيطمن بيها مش أرقام النسخة اللي في إيده.
- الحالة: اتصلح (٣١ ديسمبر ٢٠٢٦) — **الأرقام القديمة اتشالت، واللي فضل اتكتب جنبه الكوميت اللي اتقاس عليه.** **القياس على `6a03d39` (لينكس، ٣١ ديسمبر ٢٠٢٦):** `pytest tests/fuzz -q` → **1071 passed in 59.92s** (الدليل كان بيقول 656/654/2) · `ruff check src tests scripts` → **253 ملاحظة** (كان مكتوب `All checks passed!`) · `ruff format --check src tests scripts` → **38 ملف محتاج تنسيق و1258 متنسّق** (كان 739). **اللي اتعمل:** جدولين القياس في `docs/dev/guide.md` بقوا «آخر قياس مسجّل (كوميت `6a03d39`، ٣١ ديسمبر ٢٠٢٦)»، وسطور الحالة في `docs/START-HERE.md` (‏`make lint` + سطر الـ`make verify`) اتصلحت لنفس الأرقام، وسط «4820 tests collected, 11 errors» اتبدّل برقم رن التسليم نفسه (`8679 passed, 87 skipped, 3 xfailed` في الرن `52698689604`) لأن عدد اللي بيتجمع بيتغيّر مع الاعتماديات المسطّبة. **تنضيف خاص:** الأربع حراس اللي كتبتهم الأيام اللي فاتت كان فيهم ملاحظة ruff وملفين محتاجين تنسيق — اتصلحوا قبل ما أكتب الرقم، فالـ253 دي مش منهم. **حارس:** `tests/test_living_docs_do_not_claim_stale_measurements.py` (٢ تستات: مفيش دعوى قديمة في الوثائق الحيّة، وكل «آخر قياس مسجّل» جنبه كوميت أو رقم رن). **النفي:** رجّعت سطر `All checks passed!` → `1 failed`؛ شلت ختم الكوميت من بلوك القياس → `1 failed`؛ رجّعت → `2 passed`. **اللي مش متحقّق:** تقارير المراحل (`docs/00-phase*.md`) سايباها زي ما هي — دي سجلات يومها، مش وثائق بناء؛ و253 ملاحظة ruff لسه مفتوحة في DF-313 (مش بوابة في التسليم).

## DF-178 [DOC-9 · التوثيق وإعادة البناء] — CI.md بيوصف مستودع تاني
- الموضع: `CI.md:3-10,50-51` مقابل `.github/workflows/pr-checks.yml:2-3`، `security.yml:7-9`، `nightly.yml:2-4`، `build-windows.yml:26,54,179,241`، و`tests/test_workflows_are_manual_only.py:39-52`
- القياس: مقروء من الكود مش متشغّل. CI.md بيقول «الوركفلو الوحيد windows.yml ومفيش زناد تلقائي»، والواقع 3 وركفلوهات تلقائية بأسباب مكتوبة في التست نفسه؛ وبيقول إن build-windows.yml مالوش خطوة vendor للـOCR وفيه 4
- الأثر على محمد: حد بيقرا CI.md بيهمل فحص الـPR لأنه فاكر مفيش CI.
- الإصلاح (13 ديسمبر 2026، `dccb98c`): `CI.md` اتكتب من جديد: جدول بكل وركفلو في
  الشجرة بزناده وجوباته، وجدول تاني للوركفلوهات اللي بتشتغل لوحدها بأسبابها، وشرح
  الجوبات التلاتة في `windows.yml` (بوابة الـcommit، `--selftest`، التثبيت الصامت،
  اللقطات)، وقايمة الحدود. الأرقام دي مش مكتوبة بإيد: `tests/test_ci_doc_matches_the_tree.py`
  بيقرا الـYAML ويقارن، فأي وركفلو أو زناد أو جوب جديد بيفشل التست لحد ما الوثيقة تتكلم عنه.
- تست: `tests/test_ci_doc_matches_the_tree.py` — **5 passed**.
- الحالة: اتصلح — 13 ديسمبر 2026

## DF-179 [DOC-10 · التوثيق وإعادة البناء] — `installer.nsi` موصوف غلط بأنه Inno Setup
- الموضع: `docs/dev/guide.md:171` مقابل `packaging/installer.nsi:12-20`، `packaging/build-win.ps1:95`، `.github/workflows/windows.yml:538-613`
- القياس: مقروء من الكود مش متشغّل. `installer.nsi` سكربت NSIS (بيتبني بـ`makensis`)، ومثبّت Inno بيتولّد جوه الـworkflow. وفيه طريق تالت MSI في `packaging/build-msi.ps1`
- الأثر على محمد: مش واضح أنهي مثبت هو اللي بيتسلّم للعميل، وده سؤال بيتكرر.
- الإصلاح: `docs/dev/guide.md` بقى يقول `installer.nsi` سكربت **NSIS** (`makensis`)، وإن مثبّت **Inno Setup** بيتولّد في `.github/workflows/windows.yml`، وإن `build-msi.ps1`+`wix/` طريق تالت — واللي بيتسلّم هو اللي الـworkflow بيرفعه كأرتيفاكت.
- تست: `tests/test_build_docs_match_the_tree.py::test_the_guide_names_the_installer_it_actually_ships`.
- الحالة: اتصلح — 13 ديسمبر 2026

## DF-180 [DOC-11 · التوثيق وإعادة البناء] — إصدار PyInstaller مكتوب مرتين بشكلين
- الموضع: `packaging/WINDOWS-BUILD-STEPS.md:45` (6.11.1) مقابل `README-BUILD.md:78` و`packaging/requirements-win-build.txt:49` (6.22.3) و`packaging/omnianalyzer.spec:193-196`
- القياس: مقروء من الكود مش متشغّل. الاتنين موجودين على PyPI، فمش عطل بناء
- الأثر على محمد: الطريق اليدوي بيركّب نسخة غير اللي الباقي بيتكلم عنها، وأي فرق في البناء بيتحسب على النسخة الغلط.
- الإصلاح: `packaging/WINDOWS-BUILD-STEPS.md` بقى `pyinstaller==6.22.3`، نفس المثبّت في `packaging/requirements-win-build.txt`.
- تست: `tests/test_build_docs_match_the_tree.py::test_the_build_steps_name_the_pinned_pyinstaller` (بيقارن الرقمين).
- الحالة: اتصلح — 13 ديسمبر 2026

## DF-181 [DOC-12 · التوثيق وإعادة البناء] — خرائط الشجرة قديمة
- الموضع: `README.md:9-11,54-67`، `docs/START-HERE.md:214-272`
- القياس: عدّيت الملفات على d1f656f: tests 498 (المكتوب 216)، docs 177 (101)، scripts 41 (20)، packaging 23 (21)؛ و`src/omni` فيه 42 باكدج، باكدجتين منهم مش في الجدول أصلًا: `format/` و`assistant/`
- الأثر على محمد: اللي بيفتح المشروع أول مرة بياخد خريطة مش بتوصف اللي في إيده.
- الحالة: اتصلح (٣١ ديسمبر ٢٠٢٦) — **الأرقام بقت مولّدة من الشجرة مش مكتوبة بإيد.** `scripts/tree_map.py --write` بيعدّ كل `.py` تحت كل باكدج (ومن غير الكاش) وبيعيد كتابة جدولين في `docs/START-HERE.md`: عدّادات الفولدرات، وجدول `src/omni/`، و`--check` بيسقّط لو رقم اتنحرف. **القياس قبل:** docs **101** (الواقع 190) · packaging **21** (24) · scripts **20** (78) · benchmarks **36** (37) · schemas 5 (5) · والجدول كان **40 باكدج** من **45** — الناقص مش اتنين زي ما الإدخال قال: `format/` · `assistant/` · `engines/` · `pdf/` · `personas/`. **بعد `--write`:** الخمسة بقى لهم سطور، وكل عدّاد في الجدولين بيطابق الشجرة (`tree map: 45 packages and 5 folder counts match the tree`). وحطيت سطر تحت الجدول بيقول إن الأرقام بتتولد بالسكربت ده. **حارس:** `tests/test_start_here_tree_map_is_true.py` (٢ تستات: `--check` بيرجع ٠، وكل باكدج ليه سطر). **النفي:** `190`→`191` في الدليل → `1 failed`؛ مسحت سطر `personas/` → `2 failed`؛ رجّعت → `2 passed`. **عن `README.md:9-11,54-67`** (اللي الإدخال بيشاور عليهم كمان): قريتهم — مفيش أرقام هناك، قايمة توضيحية بعشرة مسارات مش عدّاد، فمش محتاجين توليد. **اللي لسه مش متحقّق:** مفيش — ده بند وثائق، والدليل اللي بيتحقق منه هو الحارس نفسه.

## DF-182 [DOC-13 · التوثيق وإعادة البناء] — افتراضي إصدار المثبت في الـworkflow قديم
- الموضع: `.github/workflows/windows.yml:546`
- القياس: مقروء من الكود مش متشغّل. `$version = "0.1.5"` لو ملقتش رقم النسخة من البوابات
- الأثر على محمد: لو الخطوة اللي قبله ما كتبتش الملخص، المثبت بيتسمى 0.1.5 بهدوء.
- الحالة: اتصلح (٣١ ديسمبر ٢٠٢٦) — `$version = $null` وبعده `if (-not $version) { throw "gate-logs/gate-summary.txt named no version, so the installer would get a made-up name" }`، فمفيش مثبّت بيتسمى 0.1.5 بهدوء. **حارس:** `tests/test_installer_version_has_no_default.py` (سطرين: مفيش `$version = "…"` حرفي، وفيه وقفة لما النسخة تغيب). **النفي:** رجّعت `$version = "0.1.5"` → `1 failed`، ورجّعت الملف → `2 passed`. **الحياد:** `windows.yml` نفسه `disabled_manually` ومش اللي بيسلّم؛ الوركفلو اللي بيسلّم (`public-build.yml`) بيقرا النسخة من `pyproject.toml` وبيرمي لو السطر مش موجود — اتقرا في الكود، مش متشغّل بعد التغيير ده.

## DF-183 [DOC-14 · التوثيق وإعادة البناء] — السجل: الهيدر بيقول رقم وصفوفه بتقول رقم تاني
- الموضع: `docs/register/OMNI-PROMPTS-REGISTER-370-items.md:20-25,27` مقابل صفوفه: 151، 441، 475، 492، 516، 542، 545، 546، 555، 565، 595، 596
- القياس: عدّيت العمود الخامس في 370 صف على d1f656f → 314 خلص · 18 جزئي · 1 ناقص · 6 لم يُختبر · 29 قاعدة · 2 مرفوض. والهيدر بيقول 304 · 22 · 2 · 10 · 30 · 2. والسطر 27 بيسمّي 11 صف نزلوا من «خلص» وكلهم لسه مكتوبين «خلص»
- الأثر على محمد: الرقم اللي بيتبعت في التقرير بيخالف الصفوف اللي تحته في نفس الملف، وأول واحد بيعدّ هيكشفه.
- الحالة: مفتوح — **نصّه اتصلح، والجزء التاني لسه** (إعادة قياس ٣٠ ديسمبر ٢٠٢٦). **الهيدر بقى مطابق للصفوف:** `scripts/register_inventory.py --check` بيعدّي، والأرقام في الجدول (خلص **327** · جزئي **6** · ناقص **0** · لم يُختبر **3** · قاعدة **30** · مرفوض **2** · مؤجّل **2**) هي نفس اللي بيطلعها `refresh_all.sh` من الصفوف — فمفيش رقم في الهيدر بيخالف الصفوف اللي تحته. **اللي لسه مفتوح:** الـ١١ صف اللي البند سمّاهم لسه محتاجين مراجعة دليل واحد واحد: `441` P15-11 · `475` P17-13 · `516` P19-13 · `542` P21-07 · `546` P21-11 · `555` P21-20 · `565` P21-30 · `595` P21-60 · `596` P21-61 كلهم لسه **خلص**، و`151` P1-59 و`545` P21-10 بقوا **قاعدة**، و`492` بقى فاصل جدول (`---`). ده سؤال «الدليل بيغطي البند ولا لأ» لكل صف، مش رقم غلط في الهيدر.
- **مراجعة الصفوف الـ١١ (٣١ ديسمبر ٢٠٢٦):**
  - **P15-11 ✅** — `PERF-REPORT.md` فيه جدول «الحد / الرقم المقاس» (سطور ١٣١–١٤٠) و`tests/test_perf_10m.py` موجود.
  - **P17-13 ⚠** — ١٢ تست في `tests/test_commercial_activation.py` تغطي مفتاح ملصوق، ملف ترخيص موقّع أوفلاين، منتهي، تجربة، إلغاء. **مفيش مسار تفعيل أونلاين في الكود** (مفيش نداء سيرفر في `src/omni/commercial/`؛ الـhttps في `updater.py` بس). لو «online» في البرومبت معناه نداء سيرفر، الصف يستاهل «جزئي» — **سؤال لمحمد، مش تغيير صامت**.
  - **P19-13 ✅ (والدليل كان ناقص)** — السطر كان بيسمّي `tests/test_ui_automation.py` بس (٥ تستات، وصفر ذكر لـRTL/إتاحة/استجابة). الأجزاء الأربعة موجودة: `test_ui_automation.py` ٥ · `test_ui_benchmark.py` ١ · `test_ui_screenshots.py` ٣ · `test_ui_access.py` ٥ — واتكتبوا في السطر.
  - **P21-07 ✅ بتحفّظ** — `SPEC.md` فيه `## Original requirements (verbatim)` و`## Addendum A (verbatim)`. **بس هيدر السجل كان بيسمّي `PROMPTS-21-VERBATIM.txt` بحجم وبصمة، والملف مش في الشجرة** (`git ls-files` مالقاش غير `docs/prompts-18-verbatim.md`) — اتكتب جنبه إنه مش موجود.
  - **P21-11 ✅** — `.github/pull_request_template.md` فيه الأربعة: Goals and non-goals · Test counts before and after · Risks · Not tested.
  - **P21-20 ✗ مش متحقّق** — الـAPI رجّع الريبو من غير `security_and_analysis` (الحقل محتاج صلاحية أدمن)، فمش أقدر أأكد `secret_scanning=enabled` بالتوكن الحالي. ده **مش دليل** إنه مقفول.
  - **P21-30 ✅** — `corpus/generate.py` + `corpus/manifest.json`.
  - **P21-60 ✅** — `docs/chart-coverage.md:22-23` بيسجّل قرارات التأجيل بأسبابها.
  - **P21-61 ✅** — `docs/signoff/` ٢١ ملف `.md` + `index.json` = ٢٢ ملف زي ما السطر بيقول.
  - **P1-59 · P21-10 «قاعدة» ✅** — صح كقاعدة. **بس P21-10 اتعدّلت في العمل الفعلي:** الشغل على `next` في نفس الريبو، مفيش فروع جديدة، والدفع على `main` بكلمة محمد — واتكتب في السطر نفسه.
- **اللي لسه مفتوح:** سؤال «online» في P17-13، وتحقّق P21-20 (محتاج توكن بصلاحية أدمن أو بصّة في واجهة GitHub). الاتنين محتاجين كلمة أو صلاحية، مش شغل كود.

## DF-184 [DOC-15 · التوثيق وإعادة البناء] — `docs/windows-ui-run.md` أوامره مش شغالة زي ما هي
- الموضع: `docs/windows-ui-run.md` (سطر أوامر `ui_screens.py --out` وسطر `check_baseline.py --test-log`) مقابل `scripts/ui_screens.py:22` و`scripts/check_baseline.py:62`
- القياس: `scripts/ui_screens.py` مالوش أي `--out` وبيكتب على `OUT = Path("/downloads")`، وشغّلت السكربت → `duckdb.IOException: No files found that match the pattern "/tmp/viz-10m.parquet"`. و`check_baseline.py --job ui-windows --test-log` من غير ملفات (زي ما اللوب اللي قبله بيسيبها) → `error: argument --test-log: expected at least one argument`
- الأثر على محمد: الشخص اللي هيمشي بالأوامر دي على جهاز ويندوز مش هيطلّع الصور ولا البيسلاين، ويرجع يقول «الكلام مش مظبوط».
- الحالة: اتصلح (٣١ ديسمبر ٢٠٢٦) — **السكربت بقى بياخد `--fixture` و`--out`** (بيكوّن الفولدر لوحده)، ودليل `docs/windows-ui-run.md` اتكتب تاني: العيّنة بتتبني بـ`scripts/make_viz_fixture.py --rows`، و`ui_screens.py --fixture … --out …`، واللوب بقى بيكتب `artifacts\ui-<file>.log` لكل ملف فالخطوة ٣ بقى ليها لوجات، و`--test-log` بياخد `(Get-ChildItem …).FullName` بدل `@(…)` اللي كان بيوصل كـstring واحد. **القياس:** `make_viz_fixture.py --out /tmp/small.parquet --rows 2000` ثم `ui_screens.py --fixture /tmp/small.parquet --out /tmp/screens-test` → exit 0 و**٩ صور PNG** في الفولدر اللي اخترته (منها `p13-main-light.png` و`p13-main-lastrow.png`). **حارس جديد:** `tests/test_doc_commands_name_real_flags.py` — أي أمر في الوثائق بعلامة مش موجودة في السكربت بيسقّط التست. **النفي:** زوّدت `--not-a-flag` في نفس سطر الدليل → `1 failed`، ورجّعت السطر → `1 passed`. **اللي لسه مش متحقّق:** الأوامر دي ما اتشغّلتش على ويندوز بعده — الشغل ده على صندوق لينكس (DF-10 وDF-120 لسه بيمسكوا الجزء ده).

## DF-185 [DOC-16 · التوثيق وإعادة البناء] — سطر زيادة في `omni version` مش في أي وثيقة
- الموضع: `src/omni/cli/main.py` (الأمر `version`) مقابل `docs/START-HERE.md:92` و`docs/dev/guide.md:81`
- القياس: `omni version` على d1f656f بيطبع سطرين: `omni 0.1.7 (engine 0.1.0)` و`نسخة بلا مفتاح ثقة — الطابعة التجارية مش متفعلة`
- الأثر على محمد: سطر مش متوقع في أول أمر بيتشغّل، ومفيش وثيقة بتفسّره.
- الإصلاح: `docs/START-HERE.md` و`docs/dev/guide.md` بقوا يذكرون السطر التاني اللي `omni version` بيطبعه («نسخة بلا مفتاح ثقة — الطبقة التجارية مش متفعلة») ومعناه.
- تست: `tests/test_build_docs_match_the_tree.py::test_start_here_documents_the_second_line_of_version` (بيقرا النص من `cli/main.py` نفسه).
- الحالة: اتصلح — 13 ديسمبر 2026

## DF-186 [AR-15 · العربي] — اسم محمد ووظيفته مطبوعين في الشريط الجانبي لكل عميل [مانع]
- الموضع: `src/omni/ui/identity.py` (البطاقة) و`src/omni/ui/widgets/chrome.py:870` (الرسم).
- **اتصلّح** (17 ديسمبر 2026): الاسم والوظيفة بقوا من الترخيص (`active.current().holder` و`edition`)، والنسخة اللي بلا ترخيص بتقول «مستخدم» و«حساب محلي» — مفيش اسم شخص في نصوص الواجهة. الحارس: `tests/test_sidebar_names_the_licence_holder.py` = **`3 passed`** (مفيش اسم في الكتالوج · بلا ترخيص = «مستخدم» · صاحب الترخيص هو الاسم والأحرف الأولى `ش.ا`).
- الموضع: src/omni/branding/strings/ar.json:562-563 و src/omni/ui/shell/b_shell.py:243-252
- القياس: بحث في الشجرة: الكارت بياخد `t("shell.sidebar.user_name")` و`t("shell.sidebar.user_role")` مباشرة، والقيم «محمد حسين شيديد» و«محاسب قانوني»، ومفيش setter ولا ربط بترخيص أو مستخدم.
- الأثر على محمد: أي نسخة بتتبيع هتفتح واسمه مكتوب فيها إنه هو اللي داخل.
- **اتصلّح** (2026-12-12): الشريط الجانبي بياخد الاسم والدور من الترخيص (`holder` و`edition` في `LicenceStatus`)، ونسخة بلا ترخيص بتقول «مستخدم» و«حساب محلي». الاسم والوظيفة اتشالوا من `ar.json`/`en.json` ومن `src/omni/ui/widgets/chrome.py`. الوحدة الجديدة `src/omni/ui/identity.py` (`user_card` · `initials_of`).
- القياس بعد الإصلاح: `SideNav(None)` بيعرض `مستخدم | حساب محلي | —`، و`user_card()` مع ترخيص باسم «أحمد فتحي» وإصدار «مكتب محاسبة» بترجّع `('أ.ف', 'أحمد فتحي', 'مكتب محاسبة')`.
- التست: `tests/test_ui_first_impression_arabic.py` (5 تستات: الكارت من الترخيص، النسخة بلا ترخيص، الويدجت نفسه، مسح الكتالوج والويدجتس من الاسم، الحروف الأولى).
- الحالة: **مقفول** — 2026-12-12
## DF-187 [AR-16 · العربي] — المنتج اسمه اتنين: OmniAnalyzer و«المحلل الاحترافي» [مانع]
- الموضع: `src/omni/ui/components/gallery.py:75` · `README-BUILD.md:1` · `docs/feature-sheet.md:1`.
- **اتصلّح** (17 ديسمبر 2026): الشاشات كانت اتوحّدت على «OmniAnalyzer» (الكتالوج نضيف: التست القديم بيفحصه)، والباقي كان معرض المكوّنات (سطر نموذجي مكتوب بإيد) وعنوانين في الوثائق. التلاتة بقوا الاسم الواحد: المعرض بياخد `t("shell.home.product_name")`، والوثيقتين اتغيّر عنوانهم. الحارس الجديد: `tests/test_ui_first_impression_arabic.py::test_no_source_file_still_carries_the_second_name` بيمشي على `src/` + الوثيقتين ويفشل لو الاسم التاني رجع — تجربة عكسية: **`1 failed`** على الكود القديم، والملف كله **`15 passed`** بعده.
- الموضع: src/omni/ui/window.py:94 و241 مقابل src/omni/branding/strings/ar.json:393 و457
- القياس: بحث في الشجرة: شريط العنوان `f"OmniAnalyzer — {dataset_label}"`، والشاشة الرئيسية `t("shell.home.product_name")` = «المحلل الاحترافي»، وشاشة الترحيب نفس الاسم.
- الأثر على محمد: العميل بيشوف اسمين لمنتج واحد، والتاني هو نفسه اسم تبويب في محلل المحاسبين، ومحمد اعترض قبل كده على خلط المنتجين.
- **اتصلّح** (2026-12-12): `shell.home.product_name` = `OmniAnalyzer`، و`shell.onboarding.welcome_title` = «أهلاً بك في OmniAnalyzer»، ووصف `omni-desktop` بقى «OmniAnalyzer: افتح ملفًا أو مشروعًا نموذجيًا». «المحلل الاحترافي» مش موجود في الكتالوجين.
- القياس بعد الإصلاح: `HomeScreen(...).title.text()` = `OmniAnalyzer`، و`grep المحلل الاحترافي` في `ar.json`/`en.json` بيرجع صفر.
- التست: `tests/test_ui_first_impression_arabic.py::test_the_product_has_one_name` و`::test_the_home_screen_title_is_the_product_name`.
- الحالة: **مقفول** — 2026-12-12
## DF-188 [AR-25 · العربي] — نص جديد في النسخة دي بيطلع بجمع مكسور [مانع]
- الموضع: src/omni/branding/strings/ar.json:116 و src/omni/ui/shell/assurance_screen.py:649
- القياس: شغّلت الكتالوج: `t("shell.assurance.summary_capped", total=600, rules=3, cap=200, errors=5, warnings=2, notes=1)` طلع «600 نتيجة على الأقل · 3 قاعدة وقفت عند أول 200 نتيجة · 5 خطأ · 2 تحذير · 1 ملاحظة». وبنفس المفتاح بـ1/1 طلع «1 نتيجة على الأقل · 1 قاعدة وقفت ... · 1 خطأ · 0 تحذير · 0 ملاحظة».
- الأثر على محمد: رسالة الحصيلة في شاشة الفحص بتقرا «3 قاعدة» و«5 خطأ» قدام عميل.
- **الحالة: اتصلح في `ea1954b`** (12 ديسمبر 2026) — `shell.assurance.summary` بياخد الأسماء من `count_of` فبيطبع «3 نتائج · 5 أخطاء»، والمفرد والمثنى كمان؛ التست `tests/test_release_blockers_2026_12_12.py::test_the_assurance_summary_counts_its_nouns` و`::test_version_says_layer_not_printer`.

## DF-189 [AR-26 · العربي] — «الطابعة التجارية» في مخرجات --version [مانع]
- الموضع: src/omni/cli/main.py:105
- القياس: مقروء من الكود مش متشغّل: `typer.echo("نسخة بلا مفتاح ثقة — الطابعة التجارية مش متفعلة")`. المقصود «الطبقة».
- الأثر على محمد: أول سطر بيشوفه في `--version` فيه كلمة غلط، و«الطابعة» معناها printer.
- **الحالة: اتصلح في `ea1954b`** (12 ديسمبر 2026) — `src/omni/cli/main.py:106` بقى «الطبقة التجارية مش متفعلة»؛ التست `tests/test_release_blockers_2026_12_12.py::test_the_assurance_summary_counts_its_nouns` و`::test_version_says_layer_not_printer`.

## DF-190 [AR-01 · العربي] — سطر حصيلة شاشة التحليل بيطلع بجمع مكسور [مانع]
- الموضع: `src/omni/ui/shell/analysis.py:207` (`set_frame`).
- **اتصلّح** (17 ديسمبر 2026): السطر بيمرّر العدّادات على `count_of` (`shell.analysis.noun.rows` / `noun.columns` / `noun.duplicates`). القياس من الشاشة نفسها: ٣ صفوف وعمودين → **«3 صفوف · عمودين · مفيش صفوف مكررة»**؛ ١١ صفًا → «11 صفًا»؛ صف واحد → «صف واحد». الحارس: `tests/test_analysis_summary_says_the_count_in_its_form.py` = **`4 passed`** (٣ صفوف · عمودين · ١١ صفًا · صف واحد).
- الموضع: src/omni/branding/strings/ar.json:79 و src/omni/ui/shell/analysis.py:203
- القياس: شغّلت الكتالوج: `t("shell.analysis.summary", rows="3", columns=2, duplicates=0)` طلع «3 صفًا · 2 عمودًا · 0 صفًا مكررًا».
- الأثر على محمد: أول سطر في تبويب التحليل، وهو التبويب اللي بيحكم منه على جودة البرنامج.
- **اتصلّح** (2026-12-12): السطر بقى بيتكوّن من `count_of` لكل عدّاد (`shell.analysis.noun.rows/columns/duplicates`)، والصفر ليه `shell.analysis.duplicates.none`.
- القياس بعد الإصلاح: على إطار 3 صفوف وعمودين بلا مكرر، `AnalysisScreen.summary()` = «3 صفوف · عمودين · مفيش صفوف مكررة» (كان «3 صفًا · 2 عمودًا · 0 صفًا مكررًا»).
- التست: `tests/test_ui_first_impression_arabic.py::test_the_analysis_summary_counts_in_their_own_form` و`::test_the_analysis_screen_prints_that_summary_for_a_real_frame`.
- الحالة: **مقفول** — 2026-12-12
## DF-191 [AR-02 · العربي] — حصيلة شاشة الفحص والضمان بجمع مكسور [مانع]
- الموضع: src/omni/branding/strings/ar.json:117 و src/omni/ui/shell/assurance_screen.py:659
- القياس: شغّلت الكتالوج: `t("shell.assurance.summary", total=3, errors=1, warnings=1, notes=1)` طلع «3 نتيجة · 1 خطأ · 1 تحذير · 1 ملاحظة».
- الأثر على محمد: الحصيلة اللي بيقراها قبل ما يعتمد نتيجة فحص.
- **الحالة: اتصلح في `ea1954b`** (12 ديسمبر 2026) — `shell.assurance.summary` بقى بيعدّ أسماءه بالعربية الصح؛ التست `tests/test_release_blockers_2026_12_12.py::test_the_assurance_summary_counts_its_nouns` و`::test_version_says_layer_not_printer`.

## DF-192 [AR-03 · العربي] — شرايح شريط المشروع بتكتب «3 صف» و«5 عمود» [مانع]
- الموضع: `src/omni/ui/window.py:420` (شريط الحالة) · `src/omni/ui/pipeline.py:106` · `src/omni/ui/inspector.py:126`.
- **اتصلّح** (17 ديسمبر 2026): التلاتة كانوا بيحطوا «{rows} صفًا • {columns} عمودًا» جوّه f-string على أي عدد؛ بقوا يستخدموا العدّاد `count_of` (`shell.project.rows` / `shell.project.columns`). القياس: ٣ صفوف و٥ أعمدة بقت **«3 صفوف • 5 أعمدة»** (كانت «3 صفًا • 5 عمودًا»)، و11 → «11 صفًا»، و100 → «100 صف»، و1 → «صف واحد»، و2 → «صفّان». الحارس: `tests/test_project_bar_counts_agree_with_the_noun.py` = **`3 passed`** (الصيغ · حارس مصدري بيمنع رجوع «صفًا/عمودًا» جوّه f-string في أي شاشة) — تجربة عكسية على الكود القديم: `1 failed`.
- الموضع: src/omni/branding/strings/ar.json:617-618 و src/omni/ui/shell/controller.py:1584-1585
- القياس: شغّلت الكتالوج: `t("shell.project.rows", count="3")` طلع «3 صف»، و`t("shell.project.columns", count="5")` طلع «5 عمود».
- الأثر على محمد: الشريط ظاهر على طول فوق أي جدول مفتوح.
- **اتصلّح** (2026-12-12): الشرائح بقت بتستخدم `count_of` (`shell.project.rows/columns.one|two|few|many`)، وفاصل الآلاف اتحفظ بـ`count_of(..., group=True)`.
- القياس بعد الإصلاح: `count_of(3, "shell.project.rows", latin=True)` = «3 صفوف» · `count_of(5, "shell.project.columns", latin=True)` = «5 أعمدة» · `count_of(1_234_567, "shell.project.rows", latin=True, group=True)` = «1,234,567 صفًا».
- التست: `tests/test_ui_first_impression_arabic.py::test_the_project_chips_count_in_their_own_form` و`::test_a_big_count_keeps_its_thousands_separator`.
- الحالة: **مقفول** — 2026-12-12
## DF-193 [AR-13 · العربي] — زر صناديق الخطأ إنجليزي في واجهة عربية [مانع]
- الموضع: src/omni/ui/shell/controller.py:1670
- القياس: مقروء من الكود مش متشغّل: `QMessageBox.critical(...)` بزرار افتراضي، ومفيش أي QTranslator ولا ملف .qm في الشجرة ولا في packaging/omnianalyzer.spec.
- الأثر على محمد: أي رسالة خطأ بتبان بزر "OK" إنجليزي وسط شاشة عربية، ونفس الكلام على قوائم النقر بالزر الأيمن.
- **الحالة: اتصلح في `ef05470`** (13 ديسمبر 2026) — `create_app` بقى بيحمّل ترجمة Qt العربية (`qtbase_ar.qm` اللي بتيجي مع PySide6) وبيركّبها على التطبيق، و`packaging/omnianalyzer.spec` بقى بيشيل الملف في البناء. القياس: `QMessageBox` بزرارين بقى «حسنًا» و«ألغِ» بدل «OK» و«Cancel». التست: `tests/test_ui_dialog_buttons_are_arabic.py` (تستين: الأزرار، والملف في الـspec).

## DF-194 [AR-14 · العربي] — المثبّت اللي بيتبني فعلاً إنجليزي [مانع]
- الموضع: packaging/build-win.ps1:84-95 و packaging/installer.nsi
- القياس: بحث: installer.nsi فيه صفر سطر لغة (لا LangString ولا MUI_LANGUAGE)، وbuild-win.ps1 بينادي `makensis packaging\installer.nsi`. المثبّت العربي الوحيد هو MSI في packaging/wix، ومش هو اللي بيتبنى.
- الأثر على محمد: العميل بيعدي على صفحات إنجليزي (Next/Install/Cancel) قبل ما يفتح برنامج عربي.
- **اتصلّح** (17 ديسمبر 2026): `packaging/installer.nsi` بقى MUI2 مع `!insertmacro MUI_LANGUAGE "Arabic"`، والصفحات بقت `MUI_PAGE_DIRECTORY` و`MUI_PAGE_INSTFILES` و`MUI_UNPAGE_CONFIRM` و`MUI_UNPAGE_INSTFILES` بدل `Page directory`/`Page instfiles` الخام. أقسام التثبيت والإزالة بقت نصوص عربية (`$(INSTALL_SECTION)` · `$(UNINSTALL_SECTION)`)، و«البرامج والمميزات» بقى فيه وصف عربي (`Comments`). الحارس: `tests/test_installer_speaks_arabic.py` = **`4 passed`** — تجربة عكسية على الملف القديم: **`3 failed`**؛ و`tests/test_packaging_completeness.py` = `8 passed`.

- **السبب الحقيقي للفشل وقت التشغيل** (18 ديسمبر 2026، تشغيل `50192165686`): سطر
  `Section "$(UNINSTALL_SECTION)"` في `installer.nsi` — نص لغة عربي في مكان اسم سكشن — NSIS قارءه
  **سكشن تثبيت تاني**، فسكشن الإزالة اشتغل جوّا التثبيت نفسه ومسح المجلد والإدخالات والاختصارات بعد
  ما نسخها. دليل التشغيل: `setup exit code: 0` · `found dir: C:\Program Files\OmniAnalyzer` ·
  `registry: no OmniAnalyzer uninstall entry` · `not installed at C:\Program Files\OmniAnalyzer\OmniAnalyzer.exe`.
  اتصلح لـ `Section "Uninstall"` (الاسم المحجوز)، والحارس
  `tests/test_df194_uninstall_section_is_the_reserved_one.py` = **`2 passed`** (كونترول سلبي: رجوع السطر القديم
  = **`2-3 failed`**).
- **متحقّق بالتشغيل** (18 ديسمبر 2026، تشغيل `50204332152`، الكوميت `2ef0913` — نفس شجرة المِرور العام): المثبّت
  `OmniAnalyzer-Setup-0.1.11.exe` · 221826398 بايت · sha256 `4a26cc0a…c55d1`، والدورة كاملة:
  `setup exit code: 0` · `start menu shortcut: True` · `the app was still running after 10 seconds (pid 6844)`
  · `installed --version: OmniAnalyzer 0.1.11` · `uninstalled cleanly`.
- الحالة: اتصلح ومتحقّق — 18 ديسمبر 2026

## DF-195 [AR-04 · العربي] — حصيلة شاشة المراجعة بجمع مكسور
- الموضع: src/omni/branding/strings/ar.json:496 و src/omni/ui/shell/review_screen.py:340
- القياس: شغّلت الكتالوج: `t("shell.review.summary", queue=3, decisions=2)` طلع «3 بندًا في الطابور · 2 قرارًا مسجّلًا».
- الأثر على محمد: سطر الحصيلة في شاشة المراجعة.
- الإصلاح: القالب بقى `{queue} · {decisions}` والاتنين بيتكتبوا بـ`count_of` من عائلتين جديدتين (`shell.review.queue` و`shell.review.decisions`، خمس صيغ لكل واحدة في الكتالوجين): «بند واحد في الطابور» · «بندان في الطابور» · «3 بنود في الطابور» · «11 بندًا في الطابور»، و«صفر قرارات مسجّلة» · «قراران مسجّلان» · «3 قرارات مسجّلة». تستان في `tests/test_ui_review_screen.py`.
- الحالة: اتصلح — 13 ديسمبر 2026

## DF-196 [AR-05 · العربي] — عدّاد التنبيهات «3 غير مقروء»
- الموضع: src/omni/branding/strings/ar.json:448 و src/omni/ui/shell/notifications.py:124
- القياس: شغّلت الكتالوج: `t("shell.notifications.unread", count=3)` طلع «3 غير مقروء».
- الأثر على محمد: العدّاد جنب مركز التنبيهات.
- الإصلاح: المفتاح بقى أربع صيغ (`shell.notifications.unread.one|two|few|many`) في الكتالوجين، والعدّاد بينادي `count_of(unread, ..., latin=True)`: «تنبيه واحد غير مقروء» · «تنبيهان غير مقروءين» · «3 تنبيهات غير مقروءة» · «11 تنبيهًا غير مقروءًا». تستان في `tests/test_ui_first_impression_arabic.py`: الصيغ الأربع، والجملة على ويدجت `NotificationCenter` نفسه.
- الحالة: اتصلح — 13 ديسمبر 2026

## DF-197 [AR-06 · العربي] — حصيلة الإهلاك «3 أصل»
- الموضع: src/omni/branding/strings/ar.json:640-641 و src/omni/ui/shell/month_end_screen.py:260,264
- القياس: شغّلت الكتالوج: `t("shell.depreciation.clean", assets=3)` طلع «السجل مطابق للجدول المحسوب: 3 أصل، مفيش فروق.»
- الأثر على محمد: شاشة قفل الشهر.
- الإصلاح: عائلة `shell.depreciation.assets` (خمس صيغ) والقالب بقى `{assets}`: «أصل واحد» · «أصلان» · «3 أصول» · «11 أصلًا» · «100 أصل». تستان في `tests/test_branding_counts.py` (الجملة كاملة، مش العبارة لوحدها).
- الحالة: اتصلح — 13 ديسمبر 2026

## DF-198 [AR-07 · العربي] — حصيلة الاستحقاقات «3 مصروف، 2 استحقاق»
- الموضع: src/omni/branding/strings/ar.json:651 و src/omni/ui/shell/month_end_screen.py:296
- القياس: شغّلت الكتالوج: `t("shell.accruals.clean", expenses=3, accruals=2)` طلع «كل مصروف مغطّى وكل استحقاق اتعكس: 3 مصروف، 2 استحقاق.»
- الأثر على محمد: نفس الشاشة، القسم التاني.
- الإصلاح: عائلتين (`shell.accruals.expenses` و`shell.accruals.items`) والقالب بقى `{expenses}، {accruals}`: «3 مصروفات، استحقاقان». تستان في `tests/test_branding_counts.py` (الجملة كاملة، مش العبارة لوحدها).
- الحالة: اتصلح — 13 ديسمبر 2026

## DF-199 [AR-08 · العربي] — «قرأ 1 أدوار» و«11 أدوار»
- الموضع: src/omni/branding/strings/ar.json:81 و src/omni/ui/shell/assurance_screen.py:666
- القياس: شغّلت الكتالوج: `t("shell.assurance.clean", roles=1)` طلع «الفحص تم، مفيش ملاحظات على الجدول المفتوح (قرأ 1 أدوار).» وبنفس القالب roles=11 بيدّي «11 أدوار».
- الأثر على محمد: رسالة «الفحص تم» وهي الرسالة اللي بيبني عليها قرار إن الملف سليم.
- الإصلاح: عائلة `shell.assurance.noun.roles` والقالب بقى `(قرأ {roles})`: «قرأ دور واحد» · «قرأ 11 دورًا». تستان في `tests/test_branding_counts.py` (الجملة كاملة، مش العبارة لوحدها).
- الحالة: اتصلح — 13 ديسمبر 2026

## DF-200 [AR-09 · العربي] — «3 فئة» في إشعار تجميع الرسم
- الموضع: src/omni/branding/strings/ar.json:596 و src/omni/ui/designer.py:518
- القياس: شغّلت الكتالوج: `t("viz.cap.notice", hidden=3, total="1,200", categories=11, limit=8)` طلع «اتجمّعت 3 فئة في عمود «الباقي» ... عبر 11 فئة ... والحد 8 فئة».
- الأثر على محمد: إشعار تحت الرسم في شاشة التصميم، بيشرح له إن عمود «الباقي» مجموع مش فئة.
- الإصلاح: عائلة `viz.noun.categories` والقالب بياخد العبارة في التلات خانات: «3 فئات» · «11 فئة» · «8 فئات». تستان في `tests/test_branding_counts.py` (الجملة كاملة، مش العبارة لوحدها).
- الحالة: اتصلح — 13 ديسمبر 2026

## DF-201 [AR-10 · العربي] — «تم فتح sales.xlsx — 3 صفًا»
- الموضع: src/omni/branding/strings/ar.json:185 و src/omni/ui/shell/controller.py:1593
- القياس: شغّلت الكتالوج: `t("shell.controller.loaded", name="sales.xlsx", rows="3")` طلع «تم فتح sales.xlsx — 3 صفًا».
- الأثر على محمد: إشعار نجاح فتح الملف.
- الإصلاح: القالب بقى `{rows}` من عائلة `shell.project.rows` الموجودة: «تم فتح sales.xlsx — 3 صفوف». تستان في `tests/test_branding_counts.py` (الجملة كاملة، مش العبارة لوحدها).
- الحالة: اتصلح — 13 ديسمبر 2026

## DF-202 [AR-11 · العربي] — الصفر والمئات بتطلع بصيغة نصب
- الموضع: src/omni/branding/counts.py:30-39
- القياس: شغّلت `count_of` من omni.branding.counts: 0 → «0 صفًا»، 100 → «100 صفًا»، 101 → «101 صفًا»، 103 → «103 صفوف»، 3 → «3 صفوف».
- الأثر على محمد: عدّاد بيقول «0 صفًا» أو «100 صفًا» بدل «صفر صفوف» و«100 صف».
- الإصلاح: الصفر بقى بياخد الجمع بكلمة «صفر» («صفر صفوف»)، والباقي 0/1/2 بعد المئات بقى بياخد صيغة جديدة `.hundred` = صيغة `.many` بلا تنوين نصب («100 صف»، «101 صف»، «102 صف»). الـ28 عائلة عدّ في الكتالوجين بقى ليها `.hundred`. تستان في `tests/test_branding_counts.py`: 9 حالات على 4 عائلات.
- الحالة: اتصلح — 13 ديسمبر 2026

## DF-203 [AR-12 · العربي] — عمود «النوع» بيعرض أسماء إنجليزية
- الموضع: src/omni/ui/shell/analysis.py:211
- القياس: مقروء من الكود مش متشغّل: الخانة بتاخد `column.kind` زي ما هي، وقيمها في src/omni/analysis/profile.py معرّفة إنجليزي: numeric/money/text/date/boolean، والترويسة عربية من ar.json:69 «النوع».
- الأثر على محمد: جدول عربي فيه خانة إنجليزي في نصه.
- الإصلاح: النوع بيتقرا من الكتالوج (`shell.analysis.kind.numeric|money|text|date|boolean|other` في الكتالوجين): «أرقام» · «مبالغ» · «نص» · «تاريخ» · «نعم/لا»، وأي نوع مش معروف بيقول «غير معروف» بدل ما يطبع الكلمة الإنجليزية. تست في `tests/test_ui_analysis_screen.py` على نافذة كاملة.
- الحالة: اتصلح — 13 ديسمبر 2026

## DF-204 [AR-17 · العربي] — التقرير الإنجليزي بيطبع خلايا عربية
- الموضع: src/omni/reporting/html.py:211 و word.py:549 و xlsx.py:146 مع statements.py:152,225,245,38
- القياس: مقروء من الكود مش متشغّل: الخلايا النصية بتتطبع بـ`str(cell)` في اللغتين، وصف الإجمالي نصه «الإجمالي»، وكشف الحساب فيه «رصيد افتتاحي» و«الرصيد الختامي»، والوحدة «جنيه».
- الأثر على محمد: النهارده التصدير عربي بس، فمش ظاهر؛ أول نسخة إنجليزية أو white-label تقريره هيطلع مخلوط.
- الحالة: اتصلح (٣١ ديسمبر ٢٠٢٦) — **الصفحة الإنجليزية مالهاش حرف عربي واحد، والصفحة العربية زي ما هي.**
  **القياس قبل:** ميزان مراجعة بحسابين اتصدّر `html.to_html(report, lang="en")` → **٢٢ مقطع عربي**: أسماء الحسابات · «الإجمالي» · «جنيه» ×٤ · عنوان المصدر «الدفتر» ×٤.
  **اللي اتعمل:** (١) `TextCell(عربي, إنجليزي)` + `cell_text(cell, lang)` في `model.py` والمصدّرين التلاتة بيختاروا اللغة. (٢) `ProvenanceRef.title_en` + `title_for(lang)`، و`statements_from_table.py` بيبعت `title_en="Ledger"` (قرار المالك: **Ledger** مش اسم الملف). (٣) العملة في الإنجليزي **كود ISO** (`CURRENCY_EN` · `english_currency()` في `statements.py`): `EGP` مش `pounds` (قرار المالك). (٤) ملحق الأدلة وقائمة المصادر في `html.py` بقوا بلغة الصفحة.
  **القياس بعد:** الصفحة الإنجليزية **٠** مقطع عربي (كانت ٢٢) · العربية **٦٩** زي ما هي · `EGP` ×٤ و`Ledger` ×١٢ في الإنجليزية، و`جنيه` ×٤ و`الدفتر` ×١٤ في العربية.
  **حارس:** `tests/test_an_english_report_prints_english_labels.py` (٣ تستات: آخرها بيسأل إن مفيش حرف عربي في الصفحة الإنجليزية خالص، وكمان Word وExcel). **النفي:** رجّعت خلية الاسم عربي → `2 failed` · لاحقة العملة عربي → `1 failed` · عنوان المصدر في الملحق عربي → `1 failed`؛ ورجّعت كلهم → `3 passed`. ومعاها **٥٤ passed** على تصدير التقارير ولافتة الاعتماد وتستات الميزان والكشف.
## DF-205 [AR-18 · العربي] — دليل المستخدم بيوصف تبويبات وقائمة جانبية مش موجودة
- الموضع: `docs/user/guide-ar.md` (قسم «٤. شاشة البرنامج»)
- الحالة: **اتصلح — ٢٥ ديسمبر ٢٠٢٦.** القياس بالنافذة الحقيقية (`main_window(with_shell=True)` ثم قراءة النصوص):
  - **الشريط العلوي:** خمس تبويبات — الرئيسية · البيانات · التحليل · قرارات الصفوف · القوالب (الدليل كان بيقول «التقارير» و«الإعدادات»).
  - **تبويبات الشاشات:** ١٥ — الرئيسية · استيراد · البيانات · المحرّكات · جداول المستند · لوحات · التحليل · قرارات الصفوف · فحص الجدول · كشف البنك والمطابقة · مقارنة المصادر · الخبراء المعتمدون · قفل الشهر · الضريبة · PDF → إكسل.
  - **مفيش شريط جانبي للتنقل:** الدليل كان بيقول «الاتصال» و«التراخيص»، والمفاتيح اللي اسمها `shell.sidebar.*` بتخص شجرة مجموعات الميزانية جوه لوحة، مش تنقل. الصف اتشال وبقى «تبويبات الشاشات».
- الأثر على محمد: هو مش مبرمج وهيمشي على الدليل ويدوّر على حاجات مش موجودة.
- مسجّل 2026-12-12

## DF-206 [AR-19 · العربي] — الدليل بيوعد بتفصيل تقني والبرنامج بيرميه
- الموضع: docs/user/guide-ar.md:222 مقابل src/omni/ui/shell/controller.py:1548 و src/omni/ui/shell/failures.py:27-32
- القياس: مقروء من الكود مش متشغّل: الدليل بيقول الرسالة بتيجي «بتفصيل تقني بين قوسين»، والنداء بيمرر `explain(message)` بس، والدالة بترجّع جملة عربية واحدة وتتجاهل النص الأصلي.
- الأثر على محمد: العميل عنده مشكلة ومالوش حاجة يبعتها للدعم.
- الحالة: اتصلح — ٢٥ ديسمبر ٢٠٢٦.** الكود كان أحسن من الدليل: `failures.user_reason` بيسيب الجملة العربية كاملة بالسبب والخطوة، وبيشيل اسم الاستثناء و`(path=…)` بس. اللي كان غلط هو **وعد الدليل** («بتفصيل تقني بين قوسين») — اتصلح في قسم «١٤. لما حاجة تغلط».
- **والنص الكامل بقى ليه طريق:** زرار **«انسخ تفاصيل الخطأ»** (`objectName=copyErrorDetails`) في شريط الحالة بعد أي فشل تحميل، بينسخ `type(error).__name__ + ": " + error` على الحافظة، وبيختفي أول تحميل ناجح (`Shell.offer_error_details` · `copy_error_details` · `clear_error_details`).
- **الدليل:** `tests/test_error_details_are_copiable.py` — ٢ passed: ملف `.heic` وحش على نافذة حقيقية → الزرار موجود، والحافظة بتحتوي **نفس** `load_state["error"]` بالحرف · تحميل CSV سليم بعده → الزرار مش موجود والتفاصيل اتمسحت.
- **السطر والاتجاه (٢٥ ديسمبر ٢٠٢٦) — بالقياس، وبعد تصحيح:** النص المصدر «[OMNI-IO-015] صيغة غير مدعومة: .heic — صور الآيفون بصيغة HEIC مش مدعومة في النسخة دي؛ حوّلها إلى JPG من الهاتف أو من تطبيق الصور وافتحها تاني» **مفيهوش أي علامة اتجاه** (صفر من RLE/LRE/RLM/LRM/LRI/PDI بـ`unicodedata.bidirectional`). **التطبيق نفسه RTL** (`create_app().layoutDirection()` = RightToLeft) وليبل جديد في الشريط **بيورث RTL** — يعني الاتجاه ماكانش غلط من الأصل؛ الادعاء الأول إن الليبل كان LTR كان غلط واتصحح.
- اللي اتضاف للليبل: `LayoutDirection.RightToLeft` صريح + `TextFormat.PlainText` + `RLE…PDF` حوالين السطر. **مقارنة بالعين** (نفس الجملة مرتين في نفس الشريط، واحدة بعزل وواحدة من غيره): الفرق شبه معدوم — الصورة `/downloads/df206-bidi-compare.png`.
- **السبب الأرجح لوجع العين: طول الجملة في شريط ضيق**، مش الاتجاه. قرار الوالد (٢٥ ديسمبر ٢٠٢٦): **قصّر الشريط** بشرط إن النص الكامل يفضل ظاهر من غير hover.
- **المنفَّذ:** الشريط بيقول «مش قادر أفتح <اسم الملف> — <الكود>» (`shell.problem.short`)، والتلميح بيشيل **الجملة الكاملة**، وزرار «انسخ تفاصيل الخطأ» بينسخ **النص الكامل** (`type: message` بالكود والمسار)، والحوار اللي بيفتح على الفشل بيعرض الجملة الكاملة (مش محتاج hover).
- **التستات (`tests/test_error_details_are_copiable.py`، ٣ passed):** السطر < ٨٠ حرف وفيه الكود واسم الملف · التلميح فيه «صيغة غير مدعومة» · الحافظة فيها النص الكامل **مش السطر القصير** · الحوار شايل الجملة الكاملة · الاتجاه RTL والعزل وأول حرف عربي.
- **نص المصدر اتأكد إنه نضيف** في `imports/service.py`: «صيغة غير مدعومة: {suffix} — صور الآيفون بصيغة HEIC مش مدعومة في النسخة دي؛ حوّلها إلى JPG من الهاتف أو من تطبيق الصور وافتحها تاني». الغلطة «مش ندعومة» كانت في رسالتي أنا، مش في الكتالوج.
- **الصورة:** `/downloads/df206-short-line.png` (اتفتّشت بالعين: سطر قصير + الزرار).
- التست بيقرا النص من الليبل وبيشترط الاتجاه والعزل وإن أول حرف قوي بعد الكود عربي — بيسيب الباب مقفول على أي رجوع.
- **الصور:** `/downloads/df206-copy-details.png` (الزرار) · `/downloads/df206-sentence-and-button.png` (السطر والزرار مع بعض) · `/downloads/df206-bidi-fixed.png` (بعد إصلاح الاتجاه).
- مسجّل 2026-12-12
## DF-207 [AR-20 · العربي] — مفاتيح مكررة في الكتالوج، والنسختين بيتناقضوا
- الموضع: src/omni/branding/strings/ar.json:312,685 و 313,709 و 314,710 و 315,711 (نفس الأرقام في en.json)
- القياس: سكربت على الملفين: 713 مدخل، 709 مفتاح فريد، 4 مكرر في كل ملف. والنسخة الأولى من `warn.unknown_currency` بتقول «العملة اترمت» والأخيرة بتقول «الرقم اتقري من غيرها».
- الأثر على محمد: نص ميت في الملف، وواحد من النصين كذب على المستخدم لو انتبه.
- القياس: ٩٠٨ مفتاح في كل كتالوج، ٩٠٣ فريد، و٥ مكررة: أربع رسائل `shell.cross_source.warn.*` (النسخة الأولى بعلامات `{count}`/`{field}`/`{value}` والنسخة التانية اللي مواقع النداء بتستخدمها `{lines}`/`{column}`/`{label}`)، و`shell.depreciation.title` («الإهلاك» و«الإهلاك الدفتري»).
- الإصلاح: اتشالت النسخة الأولى الميتة (الـJSON بياخد الأخير، فالأولى مكانت بتوصل للمستخدم أصلًا)، والقيمة الظاهرة على الشاشة ما اتغيرتش. و`tests/test_catalog_has_no_duplicate_keys.py` بيقرا النص الخام: مفيش مفتاح مرتين، والكتالوجين بنفس المفاتيح، وكل القيم نصوص.
- الحالة: اتصلح — 13 ديسمبر 2026

## DF-208 [AR-21 · العربي] — نصوص عربية مكتوبة جوه الكود بره الكتالوج
- الموضع: src/omni/ui/window.py:353,356,396,425,547,677؛ src/omni/ui/designer.py:509,553,555؛ src/omni/ui/grid.py:593,594؛ وجدول الاختصارات في src/omni/ui/window.py:568-590
- القياس: بحث في الشجرة على نصوص عربية حرفية في نداءات الواجهة (setText/setToolTip/setPlaceholderText/QDockWidget/setAccessibleName): 15 نداء، منها 4 في src/omni/ui/views/dashboards.py لشاشة مش موصولة بتبويبات البرنامج.
- الأثر على محمد: هتفضل عربي في أي بناء إنجليزي، ولهجتها مختلفة عن الكتالوج.
- الإصلاح: **٢٧** نص عربي اتنقلوا للكتالوجين تحت `ui.*` (عناوين الـdocks، placeholder بحث الكتالوج، رسالة صورة الرسم، رسائل المصمم، تلميحات وأسماء الأزرار في جدول الاختصارات، تلات أسماء تبويبات، عدّاد رقم الصف، تلميح/اسم فلتر العمود). الكلام اللي بيظهر ما اتغيرش حرف، بس بقى بييجي من الكتالوج. و`tests/test_ui_text_comes_from_the_catalogue.py` بيقرا شجرة `src/omni/ui` بـAST وبيرفض أي نص عربي حرفي في `setText`/`setToolTip`/`setPlaceholderText`/`setAccessibleName`/`setStatusTip`/`setWindowTitle`.
- الحالة: اتصلح — 13 ديسمبر 2026

## DF-209 [AR-22 · العربي] — نفس المعنى بصيغتين على نفس الشاشة
- الموضع: src/omni/branding/strings/ar.json:218 مقابل 221؛ 48,120,142 مقابل 144؛ 632,636؛ 21,30,276,292,665؛ 88 مقابل 90؛ 142
- القياس: بحث وعدّ في الشجرة: «مفيش» 133 مقابل «مافيش» 4؛ «التاني» 16 مقابل «الثاني» 5؛ «التلات» 19 مقابل «التلاتة» 14. والمثنى بأربع صور: «صفّان» (21، 292)، «صفين» (30، 276)، «صفّين» (665)، و«عمودين» (26). و«التلات مصادر متحددين» صفتها المفروض «متحددة».
- الأثر على محمد: العميل بيشوف «المصدر التاني» جمب «المصدر الثاني» في نفس الجدول.
- القياس (13 ديسمبر 2026، على الكتالوج الفعلي): «مافيش» في مفتاحين (`shell.reviewers.empty` و`shell.reviewers.no_file`)، «الثاني» في واحد (`shell.cross_source.columns.source_second`)، و«التلات مصادر متحددين» في `shell.assurance.vat.ready` (الصفة مذكّر جمع على اسم مؤنث).
- الإصلاح: التلاتة اتوحّدوا على صيغة الكتالوج («مفيش» · «التاني»)، والصفة بقت «متحددة». وتست `test_the_arabic_catalogue_keeps_one_dialect` بيمنع رجوع أي صيغة منهم.
- **اللي ما اتغيرش وليه:** صيغ المثنى مش كلمة مكتوبة مرتين، دي موقعين: «صفّان»/«عمودان» مبتدأ قائم لوحده (شرايح المشروع)، و«صفين»/«فترتين» مفعول/مجرور جوه جملة (`report.rows.two`، `shell.cross_source.rows_word.two`). توحيدهم كان هيبقى خطأ نحوي، فالفرق ده مسجّل هنا مش متصلّح.
- الحالة: اتصلح — 13 ديسمبر 2026

## DF-210 [AR-23 · العربي] — أرقام عربية-هندية في موضع واحد من الواجهة
- الموضع: src/omni/ui/shell/cross_source_screen.py:1717
- القياس: مقروء من الكود مش متشغّل: `count_of(int(count or 0), "shell.cross_source.rows")` من غير `latin=True`، وباقي النداءات في نفس الملف كلها `latin=True`.
- الأثر على محمد: سطر تحذير واحد بيطلع «٣ صفوف» وسط واجهة كلها أرقام لاتينية.
- الإصلاح: النداء بقى `latin=True` زي باقي الملف، و`tests/test_ui_counts_use_latin_digits.py` بيقرا شجرة `src/omni/ui` بـAST ويتأكد إن **كل** نداء `count_of` في الواجهة طالب أرقام لاتينية، فأي عدّاد جديد بلا `latin` بيفشل قبل ما يظهر على الشاشة.
- الحالة: اتصلح — 13 ديسمبر 2026

## DF-211 [AR-24 · العربي] — «جنيه» محبوس في تقارير الميزان وكشف الحساب
- الموضع: src/omni/reporting/statements.py:38
- القياس: مقروء من الكود مش متشغّل: `CURRENCY = "جنيه"` ثابت، والوحدة بتتمرر لكل خانة فلوس في التقريرين، ومفيش أي وسيلة تغييرها.
- الأثر على محمد: لمحمد صح النهارده؛ لو المنصة اتباعت لمحاسب بره مصر، تقريره هيقول جنيه على أرقام مش جنيه.
- الإصلاح: `trial_balance` و`customer_statement` بقى ليهم باراميتر `currency` (افتراضيه `CURRENCY` = اللي كان)، و`_money` بتمرّره لكل خانة فلوس في التقريرين (١١ نداء). تست في `tests/test_reporting_export_defects.py`: ميزان بـ`currency="SAR"` كل خاناته وحدة `SAR` ومفيش «جنيه».
- الحالة: اتصلح — 13 ديسمبر 2026

## DF-212 [AR-27 · العربي] — «الورقات» بدل «الأوراق»
- الموضع: src/omni/imports/service.py:1522
- القياس: مقروء من الكود مش متشغّل: `f"الورقة «{wanted}» مش موجودة في الملف. الورقات اللي فيه: "`
- الأثر على محمد: رسالة خطأ بتظهر لما يطلب ورقة مش موجودة في ملف إكسل.
- القياس (13 ديسمبر 2026): الرسالة في `src/omni/imports/service.py:1666` بتقول «الأوراق اللي فيه»، و`tests/test_release_blockers_2026_12_12.py::test_a_missing_sheet_says_awraq` بيمنع رجوع «الورقات» — **17 passed** مع `tests/test_imports.py`. الملف اتحرك من السطر اللي في الإدخال، فالإدخال كان بيشاور على مكان قديم.
- الحالة: اتصلح — الإدخال كان بيشاور على سطر قديم في README — 13 ديسمبر 2026

## DF-213 [OMNI-XLS-SAFETY · العين الغريبة] [مانع] — تقرير سلامة .xls بيكدب: صفر أوراق وصفوف وأعمدة
- الموضع: `src/omni/ingest/reports.py:155-158` و`:184-187` و`:200-203` و`:216-248`.
- القياس: `omni ingest tests/fuzz/fixtures/seed.xls` بيطبع «محتوى مخفي: أوراق 0، صفوف 0، أعمدة 0 · ماكرو: لا · روابط خارجية: 0» والملف اتقرأ **11 صف**. الحقول مش مربوطة بالقراءة الفعلية.
- الأثر على محمد: تقرير السلامة بيقول «مفيش محتوى مخفي» على ملف فيه محتوى مخفي — كدبة في تقرير بيثق فيه.
- **اتصلّح** (17 ديسمبر 2026): التقرير بقى بيسأل `hidden_content_known` الأول — و`.xls` حاوية OLE
  مش ZIP، فالجواب **«مش معروف»** مش صفر: `omni ingest tests/fuzz/fixtures/seed.xls` بيطبع
  «الجداول المكتشفة: 1 — Sheet1[1]: **11 صفًا، 3 عمودًا**» وسطر المحتوى المخفي «**مش معروف** —
  الصيغة القديمة (.xls) مش بتتفحص»، وكذلك الماكرو والروابط. الصفر الكدّاب «أوراق 0، صفوف 0،
  أعمدة 0» مش موجود. الحارس: `tests/test_df213_xls_safety_report_is_honest.py` = **`2 passed`**.
- الحالة: اتصلح — 17 ديسمبر 2026

- **سابقًا:** اتصلح (12 ديسمبر 2026) — `hidden_content_known()` في `ingest/reports.py`، و`omni ingest` بقى يقول «محتوى مخفي: مش معروف — الصيغة القديمة (.xls) مش بتتفحص» بدل «أوراق 0، صفوف 0، أعمدة 0». تست على `tests/fuzz/fixtures/seed.xls`.
## DF-214 [OMNI-PROFILE-FLOAT · العين الغريبة] [مانع] — `omni analyze profile` بيحسب الفلوس float
- الموضع: `src/omni/cli/main.py:745` و`src/omni/analysis/profile.py:133-145`.
- القياس: عمود فيه 0.1 و0.2 → `"dtype": "Float64"` و`"total": "0.30000000000000004"`.
- الأثر على محمد: إجمالي في ملف تعريفي بيتطبع برقم مش موجود.
- **اتصلّح** (17 ديسمبر 2026): الجمع والوسط والوسيط بقوا `Decimal` في `analysis/profile.py`
  (`Decimal(str(value))` على كل قيمة). القياس على نفس حالة البند: عمود فيه `0.1` و`0.2` →
  `total` = **`0.3`** (كان `0.30000000000000004`)، `mean` = `0.15`، `median` = `0.15`؛ وعمود مبالغ
  حقيقي (1200.35 · 84500.50 · -3200.05) → **`82500.80`** بالقرش. الحارس:
  `tests/test_df214_profile_totals_are_exact.py` = **`2 passed`**، وبيفشل على الجمع بالـfloat
  (`sum([0.1, 0.2])` = `0.30000000000000004`).
- الحالة: اتصلح — 17 ديسمبر 2026

- **سابقًا:** اتصلح (12 ديسمبر 2026) — `analysis/profile.py` بيحسب total/mean/median بـ`Decimal`؛ 0.1+0.2 = «0.3». الـ`dtype` فاضل زي ما الملف حمله (Float64) لأنه وصف الملف مش حسابنا.
## DF-215 [OMNI-SAFETY-UI · العين الغريبة] — تقرير السلامة مش واصل للواجهة
- الموضع: `src/omni/imports/service.py` (مش بيقرا `report.hidden`/`macros`/`external_links`)، و`grep -rn "macros\|hidden_sheets" src/omni/ui` فاضي.
- القياس: صفر ذكر للحقول في الواجهة.
- الأثر: العميل بيدفع عشان يعرف ملفه فيه إيه، والتقرير بيقف عند الـCLI.
- الحالة: مفتوح — مسجّل 2026-12-12

## DF-216 [OMNI-DESKTOP-EMPTY · العين الغريبة] — التشغيل الافتراضي بيسيب التحليل والفحص فاضيين
- الموضع: `src/omni/desktop.py:298` مقابل `:318`.
- القياس: `build_window([])` → 36 صف في الشبكة، و`shell.analysis.summary()` = `''`، و`shell.assurance.summary()` = `''`.
- الأثر: أول شاشة بيشوفها محمد بعد التثبيت بلا كلمة.
- إعادة قياس (1 يناير 2027) على `build_window([])` عند `9b1cc41`: **البند مش بيتكرر**. التلات شاشات فيها جُمل عربية من غير أي نقرة:
  - التحليل: «36 صفًا · 5 أعمدة · مصاريف 2,312,508.01»
  - الفحص: «لم يُشغَّل فحص بعد. اضغط «شغّل الفحص» ليقرأ المحرك الجدول المفتوح.»
  - المراجعة: «صفر بنود في الطابور · صفر قرارات مسجّلة»
  و`facts` بتقول `rows=36, columns=6, tabs=17` على مجموعة العيّنة. يعني النص الفاضي اللي في القياس الأصلي اتصلح مع توصيل DF-156.
- تست الحراسة: `tests/test_the_first_screen_after_install_has_words.py` (٣ تستات: التحليل بيذكر عدد الصفوف، الفحص فيه جملة، المراجعة بتقول الطابور). الضابط: `summary` بيرجّع فاضي → التست بيسقط برسالته («التحليل فاضي في التشغيل الافتراضي»).
- اللي مش متحقّق: القياس على رندر offscreen مش نافذة ويندوز حقيقية؛ وشاشة الفحص لسه بتقول «لم يُشغَّل فحص بعد» لحد ما المستخدم يدوس — ده سلوك مقصود، مش فراغ.
- الحالة: اتصلح — 1 يناير 2027

## DF-217 [OMNI-README-DOOR · العين الغريبة] — README بيفتح بـ`omni --version` وهو مش موجود
- الموضع: `README.md:35` (وكمان `:9-11` و`:29`).
- القياس: `omni --version` → `No such option: --version` (exit 2). الصح `omni version`، واتأكدت منه: بيطبع `omni 0.1.7 (engine 0.1.0)`.
- الأثر: أول أمر في الوثيقة بيفشل.
- القياس (13 ديسمبر 2026، `dccb98c`): `README.md:35` بيقول `omni version` —
  الإدخال كان بيشاور على سطر قديم. `omni version` → `omni 0.1.8 (engine 0.1.0)`،
  و`omni --version` لسه بيرفض زي ما هو (`No such option: --version`)، وده مقصود:
  الأمر اسمه `version` مش خيار. مفيش سطر تاني في README بيفتح بـ`--version`.
- الحالة: مقفول — كان اتصلح قبل كده، والإدخال فضل مفتوح — 13 ديسمبر 2026

## DF-218 [OMNI-START-HERE-STALE · العين الغريبة] — START-HERE بيقول NF-01 مفتوح وهو مقفول
- الموضع: `docs/START-HERE.md:154-171`.
- القياس: `project init` + `commit-csv` + `report build` نجحوا و`"repaired_versions": []`.
- الأثر: الوثيقة بتقول للمستخدم إن حاجة مكسورة وهي شغالة.
- القياس (13 ديسمبر 2026، `dccb98c`): التلات أوامر خرجوا بكود ٠ على مشروع جديد:
  `omni project init /tmp/nf1` · `omni project commit-csv /tmp/nf1 --dataset sales --csv a.csv`
  · `omni report build --project /tmp/nf1 --dataset sales --out report.json`. التقرير
  بيشير لهش النسخة المسجّل نفسه (`dataset.content_hash` = `sha256` المصدر =
  `9137e79e4df77b5b7d604fd94eb550861b63c7be08455361e7d845c5484df681`) و`repaired_versions: []`.
- الإصلاح: `docs/START-HERE.md` صف NF-01 بقى **مقفول** بالقياس ده، وصف «بناء تقرير
  من نسخة مسجّلة» بقى ✅، وبلوك التفاصيل بقى مكتوب عليه إنه تاريخي مع الأرقام الحالية.
- الحالة: اتصلح — 13 ديسمبر 2026

## DF-219 [OMNI-REGISTER-P4-08 · العين الغريبة] — P4-08 «خلص» ودليله تقرير السلامة اللي بيكدب على .xls
- الموضع: صف P4-08 في `docs/register/OMNI-PROMPTS-REGISTER-370-items.md` مقابل DF-213.
- القياس: نفس قياس DF-213.
- الأثر: السجل بيشهد لبند بدليله اللي بيسقط.
- الحالة: مفتوح — مسجّل 2026-12-12

## DF-220 [AR-28 · العربي] — العدّاد صفر بيطلع مفرد، والمثنى «قاعدتان وقفت»
- الموضع: `src/omni/branding/counts.py:30-39` + `ar.json` مفتاح `shell.assurance.summary_capped.rules`.
- القياس: «3 نتائج · 0 خطأ · 0 تحذير» (الأفصح «بلا أخطاء»)، و«قاعدتان وقفت» (الأفصح «وقفتا»).
- الأثر: جملة عربية مكسورة على الشاشة عند الصفر والمثنى.
- الإصلاح: `count_of(0, key)` بيستخدم `{key}.none` لو العائلة عندها المفتاح («بلا أخطاء»/«بلا تحذيرات»/«بلا ملاحظات»)، وبيفضل على «صفر X» لو ماعندهاش (`shell.assurance.noun.roles` مثلًا). والمثنى في جملة «وقفت» بقى ليه صيغته: `shell.assurance.summary_capped.rules.two` = «{rules} وقفتا عند أول {cap} نتيجة»، والشاشة بتختاره لما عدد القواعد المتوقفة = 2.
- تستان: `tests/test_branding_counts.py` (الصفر بالكلمة، والعائلة اللي ماعندهاش `none` زي ما هي) و`tests/test_ui_assurance_screen.py::test_two_capped_rules_take_the_dual_verb`.
- الحالة: اتصلح — 13 ديسمبر 2026

## DF-221 [MONEY-11 · الحسابات] — `money_sum` بيرمي `InvalidOperation` على عمود فيه فراغ
- الموضع: `src/omni/analysis/relational.py:198`.
- القياس: `money_sum(pd.DataFrame({'مبلغ':[0.10,0.20,None]}), column='مبلغ')` → `decimal.InvalidOperation`.
- الأثر: صفر دلوقتي (مفيش مستدعي في `src`)، بس أول ما يتوصل بيمسك عمود فيه خلية فاضية.
- الإصلاح: `_money_values` بتتخطّى `None` والنص الفاضي، والفراغ مش صفر: الصفر بيقول «اتقاست وطلعت صفر». تلات تستات: عمود فيه فراغ = `0.30`، ومجموعة فيها فراغ = مجموع الباقي، وعمود كله فراغ = `0`.
- الحالة: اتصلح — 13 ديسمبر 2026

## DF-222 [TL-12 · الاختبارات] — إصلاح TL-9 من غير تست بيحرسه
- الموضع: تست السقف لسه على 0.0035 = ٤ خانات (السقف القديم)، والسقف بقى 12.
- القياس: القيمة 0.0000001 مش مغطاة بتست في مكان السقف.
- الإصلاح: التست القديم فضل على 0.0035 (٤ خانات) والسقف بقى 12، فالقيم اللي محتاجة أكتر من أربع خانات مكانتش متغطية.
- تست: `tests/test_xlsx_direct_styles.py::test_a_value_that_needs_more_than_four_places_keeps_them` — بيطلب `formatCode="#,##0.0000000"` (سبع خانات) في `_NUM_FMTS`، وبيتأكد إن الستايل بتاعه جوّه `cellXfs` وإن السبعة ≤ `MAX_EXACT_PLACES`.
- الحالة: اتصلح — 13 ديسمبر 2026

## DF-223 [BLD-9 · البناء] — `cellXfs` معلن ١٧ وفيه ١٨ في الكاتب المباشر
- الموضع: `src/omni/storage/xlsx_direct.py:184` — `count="{MAX_EXACT_PLACES + 5}"` والصواب `+6`.
- القياس: فك `styles.xml` من ملف مولَّد → `declared=17 children=18`، وخانة datetime بتشاور على `s="17"` برّه العدّاد. على `d1f656f` كان 10/10 سليم.
- الأثر: ملف إكسل مخالف للسكيما؛ إكسل بيسامح، وبرامج تانية لأ.
- الحالة: مقفول — الإصلاح والتست اللي كان ناقص موجودين (شوف تحت) — مسجّل 2026-12-12

- **سابقًا:** اتصلح (12 ديسمبر 2026) — `cellXfs count = MAX_EXACT_PLACES + 6`.
- التست اللي كان ناقص (13 ديسمبر 2026): `tests/test_xlsx_direct_styles.py` بيقرا `styles.xml` نفسه ويتأكد إن العدّاد = عدد `<xf>`، وإن كل `s=` اللي الكاتب بيستخدمه (`_STYLE_DATE` و`_STYLE_DATETIME` وخانات الأرقام) جوّه العدّاد.
## DF-224 [PERF-11 · الأداء] — تصدير الإكسل بينفّذ الاستعلام مرتين
- الموضع: `src/omni/storage/xlsx_stream.py:205` + `:243-266` (تمريرة لحساب خانات العمود ثم تمريرة للكتابة)، ونفس الشكل في `xlsx_direct.py:365` + `:197-216`.
- القياس (200 ألف صف × 13 عمود): 11.58ث → **14.50ث** (×1.25)، وتمريرة القياس لوحدها **2.83ث**. على 10 مليون صف ≈ +140ث.
- التحليل: التكلفة في لفّة Python على كل خلية (2.6 مليون خلية)، مش في تنفيذ الاستعلام نفسه؛ واستعلام تجميع واحد (`max(length(...))`) بيدّي خانات مختلفة عن `_shown_places` (6 لـ`5.333333` بدل 2)، يعني بيغيّر شكل الأرقام في كل تصدير.
- الحل المقترح: مادة وسيطة (temp table) تُقرأ مرة، وخانات العمود تتحدد منها بنفس `_shown_places`، والكتابة من نفس المادة.
- إعادة قراءة (13 ديسمبر 2026، `cdca051`): لسه مفتوح، ومحتاج جولة لوحده مع قياس قبل/بعد
  على نفس الـ200 ألف صف (المرجع المسجّل: 11.58ث → 14.50ث، والتمريرة لوحدها 2.83ث).
- **قياس قبل/بعد (13 ديسمبر 2026، على `e764853`، DuckDB على جهاز التطوير، 200 ألف صف × 13 عمود،
  جدول مبني بـ`range(200000)`):**
  - التصدير الحالي كما هو (الاستعلام مرتين): **11.31ث** (ملف 15.3 ميجا).
  - تمريرة حساب الخانات لوحدها: **3.45ث** من الـ11.31 (≈30%).
  - بعد تنفيذ الاستعلام **مرة واحدة** في جدول مؤقت والتمريرتين بيقروا منه (تجربة اتعملت واتراجعت):
    **11.35ث** — فرق في حدود الضوضاء.
  - **الاستنتاج:** تنفيذ الاستعلام التاني **مش** هو التكلفة (الاستعلام هنا مسح بسيط)، والتكلفة في
    **لفّة Python على 2.6 مليون خلية** — تمريرة القياس وحدها 3.45ث، والباقي الكتابة. يعني الحل
    المقترح فوق (temp table) **اتجرب ومابيديش مكسب**، والصح هو تقليل اللفّة نفسها: حساب خانات
    العمود باستعلام تجميع واحد بنفس قاعدة `shown_places` (والاعتراض المسجّل إن `max(length(...))`
    بيدي 6 لـ`5.333333` بدل 2 لازم يتحل بكتابة القاعدة نفسها في SQL، مش بتغيير شكل الأرقام).
  - أمر إعادة القياس: `python /tmp/bench224.py` (بناء 200 ألف صف + `export_query` + زمن)،
    و`/tmp/bench224b.py` لتمريرة القياس لوحدها.
- الحالة: مفتوح — مسجّل 2026-12-12 (السبب والقياس أعلاه؛ الإصلاح محتاج تغيير حساب الخانات نفسها)

## جولة عدسات ٢٠٢٦-١٢-١٢ على 84b3705 — البنود اللي اتصلحت واللي اتسجّلت

## DF-225 [ARCH-12 · معمارية] — `extract/signatures.py` موديول موجود ومش موصول (orphan +1)
- الموضع: `src/omni/extract/signatures.py` · المستدعي الوحيد كان `tests/test_extract_signatures.py`؛ `grep -rn "extract.signatures" src` = صفر، والـorphans 82 → 83.
- القياس/الإصلاح: اتصلح — باتش الوايرنج `omni-p1-31-signature-wiring` طبق على 84b3705: `engine.py:43 from omni.extract.signatures import find_marks` و`models.py`/`__init__.py` بيعرّفوا العلامة. `19 passed`.
- الحالة: fixed bec17bb — مسجّل 2026-12-12

## DF-226 [AR-29 · عربي] — «5 قراءة على 3 قناة» في ملاحظات ملف القياس
- الموضع: `src/omni/imports/service.py` `_measurement_notes`.
- القياس/الإصلاح: اتصلح — `count_of` على `imports.measurement.readings/channels`: «5 قراءات على 3 قنوات»، «قراءة واحدة على قناة واحدة»، «قراءتان على قناتين». `9 passed`.
- الحالة: fixed febb757 — مسجّل 2026-12-12
- التغطية: `tests/test_arabic_counts_in_screens.py::test_five_readings_on_three_channels_read_as_a_plural` (اتظبط في الاختبار ده)

## DF-227 [AR-30 · عربي] — «فاصل القراءات: 5 ثانية»
- الموضع: `src/omni/imports/service.py` `_interval_text`.
- القياس/الإصلاح: اتصلح — «5 ثوانٍ»، «ثانيتان»، «ثانية واحدة»، و0.5 ثانية زي ما هي.
- الحالة: fixed febb757 — مسجّل 2026-12-12
- التغطية: `tests/test_arabic_counts_in_screens.py::test_a_five_second_interval_reads_as_seconds` (اتظبط في الاختبار ده)

## DF-228 [AR-31 · عربي] — «3 خلية قراءة فاضية اتجاهلت»
- الموضع: `src/omni/readers/measurement.py` `_notes`.
- القياس/الإصلاح: اتصلح — «3 خلايا قراءة فاضية اتجاهلت»، و11 «11 خلية».
- الحالة: fixed febb757 — مسجّل 2026-12-12
- التغطية: `tests/test_arabic_counts_in_screens.py::test_three_skipped_cells_read_as_cells` (اتظبط في الاختبار ده)

## DF-229 [AR-32 · عربي] — «محتوى مخفي: أوراق 1، صفوف 1، أعمدة 1» — ومعاه `TypeError` كامن
- الموضع: `src/omni/cli/main.py` أمر `ingest`.
- القياس/الإصلاح: اتصلح — «ورقة واحدة، صف واحد، عمود واحد» و«ورقتان». وفي الطريق ظهر إن `hidden["hidden_columns"]` **عدد** مش ليستة، فأي `len()` عليه بيوقع الأمر؛ التست مسك ده.
- الحالة: fixed febb757 — مسجّل 2026-12-12

## DF-230 [AR-33 · عربي] — الـPDF العربي مش قابل للبحث ولا النسخ، والحد مش مكتوب لمحمد
- الموضع: `src/omni/reporting/pdf_arabic.py` (docstring + `_LettersFont`) · `src/omni/reporting/pdf.py` · `docs/user/guide-ar.md`
- القياس/الإصلاح: **اتقفل في ٢٧ ديسمبر ٢٠٢٦ (P1-31) — الحل النهائي في 0.1.44: طبقة واحدة.** الصفحة بترسم أشكال العرض زي ما هي، وخريطة الـ`ToUnicode` بتاعة الخط بقت بترجّع **حروف الكلمة** بدل الأشكال: `_LettersFont(TTFont)` مع `_letters_cmap`، كل جليف بيشاور على حروفه بعد NFKC ثم NFC، والجليف اللي بيجمع أكتر من حرف (لام-ألف) بيتكتب **مقلوب** عشان ترتيب القراءة اليمين-لشمال في القارئ يرجّعه لطبيعته. مفيش طبقة تانية ومفيش حبر غير مرئي: `_SearchableText` و`_invisible_copy` اتشالوا من الشجرة.
- **الدليل المقاس:** «تقرير» مرة واحدة، «المرحلة» مرة واحدة، «ضريبي» ٤٠ (عدد الخانات فعلًا) — بمحرّكين، PyMuPDF وpypdf، وبالترتيب المنطقي. ولام-ألف بترجّع الحرفين («إقفال» فيها ألفها؛ التست بيسقط لو حرف ناقص).
- **الصفحة ما اتغيرتش:** ٣ صفحات قبل/بعد بنفس المحتوى — **٠ بكسل مختلف** (pdfium، رندر 2×، bbox=None على كل صفحة).
- **التحديد:** ٩٩٥ توكن على صفحة كاملة بمحرك pdfium (محرك كروم للـPDF — متقاس على المحرك مش على واجهة كروم) — كل توكن بيرجع نفسه، **مفيش حتة من كلمة مجاورة**. الـ٣٦ «اختلاف» اللي طلعوا كلهم تقسيم من عندي لتوكن واحد (`1A` → `6-1A`، `ريب` → `ريبي`).
- **الضابط السالب:** حرف ناقص من جليف متجمّع بيسقّط التست. الكود القديم (الطبقة غير المرئية) اتشال مع التستات اللي كانت بتقيسه، والتست اللي فضل بيقيس الأشكال + الحروف في نفس المكان.
- ملاحظة قديمة لسه صح: مفيش تصدير PDF **من الشاشة** (`report_filters` = docx/HTML)، والمسار من الـCLI: `omni tax export --out …/re-computed.pdf`.
- الحالة: fixed (٢٧ ديسمبر ٢٠٢٦) — مسجّل 2026-12-12
- التغطية: `tests/test_reporting_pdf_arabic.py::test_the_text_layer_carries_the_original_letters` · `::test_every_drawn_glyph_points_back_at_its_own_letters` · `tests/test_reporting_pdf_fallback.py::test_a_wrapped_paragraph_copies_as_its_own_letters`

## DF-231 [TL-13 / MONEY-12 · الحسابات] — الين بخانتين في الورد/HTML، وتقرير الإكسل بيتجاهل العملة، والجدول على الشاشة محبوس على ٢
- الموضع: `reporting/numbers.py` `money_column_places` · `reporting/xlsx.py` `_number_format` · `ui/components/data_table.py` `Column`
- القياس/الإصلاح: اتصلح — خانات العمود = خانات العملة (JPY ٠، KWD ٣، EGP ٢) مع أوسع قيمة كأرضية؛ `xlsx` بيولّد `#,##0.000;(#,##0.000)` للدينار و`#,##0;(#,##0)` للين؛ `Column.decimals` بقت `int | None` و`Column.unit` جديد. تستات: `test_a_yen_column_in_a_report_table_shows_no_decimals`, `test_a_kwd_amount_in_the_excel_report_keeps_three_places`, `test_a_kwd_cell_on_the_screen_table_shows_three_places`.
- الحالة: fixed 568f04e — مسجّل 2026-12-12
- التغطية: `tests/test_money_places_everywhere.py::test_a_fractional_yen_amount_rounds_to_whole_yen_everywhere` (اتظبط في الاختبار ده)

## DF-232 [PDF-11 · تقارير] — `pdf_arabic._format_cell` بيطبع اسم الخانة جوه القيمة والرقم خام: «a1 1000.5 جنيه»
- الموضع: `src/omni/reporting/pdf_arabic.py` `_format_cell` (بينادى من `_report_table`).
- القياس/الإصلاح: اتصلح — `report_number` بس: «1,000.50» · «(250.25)» · «1,234.567»، ومفيش label في القيمة.
- الحالة: fixed 568f04e — مسجّل 2026-12-12
- التغطية: `tests/test_money_places_everywhere.py::test_the_arabic_pdf_cell_prints_the_figure_not_the_label` (اتظبط في الاختبار ده)

## DF-233 [PERF-12 · الأداء] — قارئ ملفات القياس بيقرا الملف كله في الرام ومفيش سقف
- الموضع: `src/omni/readers/measurement.py` `_table`
- القياس/الإصلاح: اتصلح — الملف مش بيتقرا كله بايتات مرة واحدة (أول 64KB بس للترميز والفاصل)، **والصفوف لسه بتتجمّع في الرام** لحد سقف صريح — الوصف الصح «سقف على القراءة الكاملة» مش «ستريم». الحدود: `MAX_COLUMNS=64`, `MAX_ROWS=1,000,000`, `MAX_ESTIMATED_BYTES=512MB` بكودي `OMNI-RDR-079`/`080` ورسالة عربية. تست بيمنع `read_bytes` على الملف كله.
- الحالة: fixed 18af414 — مسجّل 2026-12-12

## DF-234 [PERF-13 · الأداء] — زرار «ملف قياس» لسه متزامن على خيط الواجهة
- الموضع: `src/omni/ui/shell/import_screen.py` ← `controller.py:1048-1051`
- القياس/الإصلاح: القراءة نفسها بقت محدودة (DF-233)، وبقت بتتنفّذ على `TaskRunner` مش على خيط الواجهة: `start_measurement_preview()` بترجّع فورًا، والزرارين بيتقفلوا، ومؤشر `measurementBusy` بيظهر، والحالة بتقول «بيقرا»، والنتيجة بترجع على خيط الواجهة في الأحداث.
- **الدليل:** `tests/test_ui_import_measurement.py` — ١٢ passed، وفيهم قارئ بطيء (`time.sleep(0.4)` على الخيط التاني): التست بيسأل بعد النداء مباشرةً والزرار لسه مقفول والمؤشر ظاهر — لو النداء كان متزامن كان التست هيشوف الحالة بعد ما خلصت ويسقط. وضابط تاني: الرفض جاي من الخيط التاني بيوصل كرسالة بكوده، والزرار بيرجع يتفتح.
- **اتصلّح** (2026-12-12): القراءة بقت بتمشي على `TaskRunner` (`src/omni/ui/jobs.py`)، والعامل بيرجّع `("ok"|"refusal"|"failed", value)` من غير ما يلمس أي ويدجت؛ العرض كله في `_on_measurement_finished` على خيط الواجهة. الزرارين (`ملف قياس` · `معاينة`) بيتقفلوا، و`QProgressBar` بمدى 0..0 بيدور، وسطر «بقرا ملف القياس…» بيبان.
- القياس بعد الإصلاح: قراءة بتاخد 0.4 ثانية — `measurement_button.isEnabled()` = False و`busy.isVisibleTo(screen)` = True ونداء تاني بيرجع False، وبعد الخلاصة `preview is not None` والزرار رجع True.
- التست: `tests/test_ui_import_measurement.py::test_the_button_reads_off_the_interface_thread` و`::test_a_refusal_from_the_threaded_reader_lands_as_a_message`.
- الحالة: **مقفول** — 2026-12-12
## DF-235 [UX-7 · واجهة] — «معاينة» و«ملف قياس» بيرموا استثناء من غير ما يمسكوه
- الموضع: `src/omni/ui/shell/import_screen.py` `request_preview` و`request_measurement_preview`
- القياس/الإصلاح: اتصلح — `OmniError` بالكود والرسالة زي قبل، وأي استثناء تاني بسطر `shell.import.preview_failed` = «المعاينة فشلت: {reason}». تستين جداد (RuntimeError وValueError).
- الحالة: fixed 8043aa2 — مسجّل 2026-12-12
- التغطية: `tests/test_ui_import_measurement.py::test_a_preview_that_blows_up_says_so_instead_of_escaping_the_button` (اتظبط في الاختبار ده)

## DF-236 [PACK-12 · ضرائب] — الحزمة المسحوبة `accounting-eg-2026.2.0.json` فيها سطرين نصّهم اتحفظ غلط
- الموضع: `config/packs/accounting-eg-2026.2.0.json` `unsourced_items`
- القياس/الإصلاح: مقفول كملاحظة بقرار: النسخة المسحوبة بتفضل ببايتاتها وشهادتها الأصلية (`pack-ledger.json` فيه بصمة sha256 ليها، وتعديل نصها بيكسر 8 تستات)، والنص المتصلّح مكانه الحزمة الحيّة 2026.3.0.
- الحالة: closed as note — مسجّل 2026-12-12
## DF-237 [IMP-1 · الاستيراد والمدخلات] — انحدار: الرقم السالب بين قوسين بفاصلة آلاف — `(1,234)` بقى -1.234 ونوع DECIMAL
- الموضع: `src/omni/storage/columnar.py:281` · `src/omni/imports/service.py` `_decimal_hint`
- القياس/الإصلاح: اتصلح — القوس مش منزلة: `,[0-9]{3}\)?$`، و`_decimal_hint` بيشيل الأقواس وعلامة السالب قبل عدّ المنازل. تست: `(1,234)`/`(900)`/`(1,234,567)` → `[-1234, -900, -1234567]` وBIGINT والمجموع `-1236701`.
- الحالة: fixed 704d00d — مسجّل 2026-12-12

## DF-238 [BASE-1 · بناء] — `tests/BASELINE.json` بيسجّل رن وكوميت مش الرأس، فبيسأل «الرن فين في الشجرة»
- الموضع: `tests/BASELINE.json` · `scripts/check_baseline.py`
- القياس/الإصلاح: اتصلح — `source_commit` (اللي الرن جرّبه) + `nodes_from_run` + `head_commit` + `head_run`، و`provenance_errors` بيتحقق إن الكوميتين في الريبو وإن `head_commit` هو الـHEAD أو أبوه على الطريق ليه (الشرط الحرفي مستحيل على الكوميت اللي جواه).
- الحالة: fixed 8d84a3a — مسجّل 2026-12-12

## DF-239 [LINT-1 · بناء] — `make lint` أحمر: `scripts/make_test_documents.py` بيه 3 أخطاء ruff وملف مش منسّق
- الموضع: `scripts/make_test_documents.py:52,93,109,119`
- القياس/الإصلاح: اتصلح — B007 (`_shift`)، F401 (`io`)، S311 (`# noqa` مع سبب: بيانات اختبار بـseed)، و`ruff format`.
- الحالة: fixed bec17bb — مسجّل 2026-12-12

## DF-240 [PERF-14 · الأداء] — تقدير الذاكرة 96 بايت للقراءة مقابل ~320 مقاسة، وسطر العناوين بياخد صف من الحد
- الموضع: `src/omni/readers/measurement.py` (`BYTES_PER_READING`, حلقة الحدود في `_table`).
- القياس (عدسة ٠٦، رابع جولة): 900 ألف صف / 34 ميجا / 4 أعمدة — تحت كل السقوف — ذروة **946 ميجا** في 6.5 ث، وتقدير الكود لنفس الملف 2.7 مليون قراءة × 96 = 259 ميجا. وفوق السقف الرفض سليم (`OMNI-RDR-079` في 1.4 ث وذروة 379 ميجا). وملف فيه مليون صف بالظبط كان بيترفض لأن سطر العناوين بيتحسب في `MAX_ROWS`، فالحد الفعلي 999,999.
- الإصلاح: `BYTES_PER_READING = 320` (مقاس: 946 ميجا ÷ 2.7 مليون قراءة)، والفحص كل 10,000 صف بدل 50,000، وسطر العناوين مش صف قراءة (`data_rows = len(rows) - 1`). تستان: ملف بـ`MAX_ROWS` صف بالظبط بيعدّي وزيادة صف واحد بيترفض، والتقدير ≥ 320.
- الحالة: اتصلح — 12 ديسمبر 2026
- التغطية: `tests/test_readers_measurement.py::test_the_memory_estimate_matches_what_a_reading_really_costs` (اتظبط في الاختبار ده)

## DF-241 [S8 · الأمان] — خلية نصية بتبدأ بـ`=` بتتكتب صيغة حيّة في تقرير الإكسل
- الموضع: `src/omni/reporting/xlsx.py:152` (`worksheet.cell(..., value=str(cell))`)، والنصوص بتيجي من الملف عبر `table_report.py:194` و`:204` (اسم العمود) و`:280` (`str(item.period)`).
- القياس: `ws.cell(value="=1+1")` → `data_type='f'`، و`"=cmd|'/c calc'!A1"` → `'f'`. يعني عمود في ملف اسمه بيبدأ بـ`=` بيتفتح في إكسل بصيغة حيّة.
- الأثر: مش موصول بالواجهة النهاردة (`to_xlsx` مالوش نداء في `src`، وتصدير الشاشة بيروح لـ`xlsx_stream.write_string`)، فمش مانع تسليم — بس أول ما يتوصل بيبقى حقن صيغ.
- الإصلاح: الخلية النصية بتتكتب `data_type = "s"` صريحة، وتست بيتأكد إن `=1+1` و`=cmd|'/c calc'!A1` بيترجعوا نص بعد الحفظ.
- الحالة: اتصلح — 12 ديسمبر 2026
- التغطية: `tests/test_money_places_everywhere.py::test_a_text_cell_that_starts_with_an_equals_sign_stays_text` (اتظبط في الاختبار ده)

## DF-242 [R25 · التقارير والتصدير] — رقم سالب في الـPDF بيطلع بمربع فاضي قبل الإشارة
- الموضع: `src/omni/reporting/pdf_arabic.py` (`_format_cell` و`_cell`).
- القياس: الخانة كانت بتتحط قبلها `\u200e` (LRM) عشان `display()` يقلب `-3,250.25` لـ«3,250.25-»، والخط `IBMPlexSansArabic` مالوش شكل للحرف ده، فالصفحة كانت بتطلع «▯-3,250.25» (صورة عدسة ١١ على b54fe6b).
- الإصلاح: مفيش حرف تحكم خالص. الخانة الرقمية ما بتعديش على `display()` أصلاً (`_cell(rtl=False)`)، و`report_number` بترجّع الأرقام بترتيب LTR صح. تستان: (١) رقم سالب غير مالي في PDF بيطلع `-3,250.25` ومفيش `\u200e` ولا `\x00` في الـrawdict؛ (٢) كل حرف بيرسمه الـPDF موجود في cmap الخط المسجّل (`fontTools`).
- الحالة: اتصلح — 12 ديسمبر 2026
- التغطية: `tests/test_money_places_everywhere.py::test_a_negative_number_in_the_pdf_keeps_its_sign_on_the_left` (اتظبط في الاختبار ده)

## DF-247 [BASE-2 · بناء] — البيزلاين مابيعرفش ٧٦ تست جديد، فرن الويندوز بيموت عند خطوة البيزلاين قبل ما يشغّل حاجة [مانع]
- الموضع: `tests/baseline-windows-nodes.json` (مكتوب على `e699af3`)، والخطوة `python scripts/check_baseline.py --job suite-windows --test-log suite-pytest.log` في `windows.yml`.
- القياس: `git diff e699af3..HEAD -- tests/` = ٢٥ ملف، وفيهم ٧٦ دالة `test_` مش موجودة في البيزلاين (طبقة الضريبة، شاشتها، القارئ الرقمي، توجيه الصفحات، حماية الالتزام، تقرير التصدير، حوارات عربي). وشغّلت الفحص على لوج حقيقي لـ`tests/test_tax_screen.py` (١٧ تست) فرفض ١٧ بـ`New test not in the baseline` — يعني الميكانيزم شغال زي ما هو مكتوب، والرن الجاي هيموت هنا.
- الأثر: مفيش رن ويندوز هيوصل لخطوة التستات أصلًا؛ والشجرة خضراء محليًا فالفشل هيبان كأنه عيب في الرن مش في البيزلاين.
- ليه ما اتصلحش: تسجيل ٧٦ نتيجة `PASSED` بإيدي معناها كتابة قياس ما اتعملش. الاختيار لمحمد: (أ) يتسجلوا `PASSED` دلوقتي ويبقى الرن الجاي هو اللي يكشف أي واحدة `SKIPPED` على ويندوز، (ب) البيزلاين يتولّد من أول رن ناجح، والخطوة تبقى بتسجّل مش بتمنع لحد ساعتها.
- القرار (محمد، 13 ديسمبر): **(ب) بس بالطريقة الصح** — ممنوع ٧٦ `PASSED` من غير رن. الرن الأول بيسجّل، والبيزلاين يتولّد من نتايج ويندوز الحقيقية، والرن التاني بيمنع ويبقى أخضر.
- التنفيذ: `check_baseline.py --record PATH` بيكتب نتيجة كل تست زي ما ويندوز طلّعها (بما فيها `SKIPPED`) وبيسيب المقارنة مقفولة للرن ده لوحده؛ وبيرفض `FAILED`/`XPASS` برضه، لأن بيزلاين مكتوب فوق تست أحمر بيثبّت الأحمر. و`windows.yml` بقى فيه مدخل `baseline_record` (افتراضي `false`) بيوجّه خطوتي البيزلاين للوضع ده، والملف المسجّل بيتحمل كأرتيفاكت (`baseline-ui-windows.json` و`baseline-suite-windows.json`).
- تستان: على لوج حقيقي لـ`tests/test_tax_screen.py` — وضع التسجيل كتب **١٧** نتيجة وخرج `rc=0`، ووضع المنع على نفس اللوج رفض **١٧** بـ`New test not in the baseline`. يعني الوضع مؤقت ومكتوب، والمنع لسه شغال.
- **قياس الرن المسجّل (13 ديسمبر 2026، رن `49092196268`، head `30044b8`):** التسجيل اشتغل فعلًا ورفع `baseline-suite-windows.json` فيه **7,460** عقدة: **7,387 PASSED · 70 SKIPPED · 2 XFAIL · 1 FAILED**. الفاشل الوحيد `tests/test_packaging_completeness.py::test_every_data_path_in_the_spec_exists` — `C:\...\PySide6\Qt\translations\qtbase_ar.qm` مش موجود على ويندوز، وده اللي اتصلح في `6e56fef` (البحث بقى في الشكلين). يعني الميكانيزم شغال والبيزلاين بيتكتب من ويندوز نفسه.
- **الملف ماتحفظش في الشجرة عن قصد:** الرأس اللي اتقاس (`30044b8`) فيه الفشل ده، والقاعدة إن البيزلاين مايتكتبش فوق تست أحمر؛ والسويت نفسها اتنقلت للينكس (`79bb88b`)، فالمطلوب أول رن لينكس هو اللي يسجّل بيزلاين لينكس.
- الحالة: مؤقت — أول رن ويندوز بيسجّل، وبعده يتولّد البيزلاين من الملف المسجّل ويترجع المنع. مسجّل 13 ديسمبر 2026

## DF-248 [TAX-9 · الضريبة] — عمود «المصدر» بيقصّ عنوان المصدر، ومجموع الأعمدة بيطلع برّه الجدول [متوسط]
- الموضع: `src/omni/ui/shell/tax_screen.py` (عمود `source`)، `src/omni/ui/components/data_table.py` (`_fit_columns`).
- القياس (رندر offscreen بعرض ١١٨٠): العمود عرضه ٢٠٠ بكسل، وعنوان المصدر ١٠٣ حروف (٣٤١ بكسل بالخط)، فالخانة طلعت «... 405 لسنة» — دليل مقصوص مقروء كأنه الدليل كله. ونفس الرندر بيّن مجموع الأعمدة ١٢٤٠ مقابل فيوبورت ١١٢٦، فالعمود الأخير («الحالة») كان برّه الحافة ومقطوع في نص الكلمة من غير «…»، وعمود الترقيم كان واخد ١٨٧ بكسل لرقم واحد.
- الإصلاح: العمود اتشال (العنوان كامل، بلف تلقائي، في السطر فوق الجدول مع اسم الحزمة وحالة المراجعة)، و`_fit_columns` بقى بيوزّع على مرحلتين: الأرضيات الأول والباقي عليها، والمجموع بيساوي عرض الجدول، وعمود الترقيم بياخد عرض محتواه. تست واحد: المصدر كامل في `pack_line` ومفيش عمود `source` (`tests/test_tax_screen.py::test_the_source_is_read_in_full_above_the_table_not_cut_in_a_cell`). ومجموع عرض الأعمدة ≤ الفيوبورت **مقاس بالرندر** (١٢٤٠ مقابل ١١٢٦ قبل الإصلاح) ومفيش له تست حارس لسه — كان مكتوب هنا إنه تست تاني وهو مش موجود (تصحيح 13 ديسمبر 2026).
- الحالة: اتصلح b52dea0 — 13 ديسمبر 2026

## DF-254 [LIC-1 · الترخيص] — مفيش مفتاح عام مشحون، فمين يقدر يفعّل ترخيص؟ الحقيقة: محدش، وأي حد
- الموضع: `src/omni/commercial/activation.py:206` (`BUILTIN_KEYS`) · `:216-233` (`load_trusted_keys`) · `src/omni/licensing/keys.py:49` (`TrustedKeys.empty`)
- القياس (13 ديسمبر 2026 على `662498d`، بالتشغيل): `trusted_key_count()` = **0** · `load_trusted_keys().key_ids()` = **()** · `resolve_status(trusted=…)` → `state="missing"` و`features` فاضي · ومجلد `src/omni/commercial/trusted_keys` **مش في الشجرة** و`find . -name '*.pub'` = صفر ملف.
- **الحقيقة زي ما هي:** الترخيص **مش مفتوح على البحري** — `verify_document` بيدوّر على `key_id` في المجموعة الموثوقة، ولو مش موجود بيرفض المستند. يعني في البناء ده **مفيش عميل يقدر يفعّل ترخيص مدفوع**، والبرنامج بيفضل على `licence=open` (سطر البدء نفسه بيقول `commercial=False licence=open`). العيب مش «أي حد يشغّل كل حاجة»، العيب إن **البوابة مقفولة على الكل**.
- **والمكسب اللي منها:** بما إن `load_trusted_keys` بيرجع لمتغير البيئة `OMNI_LICENSING_KEYS` أو لمجلد `<state>/keys` **لما البناء ميفش حمل مفتاح**، فأي حد يقدر يكتب مفتاحه العام في مجلد حالته ويوقّع ترخيصه بنفسه، والبناء هيقبله. يعني في نفس الوقت: العميل الشرعي مش قادر يفعّل، وأي حد تاني يقدر يفعّل لنفسه.
- الأثر على محمد: أي نسخة تتشحن النهارده إما بلا ترخيص شغّال أو بترخيص بيتحدد من جهاز المستخدم نفسه — الاتنين مش صالحين للبيع.
- مرتبط بـ: **DF-61 [مانع]** (نفس السبب: المفتاح المشحون مش موجود) و**P21-46** في السجل (اتنزل من «خلص» لـ«ناقص» 13 ديسمبر 2026).
- **الإصلاح (13 ديسمبر 2026، نفس اليوم):** باب التفعيل الذاتي اتقفل. `load_trusted_keys` مبقتش ترجع لمجلد `<state>/keys` ولا لمتغير `OMNI_LICENSING_KEYS` في بناء عادي — الباب ده بيتفتح بس بمتغير تطوير صريح `OMNI_DEV_LICENSING=1`، وعليه تست. نفس الباب اتقفل في `src/omni/cli/main.py` و`src/omni/connectors/licensing.py`. وخط الأنابيب بقى مقيس في `tests/test_licensing_key_pipeline.py` (6 تستات بمفاتيح اختبارية مولّدة جوّه التست: الشحن من مجلد البناء · التدوير بمفتاحين · الإلغاء بقائمة موقّعة · الباب المقفل · باب التطوير · بناء بلا مفتاح).
- **المتبقي:** مفتاح الإنتاج نفسه. خطواته لمحمد في `docs/LICENSING-KEY-SETUP.md` (المفتاح الخاص في الخزنة، والعام في `src/omni/commercial/trusted_keys/`)، والمجلد لسه فاضي. لحد ما يتحط، **مفيش عميل يقدر يفعّل ترخيص مدفوع** — وده DF-61.
- الحالة: مفتوح — مسجّل 13 ديسمبر 2026

## DF-255 [DOC-14 · التوثيق وإعادة البناء] — عدّاد بوابة الأنواع بيعدّ 62 وملخص mypy بيقول 66
- الموضع: `scripts/check_mypy_baseline.py:57` (`counts`) مقابل ملخص `python -m mypy`.
- القياس (13 ديسمبر 2026، `c45fd0a`): `python -m mypy` → «**Found 66 errors in 19 files** (checked 437 source files)»؛ و`python scripts/check_mypy_baseline.py` → «mypy debt: **62** error(s) in 19 file(s); baseline 66 in 19». نفس الشجرة، فرق **4**. **واتقفل على `67c83bf`: الاتنين بيقولوا 62 error في 19 ملف**، فالسقف 66 سقف مش عدّ. ملاحظة قياس (١٣ ديسمبر، مكنة المنسّق): نفس الشجرة `67c83bf` من غير أي تعديل، والسكربت فيها بيقول «mypy debt: **66** error(s) in 19 file(s); baseline 66 in 19» — يعني الرقم بيتغيّر مع نسخة mypy مش مع الشجرة، والسقف 66/19 هو المرجع في البوابة. التست `tests/test_open_defects_mypy_row_is_true.py` بيعيد قراءة الرقمين من `ci/mypy-baseline.txt` و`check_mypy_baseline.py` ويمنع رجوع الادعاء.
- الأثر: السقف 66 فمفيش خطأ جديد بيعدّي، لكن الرقم اللي في الوثائق (66) مش هو اللي البوابة بتعدّه (62)، فأي حد يقارن الاتنين هيفتكر فيه تراجع أو زيادة.
- قياس ٢٥ ديسمبر ٢٠٢٦ (٠٫١٫٣٧): إصلاحات DF-17 · DF-21 · DF-26 · DF-16 شالت أخطاء أنواع، والسكربت والملخص الاتنين بقوا **44 error في 16 ملف**، والـ`ci/mypy-baseline.txt` اتخفض لـ`# total 44`/16 سطر، وصف البوابة فوق بقى 44/16.
- الحالة: **مقفول 13 ديسمبر 2026** — كان فرقًا على `c45fd0a` واختفى على `67c83bf`؛ الإدخال باقٍ كسجل، والتست بيمنع رجوعه.

## DF-256 [TEST-1 · الاختبارات] — تلات ملفات بتاخد ١١٢ ثانية من مجموعة core، وواحد منهم بيقتل الدفعة
- الموضع: `tests/test_extract_isolation.py::test_a_killed_worker_takes_its_child_with_it` · `tests/test_extract_dotted_leader_pages.py` (fixture `nist_tables`) · `tests/test_viz_large_render.py::test_ten_million_rows_scatter_through_render_with_a_notice`.
- القياس (١٣–١٤ ديسمبر ٢٠٢٦، `ac277bf`، CPU واحد و~١٠٠ ميجا رام فاضية، من `--durations=5`): الأول **84.02s** والملف **87.99s** · التاني **27.63s setup** والملف **29.18s** · التالت **`exit=137` (SIGKILL/OOM)** بعد ما 4 تستات منه عدّوا.
- السبب في الأول: `budget = 80.0 if cpu_count < 2 else 20.0`، والقتل بيحصل **عند نهاية الميزانية**، فالميزانية هي زمن التست نفسه.
- الإصلاح (الأول): سلّم ميزانيتين — `8.0` وبعدها `40.0` لو العملية الابنة ما كتبتش الـmarker. **نفس الضمان:** `killed is True` · `marker.exists()` · `pid > 0` · `beat.exists()` · والنبض واقف بعد 4 ثواني. القياس بعده: **12.01s** للتست و**15.96s** للملف (من 88.05s).
- التاني: الـfixture **أصلًا `scope="module"`** والتست **أصلًا `@pytest.mark.slow`**، والـ27.63s استخراج واحد حقيقي لملف 90 صفحة بيخدم 4 تستات. تصغيره بيغيّر اللي التست بيقيسه، فمش هيتغيّر من غير قرار.
- التالت: **أصلًا `@pytest.mark.slow`** وبيبني 10 مليون صف. **اتعمل حارس ذاكرة** في `tests/memory_guard.py`: `available_bytes()` بيقرا `MemAvailable` على لينكس و`GlobalMemoryStatusEx` على ويندوز، و`required_bytes(rows, columns)` = الصفوف × الأعمدة × 8 بايت × 4 + 256 ميجا أرضية، و`guard(...)` بترجّع سبب الـskip بالأرقام (المتاح · المطلوب · الحجم · OOM). التست بينادي `guard(rows=10_000_000, columns=2)` قبل ما يبني أي حاجة. حارس الحارس: `tests/test_memory_guard.py` — مكنة كفاية مفيش سبب · مكنة صغيرة السبب فيه الأرقام · التقدير بيكبر مع الحجم · القراءة الحقيقية رقم موجب. **والـOOM ده ضغط لحظي مش حجم**: بعد الحارس، الملف كله عدّى `5 passed in 7.22s` والتست نفسه 2.87s — يعني اللي قتله كان ~100 ميجا رام فاضية مع شغل جنبه، مش إن الرندر محتاج رام ضخمة. فالحارس بيمنع القتل في اللحظات الحرجة، ومش بيمنع التست إنه يشتغل — وده سبب كافٍ إن الإدخال يفضل «جزئي». ولأن السلوك نفسه (`render.py:474`: أي جدول فوق `LARGE_ROW_LIMIT = 100,000` بيدخل نفس مسار الـbinning) اتحرس كمان بحالة **مليون صف** مش `slow` وبتعدّي في **0.78s** على أي مكنة: `tests/test_viz_large_render.py::test_a_million_rows_takes_the_same_binning_path_and_says_so`.
- الحالة: **جزئي** — الأول اتصلح والتالت بقى محروس بالذاكرة (محلي، مش مدفوع)، والتاني سايب زي ما هو بقرار.
- ملاحظة قياس: ملفات بطيئة تانية اتقاست وسايبة زي ما هي لأنها بتقيس شغل حقيقي: `test_perf_10m.py` 47.31s · `test_ui_screens_do_not_leak.py` 32.76s · `test_ui_b_theme.py` 31.85s · `test_ui_load_offthread.py` 23.52s.

## DF-251 [PKG-9 · البناء والتغليف] — جوب ويندوز على جهاز محمد كان بيثبّت الحزمة ويلغي تثبيتها
- الموضع: `.github/workflows/windows.yml` (خطوة «Install the built setup and open the installed copy»).
- القياس: الخطوة كانت بتشغّل الـSetup بـ`/VERYSILENT` وتشغّل الـuninstaller بعده. على رانر GitHub مؤقت ده مقبول؛ على لابتوب محمد معناها إن الجوب بيلامس نسخته المثبتة (Program Files / HKCU).
- الإصلاح: الخطوة اتشالت من الجوب بالكامل (٧٧ سطر). الـexe بيتشغّل من فولدر الشغل مع `--selftest`، واختبار التثبيت الكامل بقى **مؤجل لبيئة ويندوز معزولة**.
- حارس: `tests/test_windows_workflow_is_hardened.py::test_no_step_runs_a_silent_installer_or_uninstaller` (بيرفض `/VERYSILENT` و`unins*.exe` في الملف).
- الحالة: اتصلح — 13 ديسمبر 2026

## DF-252 [PKG-10 · البناء والتغليف] — جوب ويندوز كان بيبني حزم بأنظمة مثبّتة على الجهاز نفسه
- الموضع: `.github/workflows/windows.yml` (خطوات tesseract · Inno Setup · 7-Zip).
- القياس: `choco install tesseract` / `innosetup` / `7zip` بتكتب في Program Files والريجستري. على جهاز شخصي ده تعديل على نظامه مش على فولدر الشغل.
- الإصلاح: خطوتا بناء المثبّت والأرشيف بقوا `if: ${{ !contains(runner.labels, 'self-hosted') && … }}` — بتشتغل على رانر GitHub بس؛ وtesseract ما بقاش بيتثبّت: الجوب بياخده من المكنة لو موجود، ولو مش موجود بيوقف برسالة بالاسم.
- المتبقي (مؤجل): بناء المثبّت والأرشيف على مكنة محمد محتاج نسخة portable من tesseract و7-Zip/Inno داخل فولدر الشغل — مؤجل لبيئة معزولة.
- حارس: `test_no_step_installs_a_system_package_on_our_own_machine`.
- الحالة: اتصلح — 13 ديسمبر 2026

## DF-253 [PKG-11 · البناء والتغليف] — جوب ويندوز كان بيكتب في بروفايل المستخدم
- الموضع: `.github/workflows/windows.yml` (خطوة «Open the real window from the built exe» و«Create a project in the real user folder and open it again»).
- القياس: الخطوتين كانت بتعملوا `%LOCALAPPDATA%\OmniAnalyzer` وتكتبوا جواه `writable-probe.txt` ومشروع دخان — يعني كتابة في بروفايل محمد نفسه.
- الإصلاح: الاتنين بقوا جوّه فولدر الشغل (`_work\appdata-probe` و`_work\smoke-projects`). اختبار المسار الحقيقي في البروفايل بقى **مؤجل لبيئة ويندوز معزولة**.
- حارس: `test_no_step_writes_outside_the_workspace`.
- الحالة: اتصلح — 13 ديسمبر 2026

## DF-249 [UX-8 · واجهة] — «13-12-2026» في شاشة الضريبة: مقاس ومش متكرر
- الموضع: `QDateEdit` في `tax_screen.py:247` (`setDisplayFormat("yyyy-MM-dd")`).
- القياس: ويدجت لوحده، `QDate(2026,1,25)`، اتجاه LTR وRTL: `text()` = `'2026-01-25'` في الاتنين، `date().toString('yyyy-MM-dd')` = `'2026-01-25'` في الاتنين، والرندر (صورتين PNG) بيوري `2026-01-25` في الاتنين. حاجة واحدة غريبة: `displayFormat()` بيرجع فاضي في RTL وبيرجع `'yyyy-MM-dd'` في LTR، والنص نفسه ما بيتغيرش.
- الأثر: مفيش نص مختلف على البناء ده، فمش بند واجهة. لو محمد لسه شايف «13-12-2026» على ويندوز، محتاج اسم الشاشة والعمود بالظبط لأن الودجت الوحيد في الشجرة اللي بيعرض تاريخ هو ده.
- الحالة: مقاس، مش متكرر — مقفول بالدليل 13 ديسمبر 2026

## DF-250 [R26 · التقارير والتصدير] — السالب في الـPDF: الورق سليم، وطبقة النص مش قراءة أمينة للصفحة
- الموضع: `tests/test_reporting_export_defects.py` (rp35، rp54) · `src/omni/reporting/pdf_arabic.py` (`_format_cell`, `_cell`).
- القياس: بعد ما الوحدة دخلت الخانة («(1,250.00) جنيه»)، اللي بيسحب نص الصفحة من الـPDF بيرجّع المقاطع بترتيب مختلف: `['الموردون', '\u2066', '1,250.00 ', '(', ')', 'جنيه']`، وفي جدول تاني `بند2⁦500.00()جنيه`. **الرندر نفسه سليم**: صفحة `neg2.pdf` بتوري «(1,250.00) جنيه» وصفحة `hard.pdf` بتوري «(500.00) جنيه» (اتفحصوا كصور، مش كنص).
- الإصلاح: rp35 بقى يلمّ المقاطع بترتيب مواضعها على الصفحة (x) ويتأكد إن الرقم بيبدأ بـ`(1,250.00)` — يعني القوسين حواليه مش معكوسين. وrp54 بيتأكد إن كل رقم في الوورد وصل للصفحة على مستوى الأرقام، وساب القوسين للتأكيد اللي بيقيس الرسم.
- الأثر على محمد: مفيش على الورق. اللي اتغيّر إن التست بقى بيقيس اللي القارئ بيشوفه مش ترتيب المقاطع في طبقة النص.
- الحالة: مقاس، مقفول بالدليل — 13 ديسمبر 2026

## DF-257 — لون التوكِن بيتستخدم برّه الدور اللي اسمه بيقوله، في الـQSS وفي بايثون
- الإصلاح (1 يناير 2027) — السبب الجذري: اللافتة في `src/omni/ui/shell/b_shell.py:193` كانت `setObjectName("BrandMark")`، والـQSS كله بيستايل `BrandTitle` — يعني العنوان **مالوش أي قاعدة** في التلات ثيمات، فوقع على لون افتراضي وطلع `#496180` على `#090D13` = 3.06:1 في عالي التباين. الاسم بقى `BrandTitle`، ولون العنوان بقى من الثيم نفسه: الفاتح `#FFFFFF` (12.4:1 على `#0F2C49`)، الغامق `#E6EDF6` (10.9:1)، عالي التباين `#EAF0F7` (18.0:1).
- القياس: خلفية الشريط مقاسة من بكسلات لقطة حقيقية للـSideNav (`/downloads/df257-{light,dark,high_contrast}-brand.png`، ١ يناير ٢٠٢٧): الغالب في مربع اللافتة `#0F2C49` في الفاتح والغامق و`#050E17` في عالي التباين، ولون النص من البكسلات التانية `#16202C` قبل / `#E6EDF6` و`#EAF0F7` بعد. **قاعدة مكتوبة ناقصة كانت هتخفي العنوان:** القاعدة القديمة `#FFFFFF` على شريط أبيض في الثيم الفاتح = 1.0:1 لو الاسم اتطابق من غير تغيير اللون.
- الضوابط السلبية: رجّع `BrandMark` → تست الاسم بيسقط · رجّع لون الفاتح `#16202C` → تست التباين بيسقط (`1 failed, 1 passed`).
- تست: `tests/test_the_app_title_is_readable_in_every_theme.py` (تستين: الاسم بيطابق الستايل في التلات ثيمات، والتباين على خلفية الشريط المقاسة).
- اللي لسه مفتوح في البند: **٢١ توكِن لسه بيتحطوا في أكتر من دور** (خلفية ونص) في الـQSS الغامق — العنوان اتصلح، والقاعدة العامة لسه محتاجة جرد.
- الحالة: جزئي — العنوان اتصلح بدليل مقاس؛ جرد الـ٢١ توكِن لسه

**اللي القارئ بيشوفه:** أي محاولة تعمل ثيم تباين عالي بتطلع شاشة فيها عنوان مش باين. مش
نظريًا: اتولّد الطقم واتصوّرت الشاشة، و`OmniAnalyzer` فوق الشاشة الرئيسية طلع `#496180` على
`#090D13` = **تباين 3.06:1** (المطلوب 7:1 للنص)، والثيم ما اتفعّلش في المنتج عشان كده.

**فين:** `src/omni/ui/assets/theme/omnianalyzer-b-dark.qss` (الـstylesheet) و
`src/omni/ui/components/data_table.py:660` و`:781` (`design.colour("text_primary", mode)`).

**القياس (14 ديسمبر 2026):** الـQSS الغامق بيستخدم التوكِنات برّه أدوارها: من ٨٥ لون،
**٢١ توكِن** بيتحط في أكتر من دور (خلفية وحد ونص). `text_primary` أكتر استخداماته **كخلفية**
فيتصنّف خلفية، وبايثون بيرسم بيه **نص** (`data_table.py:660` و`:781`). ولما اشتققنا الطقم
بالدور من الـQSS (١١٢ لون، ٢١ قسم) الشاشة فضلت مش مقروءة، لأن بايثون مستهلك تاني الـQSS
مش شايفه.

**الأثر على محمد:** ثيم التباين العالي **مش قابل للشحن** لحد ما ده يتحدد — ولو اتشحن بلا
كده، أول حاجة يشوفها على لابتوبه عنوان مش باين. والتصنيف الصح مش ممكن قبل ما يُحسم:
التوكِن ليه دور واحد بس، ولا يتقسم لتوكِن لكل دور في كل مستهلك (QSS + بايثون)؟

**القرار (14 ديسمبر 2026، محمد): (أ) — التوكِن ليه دور واحد معلن، وأي استخدام برّه الدور
يتصلّح في مكانه.** السبب المكتوب مع القرار: (ب) بيخلّي الغموض دائم، والريبو فيه أصلًا حاجات
بتوصف نفسها غلط كفاية.

**الجرد اللي اتعمل بالقرار ده (14 ديسمبر 2026):**
- **٢١ توكِن** من ٨٥ بيتحطوا في أكتر من دور في الـQSS الغامق (خلفية + حد + نص) — دول مصدر الغموض.
- **٤٢ استخدام** لـ`design.colour("…")` في `src/omni` اتفحصوا: **٣** بس بيغذّوا قلماً/نصًا،
  وواحد منهم `text_on_accent` في `filter_bar.py:158` (نص على لون بارز — سليم)، والاتنين التانيين
  `border_grid` في `data_table.py:589` و`:772` (حدود، سليمة).
- **موقع واحد مؤكد** بيرسم نص بتوكِن حد في قوالب الـQSS: `b_theme.py:560` →
  `QLabel#stepArrow` بيتلوّن بـ`border_default`.
- **تصحيح (14 ديسمبر 2026): «الموقع التالت» مش موقع واحد — الثيم نفسه نصّه مش موصول.**
  طبقة المكوّنات (`src/omni/ui/components/design.py:67`) عندها **مودين بس**:
  `design.MODES = ('light', 'dark')`، و`check_mode` بيرمي
  `ValueError: unknown mode 'high_contrast'; expected one of light, dark`.
  فيه **16** نداء `check_mode(` في `src/omni/ui`، وأولهم `components/surface.py:28` —
  يعني أي ويدجت مكوّن بيتبني والتطبيق في high-contrast بيرمي استثناء. الثيم مش مدخول من
  طبقة المكوّنات خالص؛ اللي بيشتغل هو ستايل A (`component_stylesheet`) بس.
  **ونتيجة كده إن رقم 3.06:1 اللي اتقاس فوق مكانش على شاشة ممكنة:** القياس اتعمل على بروب
  عمل monkeypatch لـ`design.MODES` عشان يفتح الثيم، فاللون اللي ظهر (`#496180` على
  `#090D13`) هو تركيبة «مكوّنات مبنية فاتح + ستايل high-contrast»، مش سلوك المنتج.
  ونفس الحاجة في مطاردة الـwidget بـ`childAt`: اللي طلع (`QLabel#emptyTitle` بـ`#1A1A1A`،
  و`QLabel#type-title`) هو `text_primary` بتاع **الفاتح** من `b_theme.py:564`
  (`QLabel { color: text_primary }`) بعد ما الكونترولر بيعيد تركيب ثيم المشروع — أثر بروب،
  مش عيب في المنتج.
- **الباقي اللي المفروض يتعمل (قرار أ):** الثيم لازم يبقى له مود في `design.MODES` مع قيم
  مشتقة، وبعدها يتقاس التباين على شاشة حقيقية مش على بروب. لحد ما ده يحصل، البند جزئي
  والرقم 3.06:1 مرفوع من الأدلة لأنه مش قابل للتكرار على نسخة من غير patch.
- **الإدخال اللي فوق في نفس الملف كان غلط، والسبب مكتوب:** الفقرة اللي قبل التصحيح ده كانت
  بتقول إن «الموقع التالت» ويدجت واحد بيرسم بلون `border_default`، ورقمها 3.06:1. ده غلط
  لأن الرقم اتحسب على بروب بيفتح الثيم بـmonkeypatch، ومفيش تكوين في المنتج بيدخل الثيم ده
  من طبقة المكوّنات أصلاً. مفيش إدخالين بيتكلموا عن حاجتين — ده نفس البند، والفقرة دي
  بتصحّح اللي قبلها.
- **القاعدة من هنا ورايح:** أي دعوى على الواجهة (تباين، لون، ترتيب، مقاس) بتتقاس على تكوين
  ممكن يحصل فعلاً في المنتج. مفيش بروب بـmonkeypatch، ومفيش ويدجت مبني بإيد برّه التطبيق.
  ولو احتجت بروب عشان تطلع رقم، الرقم مايدخلش السجل — يتكتب إن القياس مش موجود والسبب.

## DF-258 [PKG-12 · البناء والتغليف] — استيراد POSIX-only في `benchmarks/` بيكسر أي استيراد على ويندوز
- الموضع: `benchmarks/ops.py:31` (و`benchmarks/crossfilter_bench.py:6` و`benchmarks/run.py:120`).
- القياس: على مكنة بناء ويندوز (`windows-2022`) السويت وقفت في الـcollection: `tests/test_p3_13_spill_benchmark.py` → `ModuleNotFoundError: No module named 'resource'`. الاستيراد كان على مستوى الموديول، فأي أداة بتستورد `benchmarks.ops` كانت بتفشل قبل أي تست — حتى لو مش هتستخدم قياس الذاكرة.
- الإصلاح: `import resource` بقى في `try/except ImportError` مع `resource = None`، والقياس اتنقل لدالة `peak_rss_mb()` بترمي `RuntimeError("قياس الذاكرة مش مدعوم على ويندوز (resource مش موجود)")`؛ و`run.py` بيقول نفس الجملة، و`crossfilter_bench.py` بيطبع `peak_rss_mb: null` بدل ما يفشل. و`tests/test_p3_13_spill_benchmark.py` بقى عليه `pytestmark = skipif(sys.platform == "win32")`.
- حارس: `tests/test_p3_13_spill_benchmark.py` (بيتخطى على ويندوز بدل ما يفشل) + السويت على مكنة ويندوز في وركفلو `public-build.yml` بقت بتشغّله من غير `--ignore`.
- الحالة: اتصلح — 16 ديسمبر 2026 (كوميت `b4a88a1` وما بعده؛ الدليل: تشغيل السويت على `windows-2022`).

## DF-259 [PKG-13 · البناء والتغليف] — نهايات السطور على ويندوز بتغيّر بصمات الملفات المحسوبة
- الموضع: `.gitattributes` (كان بيثبّت ملفين بس: `tests/golden/report_golden.json` والـPNG).
- القياس: على مكنة بناء ويندوز، **~٢٩ تست** بتقارن بصمة `sha256` لملف في الشجرة (حزم ضريبية · سجلات مصادر · النص المنقول · الكوربس) فشلت برسالة «البيت في الشجرة مش البيت المسجّل»، ونفس التستات على **نفس الشجرة** على لينكس: **68 passed · 2 failed** (الفشلين بتوع الهيستوري بس). يعني الـcheckout على ويندوز حوّل نهايات السطور لـ`CRLF` فتغيّرت البصمات — ومنها كمان `test_prompts_verbatim` اللي بيدوّر على سنتينل بينتهي بـ`\n`.
- الإصلاح: `* text=auto eol=lf` في `.gitattributes`، فالملفات النصية بتتـcheckout بـLF على أي منصة. الاستثناءان القديمان زي ما هما.
- حارس: `tests/test_gitattributes_pins_lf_for_hashed_files.py` — `git check-attr eol` لازم يقول `lf` لكل ملف بتتحسب بصمته، والـ`report_golden.json` نصّي `lf` والـPNG `binary`، والشجرة نفسها مفيهاش `CRLF`.
- الحالة: اتصلح — 16 ديسمبر 2026 (كوميت `39b197e`).

## DF-260 [PKG-14 · البناء والتغليف] — العمليات الفرعية في التستات بتتقرا بترميز الصفحة على ويندوز
- الموضع: `tests/` (٢٢ موضع `subprocess.run(..., text=True)`)، والجذر في `tests/conftest.py`.
- القياس: على `windows-2022` تسع تستات فشلت بـ`AttributeError: 'NoneType' object has no attribute 'strip'` و`TypeError: argument of type 'NoneType' is not iterable` و`PytestUnhandledThreadExceptionWarning`. الـ`--tb=long` بيّن السبب بالحرف: `UnicodeDecodeError: 'charmap' codec can't decode byte 0x81` في `_readerthread` — الطفل بيطبع عربي UTF-8 والأب بيقرا بـ`cp1252`، فخيط القراءة بيموت و`stdout` بيرجع `None`.
- الإصلاح: `tests/conftest.py` بقى يضبط `PYTHONIOENCODING=utf-8` و`PYTHONUTF8=1` في بيئة الجلسة (الطفل بيورّثها) ويلفّ `subprocess.run` بـ`encoding="utf-8", errors="replace"` لما يكون `text=True`.
- حارس: نفس التستات التسعة على ويندوز (كانت ٩ فاشلة، وبقت بتعدّي بعد الإصلاح).
- الحالة: اتصلح — 16 ديسمبر 2026.

## DF-261 [PKG-14 · البناء والتغليف] — المنتج نفسه بيقرا مخرجات الأوامر بترميز الصفحة على ويندوز
- الموضع: `src/omni/plugins/sandbox.py:159` · `src/omni/extract/ocr.py:118` · `src/omni/extract/ocr.py:452` · `src/omni/reporting/pdf.py:64` — أربع نداءات `subprocess` بـ`text=True` ومن غير `encoding`.
- القياس: على `windows-2022` (رن التشخيص `49804994711`) خرجت ثلاث علامات من نفس السبب: (١) قالب تقرير من إضافة رجع نصًا مشوّهًا `'\xd8\xaa\xd9\u201a...'` بدل «تقرير مراجعة» — UTF-8 مقروء بـcp1252؛ (٢) إضافة حزمة قواعد رجعت `plugin vat wrote no JSON answer` وخيط القراءة مات بـ`UnicodeDecodeError: 'charmap' codec can't decode byte 0x81`؛ (٣) نفس الخيط قتل `test_startup_log` و`test_startup_imports`.
- الأثر على محمد: قارئ الصور (OCR) بيموت على ويندوز قبل ما يقرا ملف الـTSV لو المستند عربي — يعني فاتورة مسحوبة عربية مش بتتقرا في v0.1.8. ونفس الشيء في أي إضافة بترجّع نص عربي.
- الإصلاح: ترميز صريح `encoding="utf-8", errors="replace"` في الأربعة، و`UnicodeError` اتضاف لمتلقط استثناءات `available_languages` (كان بيطير لأنه مش `OSError`).
- حارس: `tests/test_child_process_encoding.py` — فحص AST على `src/omni` بيمنع أي `text=True` من غير `encoding`، وضابط سالب بيقيس إن cp1252 بيشوّه نفس الإجابة، وقياس حقيقي: صورة فيها «تقرير مراجعة» بالخط العربي اللي المنتج بيشحنه، tesseract بيرجّع ١١ حرفًا عربيًا سليمًا.
- الحالة: اتصلح — 16 ديسمبر 2026.

## DF-262 [PLG-02 · الإضافات] — استثناء الإضافة كان dataclass متجمّدة فبيتحول لـFrozenInstanceError
- الموضع: `src/omni/plugins/sandbox.py` (`PluginFailure`).
- القياس: `dataclasses.FrozenInstanceError: cannot assign to field '__traceback__'` من `contextlib._GeneratorContextManager.__exit__` — أي `contextmanager` بيعيد رفع الاستثناء بيسند `__traceback__`، والـdataclass المتجمّدة بترفض، فالسبب الحقيقي («الإضافة مكتبتش إجابة JSON») اختفى.
- الإصلاح: `PluginFailure` بقى `Exception` عادي بيحفظ `reason`.
- الحالة: اتصلح — 16 ديسمبر 2026.

## DF-263 [STORE-07 · التخزين] — مفتاح المشروع في البروفايل كان مقروءًا لكل مستخدمي الجهاز على ويندوز
- الموضع: `src/omni/storage/project.py:199` · `src/omni/storage/crypto.py:134` · `src/omni/storage/recovery.py:154` (`chmod(0o600)` وحده).
- القياس: `assert (33206 & 511) == 384` أي `0o666 != 0o600` على `windows-2022`: NTFS مش بيقرا بتات POSIX، فالملف بيفضل مقروءًا لكل المستخدمين. و`test_the_headline_is_short_and_comes_from_the_same_state` كشف كمان إن سطر الحماية على ويندوز مابيقولش إن المفتاح في بروفايل المستخدم.
- الإصلاح: `src/omni/core/filemode.py` — `restrict_to_current_user()` بيعمل `icacls <file> /inheritance:r /grant:r <account>:(F)` على ويندوز و`chmod 0o600` على POSIX، والتلاتة بينادوه؛ وسطر الحماية بقى «المفتاح في بروفايل المستخدم، ملفوف بحساب ويندوز بتاعك، ومش بينتقل مع المجلد» (٧٥ حرفًا).
- حارس: `tests/test_p3_07_key_leaves_the_project.py` بيسأل بـ`private_files.owner_only` (mode على POSIX، `icacls` على ويندوز) بدل `st_mode == 0o600`؛ و`tests/test_tax_screen.py::test_x4_a_path_on_screen_reads_left_to_right` بقى `skipif` على ويندوز بسبب مكتوب (مسار `C:\...` شكل منصة، واللف بـLRE/PDF سليم على الاتنين).
- الحالة: اتصلح — 16 ديسمبر 2026.

## DF-265 [UI-3 · الواجهة] — اللقطات الذهبية مرجعها لينكس، وويندوز بيقارن بيها بتسامح أعلى
- الموضع: `tests/test_ui_shell_golden.py` (`STRONG_LIMIT_FRACTION`).
- القياس: على `windows-2022` (السويت `49804535924`) الفرق عن المرجع **0.0274** للفاتح و**0.0160** للغامق، والحد كان 0.001؛ وعلى لينكس الفرق تحت 0.001. نفس الـQSS ونفس الألوان — الفرق من رَسترة الخطوط (ClearType ضد FreeType).
- الحل المؤقت (قرار محمد، 16 ديسمبر 2026): حد **0.035** على ويندوز و**0.001** على لينكس، والضابط السالب بيزيح 24 بكسل على ويندوز بدل 6 عشان يفضل يعدّي الحد.
- المطلوب لاحقًا: **لقطات ذهبية أصلية لويندوز** تتولّد على `windows-2022` وتُراجَع بالعين قبل ما تبقى مرجع، ووقتها الحد يرجع 0.001 على المنصتين.
- الحالة: مقفول — 17 ديسمبر 2026:** اللقطات اتولّدت على `windows-2022` (الرن `49991577478`، جوب `Regenerate the shell goldens on Windows` = success، أرتيفاكت `golden-windows`، 167,903 بايت) واتراجعت بالعين: نفس التخطيط بالبكسل (1440×900، نفس الأشرطة والجداول)، والفرق في رَسترة الحروف بس — الخريطة الكتلية للفرق مالهاش أي شريط متحرك، وكل الكتل المتغيّرة على سطور نص. المرجع بقى `tests/golden/shell/win32/home-{light,dark}.png` و`tests/golden/shell/posix/…`، والحد رجع **2.0 متوسط و0.001 نسبة قوية على المنصتين**، والضابط السالب رجع ٦ بكسل على الاتنين.
## DF-264 [TEST-1 · الاختبارات] — تسريب مجلد البروفايل بين التستات كان بيسقط مفتاح المشروع
- الموضع: `tests/test_p3_07_key_leaves_the_project.py::test_a_copied_folder_on_another_machine_names_the_recovery_key`.
- القياس: في السويت الكاملة على `windows-2022` (الرن `49804535924`) ثلاث تستات في `test_key_protection_windows` وقعت بـ`FileNotFoundError: ...\p\keys\project.key`، وهم نفسهم عدّوا في رن التشخيص لما اتشغّلوا لوحدهم. السبب: التست كان بيكتب `os.environ["OMNI_PROFILE_DIR"]` مباشرة مش بـ`monkeypatch`، فبيسيب مجلد البروفايل موجّه لمجلد `tmp` اتشال لكل التستات اللي بعده.
- الإصلاح: `monkeypatch.setenv` — الحالة بترجع زي ما كانت بعد التست.
- حارس: نفس التستات التلاتة في `tests/test_key_protection_windows.py` بقت بتعدّي في السويت الكاملة (الرن `49826315119`).
- الحالة: اتصلح — 16 ديسمبر 2026.

## DF-266 [A5 · الاستيراد والمدخلات] — حارس فك الضغط كان ناقص على مسار المصنفات
- الموضع: `src/omni/imports/service.py::_openpyxl_head` و`src/omni/ingest/readers.py::read_workbook`.
- القياس (من بند `D1` اللي كان `xfail`): مصنف ١٥٣ كيلوبايت فيه عضو واحد بيفك لـ**١٥٧٬٢٨٦٤٠٠ بايت** (نسبة ١٠٢٨×). المقاس المسجَّل في بند D1: المعاينة قبلته وزادت الذاكرة **٣٢٤ ميجا**، والتحميل وصل **١.٢٥ جيجا** وفشل بـ`MemoryError`. و`omni.readers.bounds.expansion_problem` كان موجودًا وبيحرس docx وeml بس — مسار المصنفات مابيندهوش.
- الإصلاح: `refuse_an_expanding_archive()` في `ingest/readers.py` بينده من `read_workbook` **ومن** `_openpyxl_head` (مسار المعاينة، وهو مسار مختلف تمامًا)، والرفض بـ`OMNI-ING-047` قبل فك أي بايت، والقياس من الـcentral directory.
- حارس: `tests/test_import_lens_gate.py::test_a_workbook_that_expands_past_the_part_limit_is_refused` — كان `xfail(strict=True)` وبقى تست عادي بعد ما عدّى. والضابط: ٦٠٤ تست في مسارات الاستيراد/الاستخراج عدّوا من غير رفض لمصنف سليم.
- الحالة: اتصلح — 17 ديسمبر 2026.

## DF-267 [UI-4 · الواجهة] — بناء الشل بينهار (access violation) في عملية طويلة بلا رسالة
- الموضع: `src/omni/ui/app.py:120 main_window` → `src/omni/ui/window.py:149 __init__` → `:506 _build_review_queue` → `src/omni/ui/shell/trust.py:64` (`ConfidenceBadge.__init__`).
- القياس (رن `50000633017`، جوب `crash`، `windows-2022`، الشجرة اللي دُفعت كمستودع بناء): تشغيل السويت كلها في **عملية واحدة** بـ`-v` انتهى بكود خروج **`-1073741819`** = `0xC0000005` **access violation**. آخر تست اتطبع قبل الموت: `tests/test_audit_numbers.py::test_no_screen_shows_a_number_nobody_computed`، و`faulthandler` طبع مكدّس المنتج اللي فوق — يعني الانهيار جوه بناء الشل الحقيقي مش جوه تست.
- **نقطة الانهيار مش ثابتة:** بالـ`-q` مات عند **٨٥٪** (الرن `49994177845`، ٢٤ دقيقة)، وبالـ`-v` مات عند **٢٧٪** (٦ دقايق). يعني مش تست واحد بيقتله — ده تراكم في العملية.
- **الضابط:** الثمانية ملفات واجهة المعزولة كل واحد لوحده = **`exit 0`** لكل واحد (`test_ui_access` · `test_ui_review_screen` · `test_ui_b_theme` · `test_ui_theme_repaint` · `test_dashboards_states` · `test_ui_design` · `test_theme_switch_is_cheap_and_fonts_are_shipped` · `test_ui_windows_do_not_accumulate`). فالانهيار محتاج تراكم العملية، ومش بيحصل في الاستخدام العادي اللي بيفتح الشل مرة واحدة.
- **الأثر المحتمل على محمد:** تطبيق سطح مكتب بيفضل مفتوح ساعات. لو نفس التراكم بيحصل في الاستخدام الطويل، البرنامج بيقفل بلا رسالة. **مش مقيس على جلسة استخدام حقيقية** — ده اللي محتاج قياس قبل أي إصلاح.
- المحاولة الأولى للقياس (رن `50006368411`، جوب `154144769650`) وقعت في **هارنس القياس** قبل أول دورة (صفر سطر `SOAK cycle=`، `SOAK EXIT CODE = 1`، والسبب `DF-268`) — يعني **مفيش قياس للانهيار لسه**، والجوب اتصلح وأعيد تشغيله.
- **القياس اللي بعده (١٧ ديسمبر، رن `50028886251` و`50041734073`): الأرقام الأولى كانت عيب في الهارنس مش في المنتج.** الهارنس كان بينادي `processEvents()` بس، و`deleteLater()` بيحجز الحذف في `DeferredDelete` والـevent loop الحقيقي هو اللي بيحرقه — فالنوافذ القديمة كانت بتفضل عايشة. بعد ما الهارنس بقى يحرّق `DeferredDelete`: `build` ثابت **0.4–0.5ث** على ١٢ دورة (كان بيطلع 0.6ث→111.5ث)، وذاكرة الجلسة **+٧٢٩ كيلو بايت** في ٦١ ثانية / ٧٦ دورة (كانت +٢٦٤ ميجا). يعني **مفيش تسريب في بناء/هدم الشل ولا في التنقّل**، والبطء والتدهور اللي اتقاسوا قبل كده ملغيين.
- **اللي لسه قايم:** الانهيار `0xC0000005` نفسه في السويت الكاملة (رن `50000633017`) — لسه بلا تفسير، ولسه بيتقاس بـA/B (`scripts/pytest_pump_deferred.py`: نفس السويت مرة عادي ومرة والحذف المؤجّل بيتحرّق بعد كل تست).
- **بروفة الشل في جلسة محمد:** الشل بيتبني **مرة واحدة** لكل تشغيل (`desktop.py:345` هو المكان الوحيد اللي بينده `main_window`، و`open_project` بيعيد تحميل البيانات بس). أول بناء على ويندوز **٠٫٦ ثانية**.
- الحالة: مفتوح — 17 ديسمبر 2026. **مش هيتصلح قبل ما يتقاس على جلسة استخدام حقيقية** (فتح/قفل الشل مئات المرات في عملية واحدة).


## DF-268 [UI-4 · الواجهة] — هارنس قياس الانهيار وقع قبل أول دورة: قراءة الذاكرة على ويندوز كانت بتفشل
- الموضع: `scripts/soak_ui.py` (`working_set_bytes`) في الشجرة اللي دُفعت كمستودع بناء `2093006`.
- القياس (رن `50006368411`، جوب `154144769650`، `windows-2022`): الخطوة «Two hundred cycles, memory every ten, faulthandler on» فشلت بعد ٣ دقايق و٣٩ ثانية بـ`SOAK EXIT CODE = 1`، و**صفر سطر `SOAK cycle=`** في اللوج — ولا دورة اشتغلت. الأرتيفاكت `soak-log` (٣٥١ بايت) جواه الـtraceback: `OSError: GetProcessMemoryInfo failed` عند `main():107 baseline = working_set_bytes()`.
- السبب: `kernel32.GetCurrentProcess()` بيرجّع مقبض ٦٤ بت و`ctypes` بيرجّعه `c_int` افتراضيًا فبيتقص لـ٣٢ بت، و`GetProcessMemoryInfo` مكنش عليها `argtypes` — فالمقبض وصل بايظ والنداء رجّع ٠.
- الإصلاح: `restype = ctypes.c_void_p` على `GetCurrentProcess`، و`argtypes = [c_void_p, POINTER(ProcessMemoryCounters), c_uint32]`، ومحاولة تانية بـ`K32GetProcessMemoryInfo`، وتعريف الـstruct على مستوى الموديول مع طباعة `SOAK counters cb=72` في اللوج. وقراءة الذاكرة بقت **مش قاتلة**: `memory_bytes_or_none()` بترجّع `None` والسطر بيقول `bytes=unavailable` والدورات تكمّل — الانهيار هو اللي بنقيسه مش الرقم.
- حارس: `tests/test_soak_ui_harness.py` — ٧ تستات: مقاس الـstruct ٧٢ بايت على x64، والقراءة على المنصة الحالية > ٠، وفشل القراءة بيرجّع `None` مش استثناء، و`--cycles 3` بتعمل ٣ بناءات وسطورها `unavailable`، والفرق بيتحسب من الأساس، ومفيش `delta` مخترع من غير أساس، والـworkflow لسه بينده `--cycles 200` وبيسجّل كود الخروج وسكيب المحوّل.
- الضابط المحلي: `python scripts/soak_ui.py --cycles 5` على لينكس → `SOAK counters cb=72` · `SOAK baseline bytes=424243200` · `SOAK cycle=1 bytes=470159360 delta=45916160` · `SOAK done cycles=5 bytes=584863744` · `SOAK EXIT CODE = 0`.
- الحالة: اتصلح — 17 ديسمبر 2026.

## DF-269 [P12 · التقارير] — الـPDF المصدَّر على ويندوز: النص العربي مش بيتقرا رجوع
- الموضع: `src/omni/reporting/pdf.py::to_pdf` — التحويل بـLibreOffice على ويندوز.
- القياس (رن `50010839419`، جوب `reporting-libreoffice`، `windows-2022`، بعد ما المحوّل بقى حقيقي): **`8 failed, 94 passed, 1 skipped in 233.89s`** و`CONVERTER SKIPS = 0`. خمسة من الـ٨ هي دي: `test_the_exported_pdf_reads_back_with_its_arabic` · `test_rp18_the_pdf_shows_the_header_and_the_date` · `test_rp31_the_footer_reads_page_n_of_m_in_arabic_order` · `test_rp33_the_sources_appendix_is_listed_in_the_table_of_contents` · `test_rp37b_each_customer_starts_on_a_new_page`.
- الشكل: النص المستخرج بيرجع حروف مفصولة ومبعثرة بدل الكلمة — `'الجالون' in 'م ل ا ة ي ق ...'` بيفشل، و`'صفحة' in 'ة ص ف ف ح د ١ ٦ ٥'` بيفشل. يعني الـPDF بيتعرض لكن **مش بيتقرا ولا يتنسخ عربي**، وده بيلمس محمد مباشرة (تقرير بيتسلّم لعميل).
- نفس التستات على لينكس: **عدّت** (١١٣ تست في مسار التقارير والتصدير، صفر فشل). يعني العيب في تحويل ويندوز مش في التست.
- **القياس الجذري مكتوب ومش متشغّل على ويندوز لسه:** `scripts/pdf_text_layer.py` بيطبع البرنامج المختار، وخطوط الـPDF المتضمّنة (`BaseFont` · `FontFile` · `ToUnicode`)، ونص الـdocx جنب نص الـPDF لنفس الخلية. خطوة `Measure the Arabic text layer of the exported PDF` في نفس الجوب بترفع `text-layer.json`. خط الأساس على لينكس: `BAAAAA+NotoNaskhArabic-Regular` متضمّن (`FontFile2`) وفيه `ToUnicode`، والكلمة موجودة. الفرضية الأولى (مش مؤكدة): ويندوز مالوش `Noto Naskh Arabic` فـLibreOffice بيستبدله بخط تاني.
- الحالة: **مفتوح بحدود أضيق** — 17 ديسمبر 2026: التكرار في أدوات mupdf (عيب قياس، اتصلح)، والباقي إن خلية جدول واسعة بتستخرج مبعترة في poppler. المتن سليم وبيتنسخ.

- **جولة الفلاتر (١٧ ديسمبر، رن `50073679303` ثم `50075497611`، `windows-2022`):** نفس التقرير اتحوّل ست مرات، وكل مرة اتقاست بنفس السكربت:
  | الفلتر | TEXTS MATCH | SPANS | كلمات ناقصة |
  | --- | --- | --- | --- |
  | `baseline` (`--convert-to pdf`) | False | 26 | 4 |
  | `tagged` (`UseTaggedPDF=true`) | False | 26 | 4 |
  | `pdfa2` (`SelectPdfVersion=2`) | False | 26 | 4 |
  | `tagged_pdfa2` | False | 26 | 4 |
  | `no_embed_standard` (`EmbedStandardFonts=false`) | False | 26 | 4 |
  | `odt_route` (docx → odt → pdf) | False | 26 | 4 |
  **كل الفلاتر بتطلع نفس الأرقام بالحرف** — يعني العيب مش في فلتر التصدير، ولا في مسار التحويل. اللي بيفضل: الـdocx نفسه أو استخراج pymupdf للخط المتضمّن. والكلمات الناقصة هي نفسها: `البند` · `القيمة` · `الجالون` · `الأمريكي`، والنص المستخرج بيطلع حروف مكرّرة (`ال بنندة` · `ةصففح`).
  الحارس: `.github/workflows/pdf-text-windows.yml` (`--filters`) بيقيس الستة في جوب واحد (~٤ دقايق) فأي محاولة جاية بتتقاس بنفس الرقم.
- **السبب الحقيقي (١٧ ديسمبر، نفس أرتيفاكت ويندوز، ثلاث أدوات استخراج على نفس الـPDF):**
  | الأداة | النص | الحكم |
  | --- | --- | --- |
  | `pdftotext` (poppler) | `تقرير المليون` · `قسم` · `القيمة` · `الب ن د` · `ملحق المصادر` | الحروف صح، فيه مسافات زيادة |
  | `pdftotext -raw` | حرف في كل سطر (ترتيب بصري) | سليم بس مش مفيد |
  | `mutool draw -F txt` | `ةصففح` · `ال بنندةالقق يم` | **مكرّر** |
  | `pymupdf` | نفس التكرار | **مكرّر** |
  بعد التطبيع (NFKC + شيل المسافات ومحارف التوجيه): `poppler` ناقصه `الجالون` و`الأمريكي` فقط، و`pymupdf` ناقصه `البند` و`القيمة` و`الأمريكي` و`ملحق المصادر`.
  **يعني التكرار عيب في أدوات mupdf/pymupdf مش في الـPDF**، وسكربت القياس هو اللي كان غلط. اتصلح: `scripts/pdf_text_layer.py` بيقيس بـ`poppler` كأداة مرجعية و`pymupdf` كأداة تانية جنبها، والأرقام بتطلع للاتنين.
- **جولة poppler على ويندوز (رن `50079332823`، poppler مثبّت في الوركفلو):** `baseline` و`tagged` و`pdfa2` و`tagged_pdfa2` و`no_embed_standard` كلهم **`WORDS MISSING = 2`** (كانت ٤ بـpymupdf)، و`odt_route` لسه ٤ لأنه لسه بيقيس بـpymupdf. يعني poppler بيقرا كلمتين زيادة، والاتنين الباقيين هما كلمتين الخلية الواسعة.
- **محاولة الإصلاح:** منع الالتفاف (`w:noWrap`) على عنوان العمود ما غيّرش الرقم (لسه ٢ ناقصين)، والكلمتين الناقصتين في **متن الخلية** مش في العنوان — فالخطوة اتشالت لأنها بلا دليل فايدة.
- **اللي فضل عيب حقيقي وأضيق:** خلية الجدول الواسعة (`الجالون الأمريكي`) بتستخرج مبعترة حتى في poppler (`مريك` · `ال` · `الو` · `الجنأ` · `ي`) — يعني نص الخلية دي مش بينسخ صح، والمتن بينسخ صح.
- **الحل العملي لمحمد لحد ما ده يتصلح:** الـPDF للعرض والطباعة، والنص العربي اللي عايز ينسخه ياخده من نسخة الوورد (`.docx`) أو الإكسل اللي التطبيق بيصدّرهم — الاتنين نصهم سليم.
## DF-270 [P12 · التقارير] — المنتج بينده على `soffice.COM` على ويندوز، والتحويل بيهنج لحد الـtimeout
- الموضع: `src/omni/reporting/pdf.py` (`shutil.which("soffice")`) و`src/omni/ui/shell/controller.py::pdf_export_available`.
- القياس (نفس الرن `50010839419`): مسار المحوّل اللي اتلقى هو `C:\Program Files\LibreOffice\program\soffice.COM`، وتحويلين ماتوا بـ`subprocess.TimeoutExpired: ... '--convert-to', 'pdf', ... timed out after 180 seconds` (منهم `test_rp47_a_wide_page_is_as_tall_as_the_wide_page_so_a_table_never_splits`).
- السبب: `.COM` قبل `.EXE` في `PATHEXT`، فـ`shutil.which("soffice")` بيرجّع الشيم اللي بيفتح العملية الحقيقية ويستنى عليها.
- الإصلاح المكتوب: `pdf.find_converter()` — على ويندوز بيجرّب `soffice.exe` و`libreoffice.exe` الأول، وبعده الأسماء العادية؛ و`to_pdf` والواجهة بينادوا عليه، فمكان واحد بيقرر.
- حارس: `tests/test_pdf_converter_is_the_exe_on_windows.py` — ٥ تستات (`.exe` الأول على ويندوز · الرجوع لاسم تاني لو `.exe` مش موجود · الاسم العادي على لينكس · مفيش محوّل = `None` · مكان قرار واحد في الكود). والمسارات المتأثرة محليًا: **١١٣ passed**.
- الحالة: مفتوح — 17 ديسمبر 2026. الكود والتست جاهزين، و**الدليل على ويندوز لسه مش موجود**: لازم رن جديد يقول `soffice on PATH: ...soffice.EXE` والتحويلين ما يهنجوش.

## DF-271 [الاختبارات · محلي] — «تعليق» `test_the_outlier_in_the_table_is_named_on_the_screen` — **تشخيص غلط**
- الموضع: `tests/test_ui_analysis_screen.py`.
- الادعاء الأول (١٧ ديسمبر): تشغيل `pytest tests -k "table or preview or home or grid"` «وصل للتست ده وما خلصش» بعد ١٠٠ ثانية.
- **القياس اللي فكّ الادعاء:**
  - التست لوحده (بـ`-p no:timeout` و`faulthandler.dump_traceback_later(60)`): **`1 passed in 4.90s`**.
  - الملف كله: **`6 passed in 7.31s`**.
  - التحديد الكامل: بيكمّل وبيعدّي تستات (نقط تقدم لحد ٦٠٪+ في ١٠٠ ثانية) — **بطيء مش واقف**؛ التحديد فيه أكتر من مية تست ثقيل، والـtimeout اللي حطيته كان أقصر من زمنه.
- يعني: **مفيش تعليق**. اللي حصل إن قِصر الـtimeout اتقرأ غلط كأنه تعليق.
- الحالة: مقفول كـ«مش عيب» — 17 ديسمبر 2026. الـ`skip` اللي اتحط على التست اتشال.

## DF-274 [A5 · الاستيراد والمدخلات] — جدول OOXML ابن جوه خلية بيتقرا نص في خانة واحدة، مش جدول مستقل
- الموضع: `src/omni/readers/ooxml.py` — `_word_table` (بيقرا `w:tr`/`w:tc` وبس).
- القياس (٢٠ ديسمبر ٢٠٢٦): مستند فيه جدول جوّه جدول (`tests/corpus/docx-fixtures/meezan-4col-nested.docx`) — القارئ بيرجّع **٣ جداول**، والجدول الابن بييجي **نص ملزوق في خلية واحدة** (`أب12` بدل جدول ٢×٢)، ومش بيتصدّر كجدول مستقل ولا بياخد اسمًا معرّفًا.
- الأثر على محمد: مستند فيه جدول جوه جدول بيطلع في تاب «جداول المستند» **جدول واحد + نص**، والجدول الابن مش في إكسل. مش مانع تسليم — الأب قرّر يتسجّل مفتوح.
- اللي اتعمل في نفس اليوم: الدمج الأفقي/الرأسي (`w:gridSpan`/`w:vMerge`) بقى بيتوسّع والصفوف بتتساوي على أوسع صف، والتاب بيتعمر وقت المعاينة، والتصدير لإكسل بقى بمسار واحد مع PDF (`DOC_جدول_N`).
- **التست:** `tests/test_docx_tables_display.py` (بيثبّت الحالة الحالية)
- الحالة: مفتوح — ٢٠ ديسمبر ٢٠٢٦ (الجدول الابن كجدول مستقل لسه مش متعمل)

## DF-273 [R13 · التقارير والتصدير] — نص خلايا الجدول بيتقصّ من تحت على ويندوز: ارتفاع السطر أصغر من ارتفاع سطر الخط [مانع]
- الموضع: src/omni/reporting/word.py — `_set_line_spacing` (بتحط `w:line` بـ`lineRule="exact"`)، ومقابلها حساب ارتفاع الصف في `_table_height`/`_paragraph_height`.
- القياس (17 ديسمبر 2026): خط التقرير Noto Naskh Arabic عنده `ascent 1069` و`descent 634` على `unitsPerEm 1000` — ارتفاع سطره **1.703 × الحجم**؛ على حجم 7.5 نقطة = **12.77 نقطة**. والـdocx بيحط `w:line="213"` = **10.65 نقطة**. في صورة ويندوز من رن `50126516297` (`trial-balance-page-1.png`): «الإجمالي» في صف المجموع مقطوعة من تحت، و«الصندوق» و«المخزون» لامسين الحد. على لينكس نفس المستند بيطلع سليم (الفرق في محرّك الرندر).
- الأثر على محمد: ميزان مطبوع بيوصل للعميل بكلام مقطوع في أول عمودين — يبان كأنه عطل طباعة.
- **اتصلّح** (17 ديسمبر 2026): `LINE_FACTOR` بقى مقروء من مقاييس خط التقرير المتحطوط (`_font_line_factor` في `src/omni/reporting/word.py` → `fonts.bundled_report_font()`: `ascent − descent + lineGap` ÷ `unitsPerEm` = **1.703** بدل ١.٤٢ المكتوب بإيد)، و`_line_points` بتقرّب لفوق لأقرب عشرين جزء النقطة عشان التخزين (twips) ماينزلش بالرقم تحت المطلوب. القياس: `w:line` في الـdocx بقى **12.80 نقطة** لخط 7.5 (كان **10.65**)، والمطلوب من الخط 12.7725 → الفرق اتقفل. الحارس `tests/test_report_rows_fit_the_font.py::test_every_table_line_fits_the_font_it_is_written_in` بقى تست عادي (**`1 passed`**، وكان `xfail(strict)`)، و`tests/test_reporting_export_defects.py` + `test_ui_statement_reports.py` + `test_saved_report_keeps_its_warnings.py` = **`77 passed`**.
- **دليل ويندوز بالبكسل** (رن `50133736317`، PNG بدقة 110dpi، قياس الحبر مقابل حد الخلية لكل صف):
  - قبل: كل صف `top_gap=1px` و`bottom_gap=1px` (ارتفاع الصف 17px) — الحبر لازق في الحدين.
  - بعد: `row=1 top_gap=5 bottom_gap=3` · `row=2 6/3` · `row=3 6/4` · `row=4 6/5` · `row=5 6/4` · `row=6 6/4` — **أقل فراغ 3 بكسل** (المطلوب ≥1).
  - ده بعد ما الحشوة الحقيقية اتكتبت في الجدول نفسه (`tblCellMar` عبر `_cell_margins` في `src/omni/reporting/word.py`): الحشوة القديمة (`CELL_MARGIN`) كانت بتحسب تقدير ارتفاع الصف بس ومش بتوصل للمستند — قياس رن `50132233749` طلع نفس أرقام ما قبلها بالحرف.
- الحالة: اتصلح — 17 ديسمبر 2026

## DF-272 [UI-1 · الواجهة] — الشاشة الرئيسية مش بتدخل في ارتفاع ٧٦٨: تذييل المعاينة بيتقصّ
- الموضع: `src/omni/ui/shell/home.py` (كارت المعاينة) مع `DataTable` في `src/omni/ui/components/data_table.py`.
- القياس الأول (١٧ ديسمبر، بعد إصلاح الاهتزاز): `footer.mapTo(window, bottomLeft()).y()` مقابل `window.height()` — **يفشل على ١٣٦٦×٧٦٨ و١٢٨٠×٧٢٠**، وينجح على ١٣٥٦×٨٤٧ و١٩٢٠×١٠٨٠.
- الإصلاح: محتوى `HomeScreen` جوه `QScrollArea` (`setWidgetResizable(True)`، بلا إطار، شريط أفقي ممنوع)، و`DataTable(fit_content=True)` للمعاينة بس: ارتفاع الشبكة = رأس الجدول + صفوف الصفحة، رقم ثابت من المحتوى بلا أي قياس للمساحة المتاحة — فحلقة التغذية الراجعة مستحيلة من الأصل مش مكسورة.
- القياس بعد الإصلاح (نفس الكاشف، ٦٠ عيّنة × ٥٠ مللي، بلا إدخال):
  `1366x768 · 1356x847 · 1920x1080 · 1280x720` → **صفر تغيير مقاس**، `cpu_3s` = ٠٫٠٠٦–٠٫٠٠٨ ثانية، و**٣ صفوف كاملة على الأربعة** (`view_h=105`)، والتذييل بيوصل له بالتمرير على أي ارتفاع.
- حارس: `tests/test_no_layout_oscillation.py` — ١٢ تست (٤ مقاسات × صفر اهتزاز · التذييل بيوصل له · ٣ صفوف كاملة).
- **golden اتجدد في ١٧ ديسمبر** (`tests/golden/shell/posix/home-{light,dark}.png`): الرئيسية دخلت `QScrollArea` بقرار من المنسّق لإغلاق البند ده — **مش تعديل تست عشان يعدّي**. الفرق محصور في منطقة المحتوى (x=١٢..٩٢٥، y=٣٠١..٨٦٠): كارت المعاينة كبر ومساحة الفراغ اللي تحته اختفت، ومفيش إزاحة (أفضل إزاحة dy=0 dx=0)، ومفيش تغيير في حجم الخط ولا ترتيب العناصر.
- الحالة: اتصلح — 17 ديسمبر 2026.

## DF-275 [A5 · كشف البنك] — قراءة الجدول ممكن تسيب سطر في أول صفحة من PDF

**الحالة: مفتوح.** المراجعة على الملف الحقيقي صحّحت الوصف الأول: الزوج المالي
الزائد في الصفحة الأولى مش حركة ناقصة. هو كارت ملخص الحساب فوق شبكة الحركات
(الجدول يبدأ عند y≈215 والكارت عنده y≈168–201)، وأعمدته مختلفة عن أعمدة
الحركة، وفيه عنوانان صريحان: «الرصيد الافتتاحي» و«الرصيد الختامي» مع «من
تاريخ» و«حتى تاريخ». إدخاله كحركة كان هيضاعف الأرقام. عشان نقفل العيب:
يتصنّف الكارت كدليل حدود مستقل (رصيد افتتاحي وختامي من العنوان والعمود نفسه،
مش مستنتج من الصفوف)، ويتقفل بحدّين مطابقين لأول وآخر حركة بالترتيب الزمني،
مع تست سالب يثبت إن أي سطر مالي بره الشبكة **مش مصنّف** مابيتسقطش في صمت.
- **التست:** `tests/test_pdf_excel_keeps_pages_apart.py::test_first_page_pdf_review_retains_the_financial_line_outside_the_grid` — PDF اصطناعي فيه سطر مالي تحت حدّ الجدول، واختبار `xfail(strict=True)` بيثبت إن السطر غير المصنّف لسه بيتفقد بدل ما يتخمّن. الحارس ده fail-closed ويفضل بعد قفل البند.

## DF-279 [UI-6 · الواجهة] — `nan` بايثون الخام على الشاشة: «أقوى ارتباط: مدين مع دائن = nan+»
- الموضع: `src/omni/ui/shell/analysis.py` `_correlate`
- القياس: صورة بعد استيراد دفتر أستاذ (تاريخ · بيان · مدين · دائن، صفّان) — أول سطر في «تعريف الأعمدة»: «أقوى ارتباط: مدين مع دائن = nan+».
- السبب: `pl.corr` بيرجّع **NaN** (مش None) لما التباين صفر أو الصفوف قليلة، و`abs(nan) > x` دايمًا False، فالشرط `if value is None: continue` مامسكش الحالة، و`best` أخد NaN، و`f"{nan:+.2f}"` طلع «nan+».
- الإصلاح: `not math.isfinite(float(value))` → `continue`، فالحالة بترجع للجملة العربية الموجودة («الارتباط يحتاج عمودين رقميين بقيم كافية»).
- **التست:** `tests/test_no_raw_nan_reaches_the_screen.py` — عمود ثابت مابيطبعش `nan|inf|None`، وعمود بارتباط حقيقي بيطبع رقم منسّق (`+1.00`). ٢ passed. **الضابط السالب:** قبل الإصلاح العمود الثابت كان بيرجّع `nan+` فالتست بيسقط.
- **الباقي (مش في البند ده):** حارس شامل لكل رسائل الكتالوج (مفيش `nan`/`inf`/`None`/`-` ولا كود لاتيني جوه الجملة) داخل مع حزمة «زرار ساكت/جدول فاضي/نص مقطوع» في 0.1.38.
- الحالة: **اتصلح — ٢٥ ديسمبر ٢٠٢٦**

## DF-278 [UI-5 · الواجهة] — الشريط بيقول «عمودين» لجدول عمود واحد؟ سؤال مفتوح بلا إعادة إنتاج
- **السؤال (من الوالد، ٢٥ ديسمبر ٢٠٢٦):** في صورة بعد فشل تحميل، الجدول كان فيه عمود واحد (`a`) والصف فيه ١ و١، والشريط بيقول «صنف واحد · عمودين» — يعني فشل التحميل سايب صف أو عمود وهمي؟
- **القياس (نفس اليوم، نفس السكربت):** جدول بعمود واحد (`{"a": [1.0]}`) → الشريط **«صف واحد • عمود واحد»**، وقبل أي تحميل وبعد فشل تحميل `.heic` **نفس الرقم**. وجدول بعمودين (`finding` · `amount`) → **«صف واحد • عمودين»**. يعني العدد بيتبع الموديل فعلًا في الحالتين.
- **اللي لسه مش معروف:** ليه الصورة الأولى طلعت «عمودين» لجدول عمود واحد. مش قادر أعيد إنتاجها بالسكربت الحالي (فرق محتمل: النافذة اتجابت قبل `processEvents`). **السؤال مفتوح** لحد ما تتكرر بصورة من عند محمد أو بسكربت يطلع نفس الرقم.
- **التست:** `tests/test_error_details_are_copiable.py::test_a_failed_load_does_not_add_a_row_or_a_column` — بيقارن نص الشريط قبل التحميل الفاشل وبعده وبيشترط إنه ما يتغيّرش، وإن كلمة «عمود» تكون فيه.
- **إعادة إنتاج على 0.1.53 (٢٩ ديسمبر ٢٠٢٦) — ما اتعملتش، والقياس:** سيناريوهين على نافذة حقيقية:
  (١) ملف بعمودين ناجح (`two.csv` → «صف واحد · عمودين»، الموديل ٢ عمود) بعده ملف بعمود واحد ناجح
  (`one.csv` → «صف واحد · عمود واحد»، الموديل ١) بعده ملف تالف (`bad.csv`) → الشريط فضل
  «صف واحد · عمود واحد» والموديل ١ — مطابق. (٢) ملف بعمودين ناجح بعده `.heic` فاشل من زرار
  «افتح ملف» → الشريط «صف واحد · عمودين» والموديل ٢ — مطابق كمان.
  يعني **الشريط بيتبع الموديل في المسارين**، والفرضية اللي كانت مكتوبة (مسار الفشل مابيلمسش
  الشريط) ماسمكتش: `load_path` الفاشل مابيبدّلش الموديل أصلًا، فالاتنين بيفضلوا على الملف القديم.
- **اللي لسه مطلوب:** الصورة الأصلية من محمد (أو خطواتها). الفرق اللي في الصورة (جدول عمود
  واحد وشريط «عمودين») مش بيتولّد بالكود الحالي، فإما إنه من نسخة أقدم، أو إن الصورة اتاخدت
  في نص التحميل قبل ما الموديل يتبدّل.
- الحالة: مفتوح — محتاج إعادة إنتاج (مسجّل ٢٥ ديسمبر ٢٠٢٦ · أعيد الفحص ٢٩ ديسمبر ٢٠٢٦ على 0.1.53)

## DF-277 [SEC-2 · التشفير على القرص] — «المشروع ده مش مشفّر» سطر بلا مخرج: مفيش خطوة في الشاشة تحمي مفتاح المشروع بعبارة
- الموضع: `src/omni/ui/window.py:306-309` (شريط الحالة `protection_label`) · `src/omni/ui/shell/protection.py` (`protection_headline_for`).
- اللي بيحصل: مشروع مشفّر على جهاز مفيهوش DPAPI بياخد مفتاحه ملفوف `plain-v1` (base64) في بروفايل المستخدم، والسطر في شريط الحالة بيقول الحقيقة: «المشروع ده مش مشفّر: مفتاحه في بروفايل المستخدم من غير حماية من نظام التشغيل» — **ومفيش زرار ولا خطوة جنبه** تحمي المفتاح بعبارة. الطريق الموجود للـ*مخزن* بس (`omni store put --encrypt --passphrase-stdin`)، مش للمشروع.
- القياس (٢٥ ديسمبر ٢٠٢٦، قياس محلي — التستات المذكورة في الشجرة): مشروع مشفّر جديد على بروفايل مؤقت → البيان `"key_protection": "plain-v1"`، و`protection_headline_for` بيرجّع نفس الجملة؛ و`grep -rni passphrase src/omni/ui` = **صفر نتيجة**.
- ليه ده عيب مش تحسين: التحذير بيقول للمستخدم إن مشروعه مش محمي ومايديهوش يعمل حاجة — تحذير بلا مخرج هو نفس نمط «الزرار الساكت» بالعكس. (DF-07 اتقفل على إن الكود والتسمية بيقولوا الحقيقة؛ البند ده هو الخطوة اللي تنقّل المستخدم من الحقيقة لاختيار.)
- اللي «متحل» معناها: خطوة في الشاشة تحمي مفتاح المشروع بعبارة المستخدم — `EncryptionKey.from_passphrase` موجودة (`storage/crypto.py:82`) والملح في `<root>/kdf.json` زي مسار المخزن — والسطر يتغيّر لـ«المفتاح محمي بعبارة» بعدها، ومفتاح الاسترجاع المطبوع يفضل الطريق الراجع.
- الحالة: **اتصلح — ٢٥ ديسمبر ٢٠٢٦.** الخطوة بقت موجودة في الاتنين:
  - **في المكتبة/الـCLI:** `Project.protect_key_with_passphrase(passphrase)` بيلفّ مفتاح المشروع بمفتاح مشتق بـscrypt (`EncryptionKey.from_passphrase`) ويكتب المدخل في البروفايل بـ`scheme: passphrase-v1`، والملح في `<root>/kdf.json` زي مسار المخزن، والبيان بيتحدّث (`key_protection`). و`Project.open(root, passphrase=...)` بيفتح، و`open` من غير عبارة بيرفض بـ`OMNI-STORE-078`، والعبارة الغلط بـ`OMNI-STORE-080`، ومشروع مش مشفّر بـ`OMNI-STORE-081` (مفيش مفتاح يتلفّ).
  - **في الشاشة:** جنب سطر التحذير زرار «احمي بعبارة» (`objectName=protectWithPassphrase`)، بيظهر بس لما يكون فيه مفتاح فعلاً ومش ملفوف بعبارة (`protection.passphrase_offer_for`)، وبيسأل العبارة ثم بيحدّث السطر ويشيل نفسه. السطر بعدها: «المفتاح محمي بعبارة: من غير العبارة مفيش حد يقرا الداتا».
  - **القياس بالصورة (١٣٦٦×٧٦٨):** `/downloads/df277-before.png` (السطر + الزرار) و`/downloads/df277-after.png` (السطر الجديد وبلا زرار)، والاتنين اتفتّشوا بالعين.
  - **التستات:** `tests/test_df_277_protect_with_a_passphrase.py` (٥: الضابط قبل/بعد على القرص والسطر · الفتح بالعبارة والرفض للغلط · المفتاح الخام مش مكتوب في أي ملف · مشروع مش مشفّر بيرفض · عبارة قصيرة بترفض) و`tests/test_df_277_screen_offers_the_step.py` (٣: الزرار بيظهر وبيغيّر السطر · مشروع مش مشفّر بلا زرار · ملف عادي بلا زرار) → **8 passed**، ومع ملفات الحماية والواجهة **33 passed**.
  - **درس اتاخد في نفس الشغل:** `deleteLater()` لوحده ساب الزرار ظاهر في صورة «بعد» — اتصلح بـ`hide` + `setParent(None)` قبل الحذف، والتست بيسأل `findChild` إن الزرار مش موجود أصلًا.

---

## DF-276 [A5 · كشف البنك] — صف على الحد بين الصفحات وصل من غير تاريخ حركة

**الحالة: اتصلح — 23 ديسمبر 2026.** السبب المقاس: `_join_characters` في
`src/omni/pdf/reading.py` كان بيوصل الحروف بالمسافة الأفقية وحدها. رقم صفحة
التذييل في الصفحة العاشرة يقع أفقيًا جنب آخر حرف في تاريخ الحركة (x=560.95
مقابل 563.95، فرق 0.0 بعد التجميع)، فالحروف اتلحمت في كلمة واحدة صندوقها
اتوسّع من y784–792 إلى y835. مركز الكلمة بقى بره الشبكة، وخلية التاريخ فضلت
فاضية والرصيد اتكسر عند الحد. الإصلاح: شرط تقاطع رأسي (`_LINE_OVERLAP_SHARE`)
قبل الوصل، فالحروف اللي على خط أساس مختلف مابتدخلش نفس الكلمة. مفيش تخمين
تاريخ ومفيش استعارة من عمود تاريخ القيمة.
- **التست:** `tests/test_pdf_excel_keeps_pages_apart.py::test_page_footer_cannot_be_joined_into_the_last_transaction_date` — 11 صفحة اصطناعية، رقم الصفحة ملزوق أفقيًا في تاريخ الصفحة العاشرة. أحمر قبل الإصلاح (10 صفوف بدل 11، تاريخ ناقص، كسر واحد) وأخضر بعده (`unreadable == 0`, `balance_breaks == 0`).
- **القياس على الملف الحقيقي (نفس الكوميت):** قبل الإصلاح 274 حركة مقروءة وصف واحد بلا تاريخ وكسر واحد؛ بعده **275 حركة، صفر غير مقروء، صفر كسر، صفر ملاحظات**، و11 جدول على 11 صفحة. الأرقام من عدّ التست، مش من العين.
- **الشكل التاني (تاريخ مرسوم بره الخلية المخططة):** اتغطى — `tests/test_pdf_excel_keeps_pages_apart.py::test_a_date_printed_beside_the_row_is_read_from_its_row_band` بيقرا التاريخ من شريط الصف نفسه، ويثبت إن الصف بيفضل متعلَّم للمراجعة، وإن من غير دليل الشريط بيفضل غير مقروء (fail-closed) بدل ما يتخمّن.

## DF-310 [VIZ · منتج] — سؤال: فيه فايدة حقيقية من هيستوجرام هيكس في ملفات محمد؟
- الحالة: مفتوح — سؤال للمالك، **مش منفّذ** ومش داخل في ترتيب التنفيذ لحد ما يتقرر.
- **السؤال:** ملفات محمد كشوف بنك وموازين ومصاريف. الهيكس بيفيد لما يكون فيه
  متغيرين متصلين بكثافة عالية (مبلغ × تاريخ، سعر × كمية). الهيستوجرام المستطيل
  اللي على الشاشة النهاردة بيعمل نفس الشغل في معظم الحالات، والهيكس بيكسب لما
  توزيع النقط يبقى هو اللي بيتقرا مش تجميع الصفوف.
- **اللي اتعمل:** `bin2d(grid="hex")` بقى سداسيات منتظمة ومحروس (`DF-39`،
  ٣٠ ديسمبر ٢٠٢٦)، فلو القرار «أيوه» الشغل المتبقي هو شاشة/زر واختيار نوع
  الشبكة، مش رياضة.
- **اللي بيتوقف عليه:** قرار المستخدم. لو «أيوه» يتحوّل بند منتج بترتيبه؛ لو «لأ»
  يتقفل بسبب مكتوب.

## DF-311 [التقارير · PDF] — الرحلة ذهاب وعودة على تقرير PDF بتفقد الجدول، والنص العربي سليم
- الحالة: اتصلح — ٣٠ ديسمبر ٢٠٢٦ (0.1.56): التلات أسباب اتصلحوا والرحلة ذهاب وعودة بترجّع الجدول.
- **الموضع:** `src/omni/extract/tables.py` (`_axis_rules` · `grid_from_rules`) · `src/omni/reporting/pdf.py` (`to_pdf`) · الحارس `tests/test_reporting_export.py::test_the_exported_pdf_reads_back_with_its_arabic`.
- **العرض بالدقة:** التقرير المصدَّر **نصه العربي مقروء** — `pdffonts`: `NotoNaskhArabic-Regular/Bold` و`DejaVuSans` متحطوطين و`uni=yes` · `pymupdf` بيقرا **٣١٥ حرف منهم عربي** · `pdftotext` بيقرا **٣٧٩ حرف منهم عربي**. اللي بيضيع هو **بنية الجدول**: `extract_document(path, ExtractOptions(ocr=False))` بيرجع **٠ جدول و١ حقل**. يعني الرحلة ذهاب وعودة بتفقد الجدول، مش النص، والـPDF مش تالف.
- **السبب الجذري (اتقاس):** الصفحة فيها **١٢ رسم** (٩ أفقي + ٣ رأسي) من `page.get_drawings()`. `_axis_rules` بيقبل منهم **٣ رأسي (51.3 · 252.2 · 533.2) و٢ أفقي بس (143.8 · 230.0)** — يعني **٧ من ٩ خطوط أفقية بتتشال** بشرط طول الخط (`min_horizontal_span`). النتيجة `grid_from_rules` بيرجّع **صف واحد × عمودين** بدل ٤×٢، والخلايا بتطلع مقلوبة (`ةميقلا` بدل `القيمة`) لأن النص اتلم على سطر واحد. الفاصل بين الصفوف مرسوم **قطعة لكل خانة**، وكل قطعة أقصر من الشرط، فبتتشال.
- **الإصلاح المقترح (سطر مش شغل):** دمج المقاطع المتوازية على نفس الـy (والـx للرأسي) **قبل** شرط الطول، عشان الفاصل المرسوم خانة خانة يتقري فاصل واحد. القياس المطلوب بعده: نفس التقرير لازم يرجّع ٤ صفوف × ٢ عمود.
- **التغطية:** التست عليه `skipif(shutil.which("soffice") is None)`، ورنر البناء في الـCI مفيهوش LibreOffice فبيتخطى هناك. **بس فيه تغطية موجودة:** جوب `reporting-libreoffice` في `.github/workflows/soak-windows.yml` بينزّل LibreOffice وبينده **`tests/test_reporting_export.py`** (السطر ١٢١)، وبيسقّط الجوب لو فيه سكيب محوّل أو كود فشل. الجوب ده على `cron: "0 4 * * 1"` — **أول رن ليه الاثنين ٤ يناير ٢٠٢٧ ٠٤:٠٠ UTC (٠٦:٠٠ القاهرة)**، ولسه ما اشتغلش. يعني العيب **هيظهر هناك في أول رن**، ومش «بيتخطى للأبد».
- **الأثر على محمد:** التقرير اللي بيبعته للعميل هو نفسه اللي البرنامج مش قادر يقرا جدوله تاني — «صدّر وبعدين استورد» مكسور على التقارير، مش على الكشوف.

## DF-312 [VIZ · تغطية] — تغطية الاختزال على الرسومات الكبيرة ناقصة في أربع حتت
- الحالة: مفتوح — ٣٠ ديسمبر ٢٠٢٦ (اتفصل من DF-14 لما اتقفل بمقاس)
- **اللي مقاس:** الاختزال نفسه شغّال — مليون صف على سكاتر رجّع ١٩٬٢٠٠ علامة وإشعار «اختزال BIN: 1,000,000 ← 19,200 نقطة».
- **اللي مش متغطي:** (١) **ويندوز** — مفيش قياس للاختزال هناك. (٢) **كارت المصمم ولوحة الداشبورد** بيوصلوا `render()` كمان، ومفيش تست بيدفع جدول كبير من خلالهم. (٣) **سكاتر على محور نصي/فئوي مش بيتختزل** أصلًا. (٤) **الذاكرة** — القمة محكومة بالجدول المحمّل، وتست العشرة ملايين بيتخطى على مكنة صغيرة (٨٠٠ ميجا متاحة مقابل ٨٦٦ مطلوبة).
- **الأثر:** رسمة كبيرة من كارت المصمم أو على ويندوز ممكن تبطّأ أو تفشل من غير ما حد يقيسها.
- **مش مسجّل كعيب في المنتج** — ده بند تغطية، وترتيبه بعد العيوب.
- **الحارس الموجود:** `tests/test_viz_large_render.py` (اللي فيه تست العشرة ملايين اللي بيتخطى على مكنة صغيرة)، ومعه `tests/test_viz_aggregation_integrity.py` و`tests/test_viz_aggregation_notice.py` للاختزال والإشعار.

## DF-313 — البوابة اللي بتفحص الـlint مش بوابة في وركفلو التسليم، وفيه ٢٤٧ ملاحظة على الشجرة
- القرار (١ يناير ٢٠٢٧، المالك): **الـruff يفضل أداة مطوّر، مش بوابة في وركفلو التسليم.** الـ٢٥٣ ملاحظة تتنضف تدريجيًا مع البنود اللي بتلمس نفس الملفات، مش في دفعة واحدة. يعني البند مقفول بقرار مكتوب، مش بإن الـ٢٥٣ ملاحظة اتصفّروا — واللي بيتبني في التسليم هو `pytest` + البوّابة (`scripts/preflight_release.py`) + حرايس الوركفلو.
- الحالة: مرفوض بقراري — ١ يناير ٢٠٢٧. الـruff يفضل أداة مطوّر مش بوابة، والـ٢٥٣ ملاحظة تتنضف تدريجيًا مع البنود اللي بتلمس نفس الملفات، مش في دفعة واحدة.

`windows.yml` (وركفلو تالت، manual، اتقفل ٣٠ ديسمبر) كان بيشغّل
`python -m ruff check src tests scripts` **كبوابة بكود خروج**. وركفلو التسليم
`public-build.yml` (اسمه `public-windows-build`، وهو اللي أنتج 0.1.56 في الرن
`52698689604`) **مابيشغّلش ruff كبوابة خالص**: الاسم بيظهر جوّه خطوة قياس أرقام
`docs/START-HERE.md` بس، والفحص الوحيد هناك إن رقم `formatted_files` ميبقاش صفر
(DF-309). كومنت جوب النشر نفسه بيقول إنه «مش بيشغّل pytest ولا ruff ولا
`omni --version`». يعني الشجرة اللي بتتسلّم مابتمرّش على الـlint أصلًا.

**المقاس** (نفس الأمر، نفس الشجرة، ٣٠ ديسمبر ٢٠٢٦): `Found 247 errors`
(`76 fixable with --fix`) — **199 في `tests/`** · **31 في `src/`** ·
**17 في `scripts/`**. الأنواع: `PLC0415` 48 · `E501` 33 · `F401` 30 ·
`RUF100` 25 · `ARG001` 24 · `ANN001` 23 · `ARG005` 18 · `I001` 12 · `T201` 10 ·
`PT018` 10 · `PLR2004` 9 · `D103` 7. ونفس الرقم ٢٤٧ طلع من الرن `52779126953`
على `windows-2022`، فمش فرق مكنة.

**القرار المعلّق:** إما الـruff يبقى بوابة في `public-build.yml` وتتصفّى الـ٢٤٧
(٧٦ أوتوماتيك و١٧١ بإيد)، وإما يتشال من أي وركفلو ويبقى أداة مطوّر بس. القرار ده
بيغيّر معنى «الرن أخضر» في التسليم، فمش بيتاخد في نفس رن إصلاح.

## DF-319 — بوابة الأنواع (mypy) أحمق من البازلاين بـ3 ملفات: ٤٧ خطأ في ١٩ ملف والبازلاين ٤٤ في ١٦
- الموضع: `scripts/check_mypy_baseline.py` مقابل `docs/mypy-baseline.json` (البازلاين المحفوظ)، والزيادة في `src/omni/ui/shell/controller.py` (3) و`home.py` (2) و`notifications.py` (1).
- القياس (٢ يناير ٢٠٢٧، على `5b2ecab`): `check_mypy_baseline.py` بيرجع 1 بـ`mypy debt: 47 error(s) in 19 file(s); baseline 44 in 16`. التلات ملفات دي آخر تعديل فيهم كان في **0.1.45** (`8fef14b`)، يعني الدين مش من دورة 0.1.57.
- الأثر على محمد: مفيش — الـmypy مش على مسار التسليم (لا `preflight_release.py` ولا السويت على ويندوز بيشغّلوه)، والمثبت بيتبني عادي. الأثر على الفريق إن `ci.yml` أحمر بسببه من ١٩ ديسمبر، فأي فشل جديد بيغرق في الأحمر القديم.
- تست: `tests/test_the_type_gate_matches_its_baseline.py::test_the_type_gate_passes_against_its_recorded_baseline` — **xfail**، وبيسقط لأن `check_mypy_baseline.py` بيرجع 1 (47 مقابل 44).
- الحالة: مفتوح — ٢ يناير ٢٠٢٧ · **مش مجدول:** تنظيف ٣ أخطاء في شاشات الشل شغل مستقل، والقرار إنه يتعمل في دورة لوحده.

## DF-318 — لقطات الشل على لينكس (posix) مالهاش مرجع لـhigh_contrast، والمراجع القديمة ماتطابقش رندر الصندوق
- الموضع: `tests/golden/shell/posix/` · `tests/test_ui_shell_golden.py` · `scripts/capture_shell.py` (`THEMES` بقت تلاتة).
- القياس (١ يناير ٢٠٢٧): المجلد فيه أربع صور (`home-light` · `home-dark` · `dashboard-light` · `dashboard-dark`) ومفيش `*-high_contrast.png`، والاختبار بيلف على التلات ثيمات فبيسقط على لينكس بـ«no golden for high_contrast». والمراجع الأربع القديمة نفسها مابقتش تطابق الرندر الحالي على الصندوق: متوسط فرق **٦٫٢١** للفاتح و**٤٫٩٨** للغامق، وأقوى ٤٢٬٢٤٦ و٣١٬٤٠٨ بكسل متغيّر، وbbox بيغطي الشاشة كلها (13,39)-(1306,859) — بينما **الخلفيات متطابقة بالبكسل** في نفس المواضع. يعني الفرق رَسترة/تخطيط مش تغيير ألوان ولا تصميم، ومش من تغيير عنوان اللافتة (ده لون ليبل واحد، وفرقه على ويندوز ٣٢٦ بكسل في bbox واحد).
- الأثر على محمد: مفيش — التسليم ويندوز، و`ci.yml` (فرع أوبونتو) ماشتغلش من ١٩ ديسمبر وآخر رناته حمرا أصلًا.
- تست: `tests/test_the_posix_shell_reference_covers_every_theme.py::test_every_theme_has_a_posix_home_and_dashboard_reference` — **xfail**، وبيسقط (يعني الـxfail بيتحقق) لأن `home-high_contrast.png` و`dashboard-high_contrast.png` مش موجودين.
- الحالة: مفتوح — ١ يناير ٢٠٢٧ · **قرار:** ممنوع تجديد مراجع posix أو مسحها في الدورة دي؛ البند يتقفل بعد الإصدار، والحل الصح إن المرجع يتولّد على رنر لينكس زي ما لقطات win32 اتولّدت على `windows-2022`.

## DF-317 — سويت كلها خضرا كانت بترجع بكود خروج غير صفر، فالبناء يرفض المثبت
- الموضع: `src/omni/security/crashdump.py` — `install()` بيفتح `faulthandler.log` ويسيب المقبض للعملية كلها.
- القياس (١ يناير ٢٠٢٧): الرن الخامس على 0.1.57 (`53185293431`): `8751 passed, 85 skipped, 3 xfailed in 6288.89s`، **صفر سطر `FAILED`**، والخطوة رجعت `the suite failed on the build machine` — كود خروج غير صفر. السبب: بايثون بيعتبر المقبض ملفًا اتفتح ومااتقفلش فيرمي `ResourceWarning` وقت الإغلاق، و`filterwarnings = error` في `pyproject.toml` بيحوّل التحذير ده لخطأ في الجلسة **بعد** ما سطر الملخص بيتطبع. محليًا: `tests/test_crash_dump.py` كان **6 passed وكود الخروج ١**.
- الإصلاح (١ يناير ٢٠٢٧): المقبض بيتسجّل لـ`atexit` (`atexit.register(_close_at_exit, handle)`) — بيتقفل عند خروج العملية، **بعد** الانهيار مش قبله، فالانهيار لسه بيتكتب في الملف.
- القياس بعد الإصلاح: `tests/test_crash_dump.py` **8 passed وكود الخروج ٠**. وعلى ويندوز: رن `53201505868` (8752 passed، صفر فشل) ورن `53216954743` (8753 passed، صفر فشل) — الاتنين عدّوا الخطوة.
- الضابط السلبي: قفل المقبض بدري (سطر `_close_at_exit(handle)` بعد التفعيل على طول) → تست الانهيار الحقيقي بيسقط بـ«the crash log is empty — the handle was closed before the crash»، وباقي السبعة بيعدّوا.
- تست: `tests/test_crash_dump.py::test_the_fault_handler_file_is_closed_when_the_process_ends` (التسجيل) و`::test_a_hard_crash_still_writes_its_trace_after_the_handle_is_closed_at_exit` (طفل بينهار بـ`faulthandler._sigsegv` والملف لازم يبقى فيه تتبّع).
- الحالة: اتصلح — ١ يناير ٢٠٢٧

## DF-316 [C7 · الاستيراد والمدخلات] — اسم الجدول بيفضل من الملف اللي قبله
- الموضع: `src/omni/ui/shell/import_screen.py` — `set_preview`: `if not self.name_field.text().strip():`
- القياس (١ يناير ٢٠٢٧): في صورة `/downloads/df144-encoding-chooser.png` المسار `df144_cp1256.csv` وخانة اسم الجدول فيها `df144_book` — اسم ملف xlsx اتفتح قبل كده في نفس الشاشة. الحقل بيتعمر بس لما يكون فاضي، فاختيار ملف تاني بيسيب اسم الأول.
- الأثر على محمد: يفتح ملفين ورا بعض، والجدول اللي هيتعمل في البرنامج بيتسمى باسم الملف القديم — وده اسم بيبان في الشاشة والتقارير بعد كده.
- الإصلاح (1 يناير 2027): الاسم بقى تابع للملف. `set_preview` بيقارن مسار الملف اللي الاسم اتكتب منه (`_name_source`) بالمسار الحالي، ولو اتغيّر بيكتب اسم الملف الجديد. والاسم اللي المستخدم بيكتبه بإيده بيتسجّل من `textEdited` (اللي بيطلع من الكتابة بس، مش من `setText`) فبيفضل على **نفس** الملف حتى لو المعاينة اتعادت (تغيير ترميز، اختيار ورقة).
- القياس بعد الإصلاح: ملفين ورا بعض في شاشة واحدة → `df144_book` وبعده `df144_cp1256` (كان الاسم بيفضل `df144_book`). واسم مكتوب بالإيد `مصنف_اليد` على نفس الملف فضل زي ما هو بعد إعادة معاينة.
- الضابط السلبي: رجّع الشرط القديم (`if not text().strip()`) → تست «ملفين ورا بعض» بيسقط (`1 failed, 1 passed`).
- تست: `tests/test_the_table_name_follows_the_file.py` (تستين).
- الحالة: اتصلح — 1 يناير 2027

## DF-315 — السجل فيه صفوف «خلص» ودليلها مش مقاس: محتاج جرد على الـ370 صف
- الموضع: `docs/register/OMNI-PROMPTS-REGISTER-370-items.md` — عمود الحالة على الـ370 صف
- القياس: قاعدة المنسّق (٣١ ديسمبر ٢٠٢٦): «أي صف في السجل مالوش دليل مقاس يبقى جزئي أو غير متحقق، ومينفعش يبقى خلص عشان الكود موجود». أول تطبيق للقاعدة كان DF-183: من ١١ صف اتقال إنهم «خلص» طلع واحد دليله ناقص (P19-13)، وواحد مفيش له دليل مقاس أصلًا (P17-13 بقى جزئي)، وواحد مش متحقق (P21-20)، وواحد اتعدّل في العمل (P21-10).
- الأثر على محمد: رقم «خلص» في السجل بيطمن على شغل ممكن يكون نصّه.
- الحالة: مفتوح — ٣١ ديسمبر ٢٠٢٦ · **مش مجدول بعد:** الجرد على 370 صف شغل كبير، وبيتقدّم صف-صف مع كل بند بيتقفل (DF-183 فتح الطريق).

## DF-314 — البنشمارك مش قادر يقيس على ويندوز: قياس الذاكرة POSIX، ورسالة القتل بتلبّس
- الحالة: مفتوح — ٣٠ ديسمبر ٢٠٢٦

أول رن للبنشمارك على `windows-2022` (`52820173904`، ٣٥ دقيقة و٢٥ ثانية، success) طلع
**صفر عملية مقاسة من ١٣**:

| العملية | النتيجة | السبب |
| --- | --- | --- |
| `preview` · `open_store` | unavailable | `RuntimeError: قياس الذاكرة مش مدعوم على ويندوز (resource مش موجود)` |
| `open_csv` · `open_csv_store` | killed | «resident set passed 1600 MB after 900.1s» — والـ900 ثانية هي **حد الوقت**، مش الذاكرة |
| `open_parquet` وباقي العمليات | killed | ~1750 MB بعد ٢٫٦ ثانية |
| `open_store` كمان | unavailable | `Catalog Error: Table with name trial_balance does not exist` — لأن اللي بيبني الـstore اتقتل |

**السبب الحقيقي:** `peak_rss_mb()` بيقرا `resource.getrusage` وهو POSIX، و`resource` مش موجود
على ويندوز، فالدالة بترمي استثناء. و`_measure` كانت بتكتب نفس الجملة سواء القتل حصل بسبب
الذاكرة أو بسبب الوقت، فالرسالة كانت بتقول «الذاكرة عدّت» عن رن وقف على الساعة.

**اللي اتعمل (٣٠ ديسمبر ٢٠٢٦):** `_peak_rss_mb_windows()` بياخد
`PROCESS_MEMORY_COUNTERS.PeakWorkingSetSize` من `psapi.GetProcessMemoryInfo` عبر ctypes،
و`peak_rss_mb()` بينده عليه لما `resource` مش موجود. ورسالة القتل بقت بتفرّق: «resident set
passed …» للذاكرة، و«the clock passed …s (peak resident set …)» للوقت.

**اللي مش متحقّق:** فرع ويندوز نفسه **مش مقاس** لحد ما رن على `windows-2022` يطلّع رقم من
`_peak_rss_mb_windows`. الملفات المجاورة عدّت على لينكس (`10 passed`)، و`peak_rss_mb` على لينكس
لسه بترجّع رقم (16.7 MB في عملية صغيرة).
- **الرن التاني `52827540214` (٣٥ دقيقة و١٨ ثانية، success):** رسالة القتل اتصلحت — بقت
  بتقول «the clock passed 900s (peak resident set 671.9 MB)» بدل ما تدّعي إن الذاكرة عدّت.
  لكن فرع ويندوز **سقط**: `RuntimeError: GetProcessMemoryInfo failed: 6` (ERROR_INVALID_HANDLE)
  لأن `GetCurrentProcess()` رجّع `int` ٣٢ بت فقصّ الهاندل. **اتصلح في نفس اليوم (`9dd37b0`):**
  أعلنت `restype = wintypes.HANDLE` و`argtypes` للدالتين. لسه محتاج رن يثبته.
- **والأهم من الاتنين:** الأرقام نفسها لسه مش موجودة، والسبب مش الهارنس دلوقتي:
  `open_csv` و`open_csv_store` **وقفوا على الساعة عند ٩٠٠ ثانية** (ذروة ٦٧٢ و٦٤٥ ميجا — يعني
  الذاكرة مش المشكلة)، و`open_parquet` و`first_paint` و`scroll_seq` و`scroll_random` و`filter`
  و`sort` و`aggregate` و`export_xlsx` **اتقتلوا عند ١٧٤٣–١٧٨٧ ميجا بعد ٢٫٦ ثانية** على السقف
  ١٦٠٠. يعني العمليات دي بتطلب أكتر من ١٫٦ جيجا في أول ثانيتين — وده بالظبط السقف اللي
  البنشمارك بيقيس عليه لجهاز ٢ جيجا. **قرار مطلوب:** السقف ده سقف منتج مش سقف قياس، فإما
  يُرفع على المكنة المرجعية وتتسجّل الأرقام مع الذاكرة المقاسة، وإما الـ٨ عمليات دي تتسجّل
  كـ«بتعدّي السقف» وهي بند أداء قائم (DF-90 … DF-99) مش رقم أداء.
- **تصحيح من محمد (٣٠ ديسمبر ٢٠٢٦): لابتوبه ٨ جيجا، مش ٢ جيجا** (مسجّل من فويس نوت عنده
  ٧ ديسمبر). يعني الـ١٦٠٠ ميجا **سقف تحفّظ**، مش شرط جهازه، وعملية ذروتها ١٧٠٠–١٨٠٠ ميجا
  **مش «مش هتشتغل عنده»**. القرار: القياس يقيس، والحدود تتحسب في التقرير مش في الهارنس.
  الوركفلو بقى بياخد `rss_limit_mb` (افتراضي **٣٢٠٠**) و`op_timeout_s` (افتراضي **٢٤٠٠**، لأن
  فتح ١٠ مليون صف CSV على ويندوز عدّى ٩٠٠ ثانية)، و`--json-out` باسم الرن، وكل نتيجة بتحمل
  `peak_rss_mb` جنب الثواني. مهلة الجوب ٣٠٠ دقيقة.
- **التحقق النهائي (٣١ ديسمبر ٢٠٢٦):** فرع ويندوز اشتغل في **٧ رنات** (`52836071226` ·
  `52852979292` · `52866589001` · `52876861527` · `52877521941` · `52880572459` · `52880585259`)،
  وكلها طلّعت `peak_rss_mb` لكل عملية بدل الاستثناء. **اللي لسه ناقص:** `open_store` مفيش له رقم
  في أي رن — بيقرا store بيبنيه `open_csv_store` في عملية منفصلة، والملف مش موجود في مكانه.
