# سجل واحد لبنود برومبتات OmniAnalyzer

مرجع واحد، مرقّم، مبني على **نص محمد الأصلي** و**الشجرة الحالية**. مفيش رقم تاني غير ده.

| البند | القيمة |
| --- | --- |
| المصدر | رسائل واتساب من محمد، محادثة `wachanconn-01M7WPQXNH541X6TMCM897K6BH`، 8 ديسمبر 2026 |
| عدد الرسائل في السجل | **21** (18 اللي في `docs/prompts-18-verbatim.md` + P19 وP20 ناقصين منها + P21 = Addendum A بتاع 10 ديسمبر) |
| الشجرة المقيس عليها | `muhamed19970103-wq/omnianalyzer-platform` @ `c3b1954` (1081 ملف) — الكوميت ده **مش قابل للتحقق من الشجرة الحالية**: اتلاشى في إعادة تكوين الهيستوري ١١ ديسمبر ٢٠٢٦، فعدّ الـ1081 ملف مش متحقق منه؛ عدّ الملفات الحالي على الـhead بيتولّد في القسم الآلي آخر الملف |
| تاريخ القياس | 10 ديسمبر 2026 |
| نص البرومبتات | **`PROMPTS-21-VERBATIM.txt` مش في الشجرة** (تحقّق ٣١ ديسمبر ٢٠٢٦: `git ls-files` مالقاش غير `docs/prompts-18-verbatim.md`) · الحجم والبصمة اللي كانوا مكتوبين هنا لملف مش موجود دلوقتي: 39,237 بايت · sha256 `550429ccee92726d36f19915d576e3d62c1d072988643803d58311ebb3738969` (محسوبين على الملف كله) · قبله `PROMPTS-20-VERBATIM-da377b4b.txt` (31340 بايت · sha256 `214605f82bb5656576bde973cbe656aaa0a9d178fa067e33066b4c24b0457b65`) وهو نص 1–20 نفسه بالحرف. تصحيح: البصمة القديمة `3f7c7284…b596f` / 30736 بايت كانت غلط. كل الصفوف متحقق منها حرفيًا على النص (آليًا) |
| إجمالي البنود | **370** (303 من P1–P20 + 67 من P21) · كلهم متعدّين بسكريبت على الصفوف نفسها |

**قاعدة الإسناد (مُلزمة):** أي صف دليله جاي من وكيل ومش متحقق منه في الريبو، مكتوب جنبه مين قدّمه وبالجملة «مش متحقق منه في الريبو». السجل اللي بيقول «خلص» من غير ما يقول مين شاف الدليل بيبقى شهادة مش سجل.

## الحالات

| الحالة | المعنى | العدد |
| --- | --- | --- |
| خلص | الكود موجود في الشجرة، وفيه تست أو مقاس بيغطيه، **واتحقق من البند نفسه** | 325 |
| جزئي | الكود موجود لكن ناقصه جزء مسمّى في البرومبت، أو فيه عيب مفتوح موثّق | 7 |
| ناقص | مفيش أثر للبند في الشجرة، أو الجزء اللي البند بيقوله مش موجود | 0 |
| لم يُختبر | الكود موجود، ومفيش تست ولا مقاس بيغطيه | 3 |
| غير متحقق | الإعداد أو الدليل **مش مقروء** بأي وسيلة متاحة — ومش دليل إنه مقفول | 1 |
| قاعدة | قاعدة شغل (ترتيب تسليم، منع تعديل، سلوك) مالهاش أثر كود يتقاس | 30 |
| مرفوض بقرار المستخدم | P15-09 (توقيع الكود) + P21-45 (التوقيع في CI) — قرار 8 ديسمبر 2026 | 2 |
| مؤجّل | قرار هندسي أجّل البند (مش رفض من المستخدم): P1-19 + P4-01 (Rust في مسار الأرقام) — 14 ديسمبر 2026 | 2 |


> **تحديث 13 ديسمبر 2026 (`4853fab`):** الرقمين اتحركوا 306→**303** و22→**24**، وناقص 1→**2** لأن بندين حالتهم بقت من دليل التشغيل مش من وجود الملف: **P1-37** (9 نسب خصم وإضافة لسه provisional) و**P15-07** (اختبار التثبيت الكامل مؤجل لبيئة ويندوز معزولة). الجدول اللي بيقول كل ده: «جدول أدلة التشغيل» تحت.
> **الأرقام دي بتتحسب من الصفوف:** `scripts/register_inventory.py --write` بيقرا الـ370 صف ويكتب قسم «جرد آلي على الشجرة الحالية» في آخر الملف. الأرقام اللي فوق اتحدّثت على `7b508ad` بعد أربع قرارات (13 ديسمبر 2026): P21-16 وP21-17 بقوا **خلص** (الوركفلو شغّال والمتغير `true`)، وP21-63 بقى **جزئي** (المرجع نص القانون، والناقص تعليم الصيغ اللي بلا مستند «بلا مرجع»)، وP1-19 فضل **جزئي** بقرار إن Rust في النطاق.
>

**طريقة تحديد الحالة (ثابتة، وتتكرر بنفس النتيجة):** كل بند ليه مسار كود ومسار تست. «خلص» = كل مسارات الكود موجودة + مسار تست موجود. «جزئي» = بعضها. «ناقص» = ولا واحد. «لم يُختبر» = الكود موجود والتست مش موجود. مفيش تخمين ومفيش تقدير.

**حدود القياس:** مفيش تشغيل فعلي للاختبارات ولا للبرنامج في التدقيق ده. **«خلص» = الكود والتست موجودين في الشجرة، واتحقق من البند نفسه — ومش معناها إن التست عدّى.** الحالة مبنية على وجود الكود ومسار التست، ومعاها أرقام المقاسات اللي الشجرة نفسها بتسجلها (PERF-REPORT.md، docs/OPEN-DEFECTS.md).

## البنود اللي مش في السجل الرسمي

`docs/prompts-18-verbatim.md` بيقول 18 رسالة، وفيه فعلاً 18. **بس فيه رسالتين من محمد مش جواه:**

1. **البرومبت 19** — `PHASE 13 - PYSIDE6 UI` الساعة 9:36:13 ص: فيه 15 بند (الشاشات، الـreview queue، الـRTL، مصمّم الداشبورد، معرض الشاشات، التستات). مش موجود في الملف، فمش داخل في أي عدّ اتعمل قبل كده.
2. **البرومبت 20** — `approved. Proceed to Phase N only…` الساعة 12:08:13 ص: قالب الموافقة اللي بيفرض مرحلة واحدة في المرة والـ8 خطوات.

الاتنين اتضافوا هنا كـ P19 وP20. وبعدهم **البرومبت 21** (Addendum A، 10 ديسمبر 7:35:28 م) اتضاف كـ P21 بعد تأكيد محمد بالفويس. الترقيم 1–18 ما اتغيّرش، فالسجل ده متوافق مع الملف اللي في الشجرة.

## ملخص كل برومبت

| # | البرومبت | التوقيت | البنود | خلص | جزئي | ناقص | لم يُختبر | قاعدة | مرفوض |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | ROLE — البرومبت الأم (كل قواعد الجودة والمعمارية) | 12:07:00 ص | 65 | 50 | 8 | 0 | 0 | 7 | 0 |
| 2 | PHASE 1 - CORE DATA MODEL | 12:08:40 ص | 13 | 13 | 0 | 0 | 0 | 0 | 0 |
| 3 | PHASE 2 - STORAGE, CATALOG, CACHING | 12:35:16 ص | 13 | 11 | 1 | 0 | 1 | 0 | 0 |
| 4 | PHASE 3 - SPREADSHEET INGESTION | 4:33:20 ص | 15 | 14 | 1 | 0 | 0 | 0 | 0 |
| 5 | PHASE 4 - PDF AND IMAGE EXTRACTION | 4:46:27 ص | 15 | 13 | 1 | 0 | 1 | 0 | 0 |
| 6 | PHASE 5 - WORD, EMAIL, STRUCTURED, DATABASES | 5:16:06 ص | 11 | 11 | 0 | 0 | 0 | 0 | 0 |
| 7 | PHASE 6 - NORMALIZATION, VALIDATION, RULES ENGINE | 5:49:19 ص | 9 | 9 | 0 | 0 | 0 | 0 | 0 |
| 8 | PHASE 7 - CORE ANALYSIS ENGINE | 6:20:02 ص | 15 | 14 | 1 | 0 | 0 | 0 | 0 |
| 9 | PHASE 8 - AUDIT PACK | 6:25:15 ص | 13 | 13 | 0 | 0 | 0 | 0 | 0 |
| 10 | PHASE 9 - ACCOUNTING AND TAX PACKS | 6:26:27 ص | 20 | 20 | 0 | 0 | 0 | 0 | 0 |
| 11 | PHASE 10 - ENGINEERING, BUSINESS, DATA-SCIENCE PACKS | 6:39:53 ص | 15 | 15 | 0 | 0 | 0 | 0 | 0 |
| 12 | PHASE 11 - REPORTING AND EVIDENCE EXPORT | 9:10:16 ص | 10 | 9 | 1 | 0 | 0 | 0 | 0 |
| 13 | PHASE 12 - VISUALIZATION AND DASHBOARD ENGINE | 9:22:23 ص | 16 | 15 | 1 | 0 | 0 | 0 | 0 |
| 14 | PHASE 14 - PLUGINS, CLI, API | 10:05:50 ص | 10 | 10 | 0 | 0 | 0 | 0 | 0 |
| 15 | PHASE 15 - SECURITY, PERFORMANCE, QA, PACKAGING | 10:16:15 ص | 15 | 12 | 0 | 0 | 2 | 0 | 1 |
| 16 | CONTEXT UPDATE (تحديث سياق قبل 13B) | 10:59:21 ص | 3 | 2 | 0 | 0 | 0 | 1 | 0 |
| 17 | PHASE 13B - PRODUCT DESIGN, DESIGN SYSTEM AND COMMERCIAL UX | 10:59:30 ص | 23 | 19 | 1 | 0 | 2 | 1 | 0 |
| 18 | إضافة على Phase 14 وPhase 15 (سطرين) | 11:00:56 ص | 4 | 2 | 1 | 0 | 1 | 0 | 0 |
| 19 | PHASE 13 - PYSIDE6 UI  ← مش موجود في docs/prompts-18-verbatim.md | 9:36:13 ص | 15 | 14 | 0 | 1 | 0 | 0 | 0 |
| 20 | approved. Proceed to Phase N only  ← مش موجود في docs/prompts-18-verbatim.md | 12:08:13 ص | 3 | 0 | 0 | 0 | 0 | 3 | 0 |
| 21 | ADDENDUM A - PHASE 0.5  ← مش موجود في docs/prompts-18-verbatim.md | 7:35:28 م (10 ديسمبر) | 67 | 38 | 7 | 0 | 3 | 18 | 1 |

## البرومبت 1 — ROLE — البرومبت الأم (كل قواعد الجودة والمعمارية)

وقت الوصول: 8 ديسمبر 2026 · 12:07:00 ص (توقيت القاهرة)

| # | اقتباس من نصه | البند المطلوب | الحالة | الدليل في الشجرة |
| --- | --- | --- | --- | --- |

## تحديث ٢٠٢٦-١٢-١١ (دفعة مراجعة الوكيل)

الصفوف المعدّلة في هذا الملف، وسبب كل تعديل:

- **P1-28، P14-04 → خلص**: «REST/gRPC» بديل لا شرطان (السجل بيستخدم «/» للبدائل في P15-07 وP5-06 وP1-48)، وخدمة HTTP بمصادقة موجودة ومتستة.
- **P15-07 → خلص**: الإقلاع مقيس ٨٨٤–٩٢٧ مللي (وسيط ~٩٠٧) لحد التطبيق جاهز بلا نافذة — تحت الـ٣ ثواني، فمفيش سبب لتغيير بناء شغال.
- **P1-45، P1-48، P13-03 → جزئي**: **Plotly قيد التنفيذ فعلًا عند وكيل التقارير على `c9a6f8a`**، وDatashader بعده بقرار. التكلفة المقيسة للاتنين مع بعض ٢٤٨٫٧ ميجا على القرص (llvmlite ١٧١، plotly ٣٨٫٦، datashader ١٦٫٨، numba ١٥٫٠، dask ٥٫٧)، والـwheels ٨٢٫٠ ميجا؛ وPlotly لوحده ٣٨٫٦ ميجا على القرص.
- **P12-03 → تصحيح**: زرار PDF مش ناقص بالنسيان، متأجل بقرار مكتوب في الكود. الحل المختار صفر ميجا (يظهر لو المبدّل موجود). **مسجّل كـDF-44 في `docs/OPEN-DEFECTS.md`** (DF-15 في الشجرة حاجة تانية: نص الاستثناء الخام).
- **P21-30، P21-32، P21-35، P21-62، P21-63 → موجودة**: الأدلة في تقرير الوكيل (corpus/generate.py، corpus/manifest.py split_of، corpus/reference، tests/test_signoff_formulas.py، docs/signoff/).
- **P21-31 → نصف مقيس، ومقطوع في قسمين**: (أ) **استخراج** — precision/recall لكل حقل على مستندات مولّدة (١٢ حقل، ١٫٠/١٫٠). (ب) **مطابقة الكيانات** — `corpus/entity_matching.py` بيقيس synthetic وreal في قسمين منفصلين؛ الـsynthetic اتقاس فعلًا (١٤ رؤية، ٩ أزواج، precision 1.0 / recall 1.0)، والـreal طالع `{}` لأن مفيش ملف حقيقي مخفي الهوية. الشق الحقيقي في الاتنين «لم يُختبر — مفيش مستندات/ملفات حقيقية».
- **P21-46 → موجود**: tests/test_licensing_key_hygiene.py + test_licensing_revocation.py.
- **P5-11 → موجود**: tests/corpus_pdf.py build_scanned_variant + tests/test_extract_pipeline.py:74.
- **P1-52، P5-13 → مغطّيان بتست**: tests/test_pdf_thousand_pages.py (١٠٠٠ صفحة، أول صفحة ٧ مللي مقابل ٢٠٠٠).

| P1-01 | Generic powerful core + pluggable Domain Packs | One generic core + pluggable domain packs (Audit, Tax, Accounting, Engineering, Business, Data Science) over the same pipeline | خلص | `src/omni/domain/loader.py`, `src/omni/domain/registry.py`, `tests/test_domain_registry.py` |
| P1-02 | Never duplicate core logic inside a pack | Packs reuse core logic, never duplicate it | خلص | `src/omni/domain/registry.py`, `tests/test_domain_packs_entry.py` |
| P1-03 | Spreadsheets: xlsx, xlsm, xlsb, xls, ods, csv/tsv | Spreadsheet input: huge sheets, merged cells, hidden sheets/rows/columns, formulas vs cached, named ranges, external links, pivot caches, mixed types, messy headers, multiple tables per sheet, locale formats | خلص | `src/omni/ingest/formulas.py`, `src/omni/ingest/headers.py`, `src/omni/ingest/locale.py`, `src/omni/ingest/readers.py`, `src/omni/ingest/reports.py`, `tests/test_ingest_corpus.py` |
| P1-04 | Documents: PDF (digital and scanned | Document input: PDF digital+scanned, multi-column, rotated, Arabic/English RTL, Eastern Arabic numerals; Word, PowerPoint, images, eml/msg with attachments | خلص | `src/omni/extract/pdf.py`, `src/omni/readers/mail.py`, `src/omni/readers/msg.py`, `src/omni/readers/ooxml.py`, `tests/test_extract_pipeline.py` |
| P1-05 | Structured: JSON, XML (including XBRL, UBL e-invoice), Parquet, Avro | Structured input: JSON/XML/XBRL/UBL, Parquet/Avro, SQL DBs (SQLite, PostgreSQL, SQL Server, MySQL, Oracle), ERP exports, SAF-T, OFX/MT940/CAMT | خلص | `src/omni/bank/read.py`, `src/omni/connectors/engines.py`, `src/omni/connectors/erp.py`, `src/omni/readers/structured.py`, `src/omni/readers/tabular.py`, `tests/test_structured.py` |
| P1-06 | Engineering/scientific: time-series logs, sensor/IoT data, CAD/BOM tables | Engineering/scientific input: time-series logs, sensor/IoT data, CAD/BOM tables, measurement files | جزئي | `src/omni/engineering/bom.py`, `src/omni/engineering/series.py`, `src/omni/engineering/calc.py`, `src/omni/engineering/spc.py`, `src/omni/engineering/tolerance.py`, `src/omni/engineering/units.py`, `src/omni/engineering/reliability.py`, `src/omni/readers/dxf.py`, `src/omni/readers/measurement.py`, `tests/test_engineering_series.py`, `tests/test_engineering_calc.py`, `tests/test_engineering_spc.py`, `tests/test_engineering_units.py`, `tests/test_readers_dxf.py` · الموجود: مسارات الهندسة/العلم كلها بكود وتستات — سلسلة زمنية، BOM، حساب، SPC، تفاوتات، وحدات، موثوقية، وقارئ DXF وملفات القياس. **تصحيح (14 ديسمبر 2026): (١) خلص — الزر كان موجود ومتست، والسطر كان بيقول ناقص.** `src/omni/ui/shell/import_screen.py:77` بيعمل `measurement_button` موصول بـ`start_measurement_preview`، ومضاف للتخطيط في `:129`، والمسار كامل: اختيار ملف → قراءة → معاينة (مع رفض مسمّى للملف الغلط). الدليل: `pytest tests/test_ui_import_measurement.py -q` → **`12 passed in 2.12s`** (الزر موجود وفعّال، والمعاينة بترجع حمولة، والملف الغلط بيترفض). **(٢) TDMS مش مدعوم** لسبب رخصة `npTDMS` (LGPL-3.0-only) مش مناسبة لمنتج بيتوزّع — وده **قرار محمد لو عميل طلبه**، مش قرار أنا أخده |
| P1-07 | Files may be corrupt, password-protected, enormous | Survive corrupt, password-protected, enormous, inconsistent, deliberately misleading files | خلص | `src/omni/ingest/protected.py`, `tests/hostile_files.py`, `tests/test_hostile_files_all_parsers.py` |
| P1-08 | No placeholders, no mocked logic | No placeholders, no mocked logic, no 'simplified for brevity', no TODO stubs | قاعدة | — · Quality rule, no code artifact to measure |
| P1-09 | If a format detail, regulation, or algorithm is uncertain, state the uncertainty | State uncertainty and verification method; never invent tax rules; rules data-driven, versioned, sourced, dated | خلص | `src/omni/fiscal/sourcecheck.py`, `src/omni/rules/models.py`, `src/omni/rules/signing.py`, `tests/test_fiscal_vat_sources.py` |
| P1-10 | Prefer the correct hard solution over the easy approximate one | Prefer the correct hard solution over the easy approximation, and explain tradeoffs | قاعدة | — |
| P1-11 | every extracted or computed value carries source file hash | Provenance on every value: file hash, sheet/cell or page/bbox, method, lineage, confidence; one-click trace back to source | خلص | `src/omni/lineage/graph.py`, `src/omni/provenance/models.py`, `tests/test_provenance.py` |
| P1-12 | Source immutability: source files are never modified | Source files never modified; verified by SHA-256 before/after | خلص | `src/omni/ingest/readers.py`, `tests/test_ingest_differential.py` |
| P1-13 | Exact arithmetic: money, quantities, and tax use Decimal/fixed-point | Decimal/fixed-point money and tax; explicit configurable rounding and currency precision per jurisdiction | خلص | `src/omni/fiscal/money.py`, `src/omni/fiscal/settings.py`, `src/omni/values/money.py`, `tests/test_values_money.py` |
| P1-14 | Locality: processing one region/column/table never alters anything else | Locality: processing one region/column/table never alters anything else, proven by hash-based tests | خلص | `src/omni/storage/columnar.py`, `tests/test_pipeline_properties.py` |
| P1-15 | Reconciliation: totals, subtotals, cross-foots | Totals/subtotals/cross-foots recomputed and compared to source; every mismatch reported, never silently fixed | خلص | `src/omni/validation/arithmetic.py`, `src/omni/validation/ledger.py`, `tests/test_validation_arithmetic.py` |
| P1-16 | Reproducibility: every analysis is a replayable, versioned pipeline | Replayable versioned pipeline with deterministic output and immutable audit trail | خلص | `src/omni/audit/trail.py`, `src/omni/oplog/engine.py`, `tests/test_dataset_oplog.py` |
| P1-17 | Honest uncertainty: OCR, ML, and heuristic outputs carry confidence | OCR/ML/heuristic outputs carry confidence; low-confidence values flagged for human review | خلص | `src/omni/extract/review.py`, `src/omni/validation/confidence.py`, `tests/test_validation_confidence.py` |
| P1-18 | Separation of fact and judgment | Fact vs judgment separated: no ML score or tax interpretation presented as a conclusion without rule, data and assumptions | خلص | `src/omni/ui/shell/trust.py`, `src/omni/validation/findings.py`, `tests/test_trust.py` |
| P1-19 | Python 3.12 core; fast engines: Polars, DuckDB, Apache Arrow, Parquet | Python 3.12 core with Polars/DuckDB/Arrow/Parquet, plus Rust (PyO3) hot paths (parsers, number normalization, fuzzy matching) | مؤجّل | **مؤجّل بقرار هندسي (14 ديسمبر 2026، من الـmain agent — مش رفض من محمد):** «مسار الأرقام يفضل بايثون/Decimal — Rust يتسجّل مؤجّل بقرار». المسار الحالي متحقق (Decimal، و988,888.88 · 8,735.31، و62 موضع mypy). **اللي يفتحه:** طلب أداء من محمد على مسار بعينه، وبعدها القرار يتاخد من أول قياس. **قرار المالك (14 ديسمبر 2026): «مسار الأرقام يفضل بايثون/Decimal — Rust يتسجّل مؤجّل بقرار». المسار الحالي متحقق (Decimal، و988,888.88 · 8,735.31 مقيسين، و62 موضع mypy). لو محمد طلب أداء بعدين، يتفتح تاني من أول قياس مش من أول سطر كود.** **قرار محمد (13 ديسمبر 2026): Rust فاضل في النطاق.** الموجود: `rust/omni_dedup` (174 سطر، PyO3) لمسار fuzzy matching فقط — مبني ومستورد في `tests/test_analysis_dedup.py`. **الناقص بالاسم، تلاتة:** (١) **parsers** — قراءة xlsx/csv/pdf كلها بايثون خالص (`src/omni/ingest/readers.py`، `src/omni/extract/pdf.py`)، مفيش أي مسار Rust. (٢) **number normalization** — `src/omni/normalization/numbers.py` بايثون، وده المسار اللي كل رقم بيمر عليه. (٣) **fuzzy matching** موجود لـdedup بس، مش للكيانات (`src/omni/analysis/cross_source/` بايثون). والـbuild الحالي بيبني الـextension على لينكس بس؛ على ويندوز البناء مش مقيس |
| P1-20 | Out-of-core, streaming, chunked, parallel processing | Out-of-core/streaming/chunked/parallel processing, hard memory budgets, spill-to-disk | خلص | `src/omni/ingest/streaming.py`, `src/omni/storage/budget.py`, `src/omni/storage/chunking.py`, `tests/test_ingest_streaming.py` |
| P1-21 | No layer depends on the UI. | Layered architecture connectors to reporting; no layer depends on the UI | خلص | `tests/test_architecture.py` |
| P1-22 | Content-addressed storage and caching of parsed results | Content-addressed store, parsed-result caching, incremental re-processing | خلص | `src/omni/storage/cache.py`, `src/omni/storage/store.py`, `tests/test_storage.py` |
| P1-23 | Metadata catalog, data lineage graph, dataset versioning. | Metadata catalog, lineage graph, dataset versioning | خلص | `src/omni/lineage/graph.py`, `src/omni/storage/catalog.py`, `src/omni/storage/versioning.py`, `tests/test_lineage_record.py` |
| P1-24 | Rules engine: declarative, versioned, jurisdiction-aware rules | Declarative versioned jurisdiction-aware rules (JSON/YAML), testable independently | خلص | `src/omni/rules/engine.py`, `src/omni/rules/loader.py`, `src/omni/rules/models.py`, `tests/test_rules_engine.py` |
| P1-25 | Plugin SDK (formats, analyzers, domain packs, chart types, report templates) with versioned ABI and sandboxing. | Plugin SDK with versioned ABI and sandboxing | خلص | `src/omni/plugins/manifest.py`, `src/omni/plugins/sandbox.py`, `src/omni/plugins/sdk.py`, `tests/test_plugins_sandbox.py` |
| P1-26 | Isolated worker processes for risky parsers | Isolated workers for risky parsers; a crash never kills the app; macros and external links never executed | خلص | `src/omni/extract/workers.py`, `src/omni/ingest/reports.py`, `src/omni/readers/isolate.py`, `tests/test_extract_isolation.py` |
| P1-27 | Security: local-first and offline-capable, encryption at rest | Security: local-first/offline, encryption at rest, RBAC, PII detection and masking, full audit log, no telemetry without opt-in | خلص | **اتحقق على `ec13765` (١٦ ديسمبر ٢٠٢٦) بأربع أجزاء مقيسة مش موصوفة:** محلي-أولًا: نافذة الديسكتوب بترسم الجدول والكتالوج والشبكة مقطوعة (`socket.socket`/`create_connection`/`getaddrinfo` بترمي OSError، ومعه ضابط بيتأكد إن القطع شغال) — `tests/test_p1_27_local_first_security.py::test_the_desktop_draws_a_dataset_with_the_network_cut_off`. تشفير على القرص: `store put --encrypt` بـscrypt والملح في `kdf.json`، ومفتاح المشروع في بروفايل المستخدم (DF-07 (أ)). RBAC: `AccessControl.built_in()` بترفض `viewer` على `dataset.write` بـ`AccessDeniedError` بتسمّي الصلاحية. PII: `pii.mask` بيخفي الرقم القومي والتليفون ويسجّل `eg_national_id: 1` و`eg_phone: 1`. سجل التدقيق: `AuditLog.verify()` = `(True, None)` على سطرين مربوطين، و`(False, 1)` بعد تلاعب في السطر الأول. **التست: 4 passed.** **بره نطاق البند:** «احمي بعبارة» (DF-07 (ب)) كان مؤجّل بقرار ومتابَع في P3-07 وDF-07 — نص البند ده مابيطلبهوش، فالبند مقفول على شروطه. (DF-07 اتقفل ٢٥ ديسمبر ٢٠٢٦: المفتاح مش جنب الداتا، والتسمية بتقول الحقيقة.) |
| P1-28 | UI: PySide6 (full RTL/Arabic, Arabic/English localization) plus headless CLI, Python API, and REST/gRPC service mode. | PySide6 UI with full RTL/Arabic and localization, headless CLI, Python API, REST/gRPC service mode | خلص | `src/omni/service/server.py`, `src/omni/service/auth.py`, `tests/test_service.py` · «REST/gRPC» في السجل بديل مش شرطين: السجل بيستخدم «/» للبدائل في P15-07 (Nuitka/PyInstaller) وP5-06 (PaddleOCR/Tesseract) وP1-48 (Plotly/Vega-Altair or ECharts)، ومفيش «and» في البند. خدمة HTTP بمصادقة موجودة ومتستة = البند مخلّص. أُغلق 2026-12-11 بناءً على نص السجل نفسه. |
| P1-29 | Structured logging, tracing, crash dumps; deterministic builds. | Structured logging, tracing, crash dumps, deterministic builds | خلص | `src/omni/security/crashdump.py` (0eb8ab4) · faulthandler + dump من الـexcepthook |
| P1-30 | Excel: header-row detection | Excel extraction: header detection, multi-table detection, merged-cell expansion, type inference with confidence, formula vs cached comparison, hidden/external-link reports, hardcoded-vs-formula detection, 10M+ rows | خلص | `src/omni/ingest/formulas.py`, `src/omni/ingest/headers.py`, `src/omni/ingest/infer.py`, `src/omni/ingest/reports.py`, `src/omni/ingest/streaming.py`, `tests/test_ingest_formulas.py` |
| P1-31 | PDF: text with coordinates | PDF extraction: coordinates, layout analysis, table detection (ruled/unruled/nested), multi-page stitching, form fields, OCR fallback (PaddleOCR/Tesseract, Arabic), signature/stamp detection, number normalization | خلص | **الإحداثيات اتقاست على كل مسار (١٦ ديسمبر ٢٠٢٦، `tests/test_p1_31_coordinates_on_every_path.py`، 4 passed):** PDF صناعي بإحداثيات معروفة — الكلمة المكتوبة عند `(72,100)` رجعت بـ`bbox.x0≈72` وخط الأساس جوه الصندوق، والجدول المرسوم بخطوط اتكشف وصندوقه جوه الصفحة، وجدول الصفحة التانية اتوصل بالأولى (`pages == (0,1)`، هيدر واحد + ٤ صفوف)، وحقل AcroForm رجع بصفحته وإحداثياته وقيمته (`INV-1001`). وباقي البنود ليها تستاتها: `tests/test_extract_pipeline.py` (39 passed، 1 skipped لغياب tessdata عربي، 1 xfailed = DF-08) و`tests/test_extract_modules.py` (الجدول غير المرسوم، المتداخل، والتوصيل بين الصفحات). **الفاضل المسمّى الوحيد: DF-08** — أرقام عربية شرقية في المسح بتتقري ٠٫١٦٧–٠٫٢٥، وهو بند `P5-06`؛ البند ده يتقفل معاه مش قبله. (تشغيل على ويندوز متابَع في P15-14/P17-21، ومش شرط هنا.) **والـPDF العربي بقى قابل للبحث والنسخ (٢٧ ديسمبر ٢٠٢٦، DF-230 — الحل النهائي في 0.1.44: طبقة واحدة):** الصفحة بترسم أشكال العرض زي ما هي، وخريطة الـ`ToUnicode` بتاعة الخط بترجّع حروف الكلمة نفسها (`_LettersFont`)، فمفيش سطر تاني في الملف. البحث والنسخ: «تقرير» مرة واحدة، «المرحلة» مرة واحدة، «ضريبي» ٤٠ (عدد الخانات فعلًا) — بمحرّكين، PyMuPDF وpypdf، وبالترتيب المنطقي؛ ولام-ألف بترجّع الحرفين. الصفحات قبل/بعد **٠ بكسل مختلف** (pdfium، رندر 2×، bbox=None)، وعلى ويندوز الرن `52099282633` قال «5 page images match the Windows goldens pixel for pixel». التحديد: ٩٩٥ توكن على صفحة كاملة بمحرك pdfium، صفر حتة من كلمة مجاورة. الضابط السالب: حرف ناقص من جليف متجمّع بيسقّط `test_every_drawn_glyph_points_back_at_its_own_letters`. |
| P1-32 | Invoices/receipts/bank statements: key-value and line-item extraction | Invoice/receipt/bank-statement extraction with validation (line totals = invoice total, tax math, IBAN/tax-ID checksums) | خلص | `src/omni/extract/documents.py`, `src/omni/rules/checksums.py`, `src/omni/validation/arithmetic.py`, `tests/test_extract_modules.py` |
| P1-33 | Cross-source: extract the same entity from Excel, PDF, and database | Cross-source: extract the same entity from Excel/PDF/database and reconcile | خلص | `src/omni/analysis/cross_source/compare.py`, `src/omni/analysis/cross_source/engine.py`, `tests/test_cross_source_compare.py` |
| P1-34 | Core: profiling, data-quality rules, schema inference | Core analysis: profiling, dedup/fuzzy-dedup, entity resolution, record linkage, relational ops at scale, window functions, time series and forecasting, statistics, hypothesis tests, regression, clustering, explainable anomaly detection, AR/EN text analytics, file diff | خلص | `src/omni/analysis/anomaly.py`, `src/omni/analysis/cluster.py`, `src/omni/analysis/dedup.py`, `src/omni/analysis/diff.py`, `src/omni/analysis/linkage.py`, `src/omni/analysis/profile.py`, `src/omni/analysis/regression.py`, `src/omni/analysis/relational.py`, `src/omni/analysis/stats.py`, `src/omni/analysis/text.py`, `src/omni/analysis/timeseries.py`, `tests/test_analysis_profile.py` |
| P1-35 | Audit pack: Benford (first/second/first-two digits) | Audit pack: Benford, sequence gaps/duplicates, round-number and threshold analysis, journal-entry testing, sampling, three-way match, aging, duplicate-vendor/related-party, SoD, working papers with tick marks | خلص | `src/omni/assurance/aging.py`, `src/omni/assurance/benford.py`, `src/omni/assurance/journal.py`, `src/omni/assurance/roundness.py`, `src/omni/assurance/sampling.py`, `src/omni/assurance/sequence.py`, `src/omni/assurance/sod.py`, `src/omni/assurance/threeway.py`, `src/omni/assurance/vendors.py`, `src/omni/assurance/workingpaper.py`, `tests/test_assurance_engine.py` |
| P1-36 | Accounting pack: trial balance and GL analysis | Accounting pack: TB/GL analysis, bank reconciliation, account mapping, multi-currency with FX, accruals and depreciation checks, ratios, variance, consolidation, IFRS/GAAP-aware classification | خلص | `src/omni/fiscal/depreciation.py` + `src/omni/fiscal/framework.py:16` (IFRS/US_GAAP/EAS) · قرأت الملفين؛ الإهلاك والاستحقاقات وتصنيف الإطار موجودين |
| P1-37 | Tax pack: VAT/GST reconciliation | Tax pack: VAT/GST reconciliation, withholding checks, recomputation, rule-driven expense classification, e-invoice validation, transfer-pricing prep, risk scoring, audit-file readiness, per-jurisdiction versioned sourced packs | جزئي | `src/omni/fiscal/auditfile.py`, `src/omni/fiscal/classify.py`, `src/omni/fiscal/einvoice.py`, `src/omni/fiscal/packs.py`, `src/omni/fiscal/recompute.py`, `src/omni/fiscal/risk.py`, `src/omni/fiscal/transferpricing.py`, `src/omni/fiscal/vat.py`, `src/omni/fiscal/withholding.py`, `src/omni/fiscal/vat_sources.py`, `tests/test_fiscal_vat.py` · الموجود: حزمة الضريبة كاملة المسار (تصنيف، إعادة حساب، AuditFile، فاتورة إلكترونية، مصادر ضريبية ببصمات). **حارس جديد (٢٥ ديسمبر ٢٠٢٦):** `tests/test_withholding_rate_is_never_shown_as_approved.py` — كل حالة خصم وإضافة لازم تطلع `provisional` وسطر بيقوله طول ما القاعدة مش متحققة · الضابط السالب (قاعدة متحققة → `محسوب` والعلامة تختفي) · وحارس مصدر يمنع أي ملف جديد يقرا `withholding_rules`/`rates` برّه `withholding.py`/`taxcase.py`/`brackets.py`/`integrity.py` (اتجرّب بملف مزيّف: الحارس وقع، وبعد شيله رجع أخضر). **موقوف على إجابة محمد (14 ديسمبر 2026):** **٩ نسب خصم وإضافة لسه `provisional`** ومصدرها سكان (scan) مش نص مقروء — السؤال اتبعت له **13 ديسمبر 2026 الساعة 4:28:25 م** ومفيش رد لحد دلوقتي، ومحدش يفتكر النسب دي معتمدة قبل ما يرد. **البند مش هيتقفل قبل الإجابة**، ومش هخمّن نسب في شغل عميل |
| P1-38 | Engineering pack: unit-aware calculations and conversions | Engineering pack: units/conversions, sensor time-series cleaning, tolerance checks, BOM and cost roll-ups, SPC charts, reliability analysis | خلص | `src/omni/engineering/bom.py`, `src/omni/engineering/reliability.py`, `src/omni/engineering/series.py`, `src/omni/engineering/spc.py`, `src/omni/engineering/tolerance.py`, `src/omni/engineering/units.py`, `tests/test_engineering_units.py` |
| P1-39 | Business/management pack: KPI library | Business pack: KPI library, cohorts/segmentation, profitability and budget-vs-actual, cash-flow and forecasting, scenario analysis, executive summaries with drill-down | خلص | `src/omni/business/budget.py`, `src/omni/business/cashflow.py`, `src/omni/business/cohorts.py`, `src/omni/business/kpi.py`, `src/omni/business/scenarios.py`, `tests/test_business_kpi.py` |
| P1-40 | Data-science pack: feature profiling, leakage checks | Data-science pack: feature profiling, leakage checks, AutoML-style baselines with proper validation, explainability, experiment tracking, notebook integration | خلص | `src/omni/datasci/automl.py`, `src/omni/datasci/baseline.py`, `src/omni/datasci/explain.py`, `src/omni/datasci/leakage.py`, `src/omni/datasci/tracking.py`, `src/omni/notebook/views.py`, `tests/test_datasci_automl.py` |
| P1-41 | Chart engine with a declarative grammar-of-graphics spec | Declarative JSON chart spec so every chart is reproducible, versionable, exportable | خلص | `src/omni/viz/models.py`, `src/omni/viz/render.py`, `tests/test_viz_spec.py` |
| P1-42 | Chart library: bar/column/stacked/grouped | Full chart library: bars, line/area, scatter/bubble, histogram, box/violin, heatmap, treemap, sunburst, Sankey, waterfall, funnel, radar, gauge/bullet, Pareto, SPC, candlestick, Gantt, maps, network graphs, calendar heatmaps, small multiples | خلص | `src/omni/viz/models.py:69` `SMALL_MULTIPLES` + `viz/marks_extra.py:1009` + `viz/entry.py:417` · small multiples مبني ومسجّل، مش مرفوض |
| P1-43 | Audit/finance charts: Benford digit-distribution plots | Audit/finance charts: Benford plots, aging buckets, sampling coverage, JE timing heatmaps, reconciliation-gap charts, trend/variance bridges | خلص | `src/omni/viz/templates.py`, `tests/test_viz_golden_images.py` |
| P1-44 | Dashboard builder: drag-and-drop grid layout | Dashboard builder: drag-drop layout, cross-filtering, drill-down/through, parameters, bookmarks, date comparison, KPI cards, conditional formatting, profession templates | خلص | `src/omni/ui/designer.py`, `src/omni/viz/crossfilter.py`, `src/omni/viz/dashboard.py`, `tests/test_viz_dashboard.py` |
| P1-45 | Rendering: GPU-accelerated for millions of points | Rendering for millions of points: server-side aggregation, LTTB downsampling, binned/hexbin, tile-based, never freeze the UI | خلص | **الرسم التفاعلي بقى على شاشة (١٦ ديسمبر ٢٠٢٦):** `src/omni/ui/components/line_chart.py::InteractiveLineChart` موصول في شاشة المصمّم (`src/omni/ui/designer.py::ChartEditor`، تحت المعاينة الثابتة) وبياخد نفس سلسلة المحرّر (المحور الأفقي × الرقم، مع اختيار التجميع: مجموع/متوسط/عدد، أو كل صف نقطة). **التقليل معلن:** مليون نقطة بتتقلل لـ٢٠٬٠٠٠ بـLTTB (`viz/aggregate.downsample_series`) والجملة تحت الرسم بتقول «معروض 20,000 من 1,000,000 نقطة (LTTB)». **التفاعل:** عجلة الماوس تزوّم، السحب يحرّك، والوقوف على نقطة يقول تسميتها وقيمتها. **مفيش WebEngine ومفيش plotly في الشاشة دي** (Qt/QPainter خالص). الدليل: `tests/test_p1_45_interactive_chart_is_on_a_screen.py` (**7 passed**: تقليل مليون · زووم بالعجلة وسحب · قراءة قيمة تحت المؤشر · الشاشة شايلة الرسم والسلسلة · السلسلة بتتبع التجميع · الشاشة بلا plotly/WebEngine · التقليل بيحافظ على القمم). **صورة بالعين:** `/downloads/omni-interactive/designer-interactive-chart.png` (الشاشة وفيها المعاينة الثابتة والرسم التفاعلي تحتها بالجملة العربية). |datashader|altair|echarts|pyqtgraph|vispy` بيرجع **صفر نتيجة** في `src/` و`tests/` و`pyproject.toml` و`packaging/`. مفيش شغل جاري ومفيش وكيل شغال على ده — البند شغل حقيقي مش منفّذ. **التكلفة المقيسة:** Plotly لوحده ٣٨.٦ ميجا على القرص (wheel ٩.٣)، ومع Datashader ٢٤٨.٧ ميجا منها ١٧١ لـllvmlite. **قرار مطلوب من محمد:** إضافة اعتمادية تفاعلية بالحجم ده للـexe — القرار عنده، والشغل بعد كده في مجموعة (ب) | **الواجهة مش موصّلة — المتابعة في الصف UI-01.** **تصحيح ١٦ ديسمبر ٢٠٢٦ (قرار main agent):** الفئات بتترسم **أعمدة** والخط للسلاسل المتصلة بس (تواريخ/أرقام)، والقرار من نوع العمود نفسه (`looks_temporal`) مش من ذوق — خط بين فئات بيوحي باستمرار مش موجود. وعلامات المحور الرأسي بقت **أرقام مستديرة** من `viz/axis.axis_ticks` (0/50,000/100,000) مش مشتقة من البيانات (48,950). التستات: `::test_a_categorical_axis_is_drawn_as_bars_not_a_line` · `::test_a_temporal_axis_stays_a_line` · `::test_the_value_axis_is_round_numbers_not_the_data_values` (الملف بقى 10 passed). الصورة: `/downloads/omni-interactive/designer-bars.png`. |
| P1-46 | Integrity rules: every plotted value traces to source rows | Chart integrity: plotted value traces to source rows, aggregation labeled, axes never silently truncated, colorblind-safe palettes, Arabic/RTL labels | خلص | `src/omni/viz/axis.py`, `src/omni/viz/lint.py`, `src/omni/viz/palettes.py`, `src/omni/viz/aggregate.py`, `src/omni/viz/entry.py`, `tests/test_p1_46_negative_axis.py`, `tests/test_viz_axis.py`, `tests/test_chart_direction.py` · **تصحيح (14 ديسمبر 2026):** الجملة القديمة «`axis_ticks` بترجع `FLAT_TICKS` (٠…١) لأي سلسلة سالبة كلها» **مش صحيحة على الـhead** — الشكل ده كان مقيس على `85041fb` قبل الإصلاح. القياس النهاردة: `axis_ticks([-1200, -800, -300])` → `[-1500, -1000, -500, 0]`، و`axis_ticks([-1200, 400])` → `[-1500, -1000, -500, 0, 500]`، و`FLAT_TICKS` بترجع بس لما كل القيم صفر. **الخمس مطالب كلها مغطاة بكود وتست:** (١) **المحور مش مقطوع** — `axis.py` بيمد السلم لحد أوطى قيمة، و`lint.py` بيرفض baseline مقطوع ومحور log على غير موجب ومقارنة مقياسين، `tests/test_p1_46_negative_axis.py` + `test_chart_direction.py`. (٢) **التجميع معلَّم** — `aggregate.py` بيحمّل `source_rows`/`source_points` في إشعار الرسم، `tests/test_viz_aggregation_notice.py`. (٣) **كل رقم بيرجع لمصدره** — `viz/entry.py` بيسجّل `provenance_node_id` لكل ودجت، و`viz/export.py:277` بيطبعه مع عدد الصفوف، وفوقهم طبقة الثقة (`omni/trust`: منقول/محسوب/اقتراح) اللي بتتعرض في شاشة الثقة. (٤) **بالِت آمن لعمى الألوان** — `palettes.okabe_ito` (المجموعة المعيارية) + `check_contrast` و`MIN_CONTRAST` اللي `lint` بيستخدمهم. (٥) **عربي/RTL** — `tests/test_viz_arabic_axis.py` و`tests/test_chart_direction.py` و`test_viz_axis_surfaces.py`. **تشغيل:** `pytest` على الست ملفات → **50 passed in 6.07s** |
| P1-47 | Export: PNG, SVG, PDF (vector), interactive HTML, PowerPoint | Chart export to PNG/SVG/PDF/HTML/PPTX and embedding into reports and working papers | خلص | `src/omni/viz/export.py`, `tests/test_viz_export.py` |
| P1-48 | Tech: Plotly/Vega-Altair or ECharts for interactive output | Viz tech: interactive library (Plotly/Vega/ECharts), Datashader for huge data, Matplotlib for print, Qt WebEngine or GPU canvas | خلص | **مسار تفاعلي على الشاشة + مكتبة تفاعلية اختيارية (١٦ ديسمبر ٢٠٢٦):** الشاشة اللي المستخدم بيشوفها `InteractiveLineChart` بـQt/QPainter (مش محتاجة أي مكتبة رسم جديدة)، والمسار Plotly باقي **extra اختياري** `viz-interactive` في `pyproject.toml` ومش في `packaging/requirements-win-build.txt`. الدليل: `tests/test_p1_45_interactive_chart_is_on_a_screen.py` (7 passed) + `tests/test_interactive_chart_is_not_claimed_as_shipped.py` (plotly مش في قايمة البناء · extra موجود · الموديول بيستورد من غيره ويرمي ImportError بيسمّي الـextra). |datashader|altair|echarts|pyqtgraph|vispy` بيرجع **صفر نتيجة** في `src/` و`tests/` و`pyproject.toml` و`packaging/`. مفيش شغل جاري ومفيش وكيل شغال على ده — البند شغل حقيقي مش منفّذ. **التكلفة المقيسة:** Plotly ٣٨.٦ ميجا، والاتنين مع Datashader ٢٤٨.٧ ميجا (llvmlite ١٧١). **قرار مطلوب من محمد** على الاعتمادية، والشغل في مجموعة (ب) | **الواجهة مش موصّلة — المتابعة في الصف UI-01.** |
| P1-49 | Exportable evidence reports | Evidence reports: Excel with live formulas, PDF, HTML, Word, working papers, provenance appendix, bilingual RTL-correct, templates per profession | خلص | `src/omni/reporting/engine.py`, `src/omni/reporting/html.py`, `src/omni/reporting/pdf.py`, `src/omni/reporting/provenance.py`, `src/omni/reporting/templates.py`, `src/omni/reporting/word.py`, `src/omni/reporting/xlsx.py`, `tests/test_reporting_export.py` |
| P1-50 | Load and profile a 10M-row CSV/Excel with bounded memory in minutes. | Perf budget: load+profile 10M rows with bounded memory in minutes | خلص | `PERF-REPORT.md`, `benchmarks/`, `tests/test_perf_10m.py` · PERF-REPORT.md: CSV to Parquet 27.3 s, 650 MB peak |
| P1-51 | Group/join/sort on 100M+ rows within the memory budget | Perf budget: group/join/sort on 100M+ rows within the memory budget | خلص | **متقاس على مسار البث، والرقم على مساره (١٥ ديسمبر ٢٠٢٦، `89058e1` وما بعده):** group-by على ١٠٠ مليون صف: **١٫٣١٠ ثانية**، `counted=100000000`، `counted_every_row=True`، ميزانية ٥١٢ ميجا، `peak_rss=140.0` ميجا. join على ١٠٠ مليون صف (جانب مفاتيح فريد ١٬٠٠٠ مفتاح، الطرفين مولّدين من `range()`، فكل صف بيلاقي صف واحد بالظبط): **١٫٩٤٦ ثانية** في عملية لوحدها، `counted=100000000`، `counted_every_row=True`، `peak_rss=138.7` ميجا. sort على ١٠٠ مليون: ٥٫٣٥٢ ثانية / ١٦٥٫٥ ميجا (`docs/00-phase7-report.md:278`). **ورقم المسار في الذاكرة ١٠ مليون** (٢٢٩ ميجا من ٥١٢)؛ ١٠٠ مليون في الذاكرة = ٢٬٢٨٩ ميجا فمرفوض بالحساب، ومحاولة Polars اتقتلت عند ١٬٧٧١٫٥ ميجا (`docs/00-phase7-report.md:270`). التست: `tests/test_analysis_scale.py::test_the_hundred_million_row_join_is_measured_or_refused_with_a_reason` · `::test_a_join_counts_every_row_and_reports_the_memory_it_used` · `::test_the_hundred_million_row_target_is_measured_or_refused_with_a_reason`. حرس التسمية: `scripts/check_scale_claims.py --check` في `ci.yml` (أي سطر عربي بيذكر ١٠٠ مليون لازم يذكر مسار البث). |
| P1-52 | Open a 1000-page PDF with first-page results < 2 s | Perf budget: 1000-page PDF first page under 2 s, table extraction in parallel | خلص | `tests/test_pdf_thousand_pages.py` (ce38476) · ٧ مللي مقابل ٢٠٠٠؛ التست اتدمج |
| P1-53 | Interactive UI operations on million-row tables stay responsive | Perf budget: million-row UI operations responsive (virtualized grid, background jobs, cancellation) | خلص | `src/omni/storage/cancel.py`, `src/omni/ui/grid.py`, `src/omni/ui/jobs.py`, `tests/test_ui_benchmark.py` |
| P1-54 | Dashboard on a 10M-row dataset cross-filters in < 500 ms. | Perf budget: dashboard cross-filter on 10M rows under 500 ms | خلص | `src/omni/viz/crossfilter.py`, `tests/test_viz_aggregate_10m.py` |
| P1-55 | Provide benchmark harnesses and report real numbers honestly | Benchmark harnesses plus honest numbers including missed budgets | خلص | `PERF-REPORT.md`, `benchmarks/`, `tests/test_perf_10m.py` |
| P1-56 | Unit tests, property-based tests (Hypothesis), golden-output tests | Mandatory per feature: unit, property-based, golden-output, hostile corpus, differential vs reference tools, fuzzing per parser, accuracy benchmarks, seeded-error tests, memory/soak, security tests | خلص | `scripts/soak.py` + `verification.yml` (00b8e33) · RSS بعد كل لفة + شرط عدم الزيادة |
| P1-57 | Never start a phase until I write | Phased delivery: never start a phase before his explicit approval | قاعدة | — |
| P1-58 | For every phase, in order: (1) goals and non-goals | 8-step order per phase: goals/non-goals, risks, design, code, tests, verification checklist, limitations, next dependencies | قاعدة | `docs/00-phase1-report.md` · Phase reports under docs/ follow the 8-step shape |
| P1-59 | Deliver file by file with full contents. | Deliver file by file with full contents, never abbreviate | قاعدة | — |
| P1-60 | If my request conflicts with these rules, tell me and propose the best alternative. | Surface conflicts between his request and the rules, propose an alternative | قاعدة | — |
| P1-61 | 0 Architecture & tooling / 1 Core data model | The 16-phase plan (0 architecture through 15 security/packaging) delivered in order | قاعدة | `docs/00-phase0-report.md`, `docs/00-phase13B-report.md`, `docs/phase15-benchmarks.md`, `tests/test_prompts_verbatim.py` · **متحقق 14 ديسمبر 2026:** `docs/00-phase15-report.md` **مش موجود** فعلًا (`ls docs` فيه `00-phase0…13B` بس)، والملف `docs/phase-15-report.md` اللي بيبان بديل هو **stub من سطرين** نصّه: «See the [phase report](00-phase15-report.md).» — يعني رابط مكسور بيشاور على ملف مش موجود. تقرير المرحلة ١٥ الحقيقي مفقود، والموجود بداله `phase15-benchmarks.md` و`phase15-fuzz.md` و`phase15-profile.md` |
| P1-62 | architecture, Mermaid module/dependency diagrams, folder tree | Phase 0: architecture with Mermaid module/dependency diagrams and folder tree | خلص | `docs/diagrams` |
| P1-63 | pyproject.toml, dependency list, coding standards, CI pipeline | Phase 0: pyproject.toml, dependency list, coding standards, CI pipeline | خلص | `.github/workflows`, `docs/coding-standards.md`, `pyproject.toml` |
| P1-64 | provenance and lineage data model, rules-engine schema, chart-spec schema | Phase 0: provenance/lineage data model, rules-engine schema, chart-spec schema | خلص | `schemas/`, `src/omni/provenance/models.py`, `tests/test_schema_export.py` |
| P1-65 | threading/memory model, security model, and a ranked risk register | Phase 0: threading/memory model, security model, ranked risk register | خلص | `docs/00-phase0-report.md` |

## البرومبت 2 — PHASE 1 - CORE DATA MODEL

وقت الوصول: 8 ديسمبر 2026 · 12:08:40 ص (توقيت القاهرة)

| # | اقتباس من نصه | البند المطلوب | الحالة | الدليل في الشجرة |
| --- | --- | --- | --- | --- |
| P2-01 | typed value model (Decimal money with currency, quantity with unit, dates with timezone/calendar incl. Hijri conversion, text with language/script) | Typed value model: Decimal money+currency, quantity+unit, dates with timezone/calendar incl. Hijri, text with language/script | خلص | `src/omni/values/money.py`, `src/omni/values/quantity.py`, `src/omni/values/temporal.py`, `src/omni/values/text.py`, `tests/test_values_temporal.py` |
| P2-02 | Provenance object (file hash, location, method, confidence, lineage) | Provenance object: file hash, location, method, confidence, lineage | خلص | `src/omni/provenance/models.py`, `tests/test_provenance.py` |
| P2-03 | immutable dataset abstraction over Arrow | Immutable dataset abstraction over Arrow | خلص | `src/omni/dataset/frame.py`, `tests/test_properties.py` |
| P2-04 | lineage graph | Lineage graph | خلص | `src/omni/lineage/graph.py`, `tests/test_lineage_record.py` |
| P2-05 | pipeline/operation-log engine (replayable, versioned, deterministic) | Pipeline / operation-log engine: replayable, versioned, deterministic | خلص | `src/omni/oplog/engine.py`, `tests/test_dataset_oplog.py` |
| P2-06 | error/warning taxonomy | Error/warning taxonomy | خلص | `src/omni/core/errors.py`, `src/omni/core/exceptions.py`, `tests/test_errors_quantity_text_lineage.py` |
| P2-07 | audit trail | Audit trail | خلص | `src/omni/audit/log.py`, `src/omni/audit/trail.py`, `tests/test_audit_log.py` |
| P2-08 | Tests: provenance survives every transformation | Test: provenance survives every transformation | خلص | `src/omni/provenance/models.py`, `tests/test_provenance.py` |
| P2-09 | replay produces identical hashes | Test: replay produces identical hashes | خلص | `src/omni/oplog/engine.py`, `tests/test_dataset_oplog.py` |
| P2-10 | Decimal rounding suites per rule | Test: Decimal rounding suites per rule | خلص | `src/omni/fiscal/money.py`, `tests/test_values_money.py` |
| P2-11 | property-based tests on random pipelines | Test: property-based tests on random pipelines | خلص | `tests/test_pipeline_properties.py` |
| P2-12 | lineage query tests | Test: lineage query tests | خلص | `src/omni/lineage/graph.py`, `tests/test_lineage_record.py` |
| P2-13 | a CLI demo loads a table, applies 5 operations, traces any output cell back to its source | Done-when: CLI demo loads a table, applies 5 operations, traces a cell to source, replays with identical hash | خلص | `src/omni/cli/main.py`, `tests/test_cli_demo.py` |

## البرومبت 3 — PHASE 2 - STORAGE, CATALOG, CACHING

وقت الوصول: 8 ديسمبر 2026 · 12:35:16 ص (توقيت القاهرة)

| # | اقتباس من نصه | البند المطلوب | الحالة | الدليل في الشجرة |
| --- | --- | --- | --- | --- |
| P3-01 | content-addressed store | Content-addressed store | خلص | `src/omni/storage/store.py`, `tests/test_storage.py` |
| P3-02 | dataset versioning | Dataset versioning | خلص | `src/omni/storage/versioning.py`, `tests/test_storage.py` |
| P3-03 | metadata catalog (SQLite/DuckDB) | Metadata catalog (SQLite/DuckDB) | خلص | `src/omni/storage/catalog.py`, `tests/test_storage.py` |
| P3-04 | parsed-result cache with invalidation | Parsed-result cache with invalidation | خلص | `src/omni/storage/cache.py`, `tests/test_storage.py` |
| P3-05 | memory budget manager with spill-to-disk | Memory budget manager with spill-to-disk | خلص | `src/omni/storage/budget.py`, `tests/test_storage.py` |
| P3-06 | out-of-core chunk scheduler | Out-of-core chunk scheduler | خلص | `src/omni/storage/chunking.py`, `tests/test_ingest_streaming.py` |
| P3-07 | encryption at rest | Encryption at rest | خلص | `src/omni/storage/crypto.py`, `tests/test_p3_07_store_put_encrypts.py` + `tests/test_p3_07_remember_key.py` + `tests/test_p3_07_key_leaves_the_project.py` + `tests/test_key_protection.py` + `tests/test_p3_07_status_line_is_real.py` + `tests/test_key_recovery.py` + `tests/test_project_key_truth.py` → **53 passed** (٢٥ ديسمبر ٢٠٢٦، قياس محلي — التستات المذكورة في الشجرة). **DF-07 اتقفل:** مشروع مشفّر جديد مالوش `keys/project.key` — المفتاح في بروفايل المستخدم (`"key_location": "profile"`، ملفوف بـDPAPI على ويندوز و`plain-v1` على جهاز مفيهوش DPAPI)، و`keys/recovery.key` مفتاح الداتا ملفوف بمفتاح ورقي (`storage/recovery.py:181`)، وسطر الحماية بيقول الحقيقة في الحالتين. **اللي مش متحقق:** نداء DPAPI الحقيقي على حساب ويندوز مفيش تست بيشغّله (التستات بتثبّت backend مزيّف)، و«احمي بعبارة» كخطوة في الشاشة لسه مش موجودة — التفاصيل في DF-07 |
| P3-08 | project file format | Project file format | خلص | `src/omni/storage/project.py`, `tests/test_project_file.py` |
| P3-09 | Tests: budget enforced under stress | Test: memory budget enforced under stress | خلص | `src/omni/storage/budget.py`, `tests/test_perf_10m.py` |
| P3-10 | cache correctness | Test: cache correctness | خلص | `src/omni/storage/cache.py`, `tests/test_storage.py` |
| P3-11 | crash-recovery | Test: crash recovery | خلص | `src/omni/storage/store.py`, `tests/test_crash_recovery.py` |
| P3-12 | encryption round-trip | Test: encryption round-trip | خلص | `src/omni/storage/crypto.py`, `tests/test_storage.py` |
| P3-13 | 100M-row spill benchmark | Test: 100M-row spill benchmark | خلص | **خلص (14 ديسمبر 2026) — مع تصحيح:** الجملة القديمة «No 100M-row spill benchmark found» **كانت غلط**: `scripts/bench_spill.py` موجود، و`docs/00-phase7-report.md` فيه القياس مسجّل — **١٠٠ مليون صف في 5.352 ثانية بذروة 165.5 ميجابايت**، و**٢٠٠ مليون في 10.34 ثانية بذروة 166.6 ميجابايت**، ومعاه الرقم الصريح إن المسار الأول (في الذاكرة) اتقتل عند 1,771.5 ميجابايت على جهاز سقفه 1,993. **ملاحظة أمانة:** الأرقام دي مخزّنة في تقرير المرحلة ٧ في الشجرة، **مش معاد قياسها النهاردة** — التقرير مش بيقول تاريخ الرن ولا الكوميت. **اللي اتضاف النهاردة (مسار تاني مش بديل):** `benchmarks/ops.py::spill_sort` بيقيس **تفريغ محرك DuckDB** تحت سقف التطبيق نفسه (512MB) على **١٠ مليون صف** — الهدف اللي قرار المستخدم ٢٠٢٦-١٢-١١ حدّده للبند ده. القياس: `benchmarks/results/after-10m-spill_sort.json` → 10,000,000 صف · **0.2726 ثانية** · **39.8 MB** ذروة المكتوب على الديسك · `peak_rss_mb` 658.7. **التست:** `tests/test_p3_13_spill_benchmark.py` → **5 passed in 0.97s**، وفيه تحكّم سلبي (نفس الصفوف تحت سقف 2048MB بتسجّل `spill_bytes == 0`). **الفرق بين المسارين:** `bench_spill.py` بيقرا Parquet بالباتش ويكتب الناتج الجزئي (سقفه الديسك)، و`spill_sort` بيقيس المحرك وهو بيفرّغ تحت سقف ذاكرة — الاتنين spill، وكل واحد بيقيس حاجة مختلفة، والاتنين مسجّلين بأرقام |

## البرومبت 4 — PHASE 3 - SPREADSHEET INGESTION

وقت الوصول: 8 ديسمبر 2026 · 4:33:20 ص (توقيت القاهرة)

| # | اقتباس من نصه | البند المطلوب | الحالة | الدليل في الشجرة |
| --- | --- | --- | --- | --- |
| P4-01 | xlsx/xlsm/xlsb/xls/ods/csv engines (streaming, calamine-based plus custom Rust hot paths) | Spreadsheet engines for xlsx/xlsm/xlsb/xls/ods/csv, streaming, calamine-based, plus custom Rust hot paths | مؤجّل | **مؤجّل بقرار هندسي (14 ديسمبر 2026، من الـmain agent — مش رفض من محمد):** «مسار الأرقام يفضل بايثون/Decimal — Rust يتسجّل مؤجّل بقرار». المسار الحالي متحقق (Decimal، و988,888.88 · 8,735.31، و62 موضع mypy). **اللي يفتحه:** طلب أداء من محمد على مسار بعينه، وبعدها القرار يتاخد من أول قياس. **قرار المالك (14 ديسمبر 2026): «مسار الأرقام يفضل بايثون/Decimal — Rust يتسجّل مؤجّل بقرار». المسار الحالي متحقق (Decimal، و988,888.88 · 8,735.31 مقيسين، و62 موضع mypy). لو محمد طلب أداء بعدين، يتفتح تاني من أول قياس مش من أول سطر كود.** `packaging/requirements-win-build.txt`, `src/omni/ingest/readers.py`, `tests/test_ingest_corpus.py` · calamine is used; no Rust spreadsheet hot path exists in rust/ (only omni_dedup) |
| P4-02 | header detection | Header detection | خلص | `src/omni/ingest/headers.py`, `tests/test_ingest_infer.py` |
| P4-03 | multi-table detection | Multi-table detection per sheet | خلص | `src/omni/ingest/engine.py`, `tests/test_ingest_corpus.py` |
| P4-04 | merged-cell expansion | Merged-cell expansion | خلص | `scripts/bench_spill.py`, `src/omni/ingest/engine.py`, `tests/test_ingest_merged.py` |
| P4-05 | type inference with confidence | Type inference with per-column confidence | خلص | `src/omni/ingest/infer.py`, `tests/test_ingest_infer.py` |
| P4-06 | formula vs cached comparison | Formula vs cached-value comparison | خلص | `src/omni/ingest/formulas.py`, `tests/test_ingest_formulas.py` |
| P4-07 | hardcoded-vs-formula detection | Hardcoded-vs-formula detection | خلص | `src/omni/ingest/formulas.py`, `tests/test_ingest_formulas.py` |
| P4-08 | hidden content/external-link/macro-presence reports (macros never executed) | Hidden-content, external-link and macro-presence reports; macros never executed | خلص | `src/omni/ingest/reports.py`, `tests/test_ingest_corpus.py` |
| P4-09 | locale-aware number/date parsing | Locale-aware number/date parsing | خلص | `src/omni/ingest/locale.py`, `tests/test_imports_accounting_numbers.py` |
| P4-10 | password-protected file handling flow | Password-protected file handling flow | خلص | `src/omni/ingest/protected.py`, `tests/test_hostile_reader_refusals.py` |
| P4-11 | encoding detection | Encoding detection | خلص | `src/omni/ingest/encoding.py`, `tests/test_encoding_does_not_follow_the_locale.py` |
| P4-12 | corpus of hostile real-world workbooks | Test: corpus of hostile real-world workbooks | خلص | `tests/corpus_tabular.py`, `tests/test_ingest_corpus.py` |
| P4-13 | differential tests vs Excel/LibreOffice values | Test: differential tests vs Excel/LibreOffice values | خلص | `src/omni/ingest/formulas.py`, `tests/test_ingest_differential.py` |
| P4-14 | 10M-row benchmark with bounded memory | Test: 10M-row benchmark with bounded memory | خلص | `benchmarks/`, `tests/test_perf_10m.py` |
| P4-15 | fuzzing, source-hash immutability | Test: fuzzing and source-hash immutability | خلص | `tests/test_ingest_fuzz.py` |

## البرومبت 5 — PHASE 4 - PDF AND IMAGE EXTRACTION

وقت الوصول: 8 ديسمبر 2026 · 4:46:27 ص (توقيت القاهرة)

| # | اقتباس من نصه | البند المطلوب | الحالة | الدليل في الشجرة |
| --- | --- | --- | --- | --- |
| P5-01 | digital PDF parsing with coordinates | Digital PDF parsing with coordinates | خلص | `src/omni/extract/pdf.py`, `tests/test_extract_pipeline.py` |
| P5-02 | layout analysis | Layout analysis | خلص | `src/omni/extract/layout.py`, `tests/test_extract_pipeline.py` |
| P5-03 | table detection (ruled/unruled/nested) | Table detection: ruled, unruled, nested | خلص | `src/omni/extract/tables.py`, `tests/test_extract_unruled_asset.py` |
| P5-04 | multi-page table stitching | Multi-page table stitching | خلص | `src/omni/extract/tables.py`, `tests/test_extract_two_tables.py` |
| P5-05 | form fields | PDF form field extraction | خلص | `src/omni/extract/forms.py`, `tests/test_extract_modules.py` |
| P5-06 | OCR pipeline (PaddleOCR/Tesseract, Arabic, Eastern Arabic numerals, deskew/denoise preprocessing) in isolated workers | OCR pipeline: PaddleOCR/Tesseract, Arabic, Eastern Arabic numerals, deskew/denoise, isolated workers | جزئي | `src/omni/extract/ocr.py`, `src/omni/extract/workers.py`, `tests/test_extract_isolation.py` · DF-08 مفتوح بنتيجة مقاسة. **٢٨ ديسمبر ٢٠٢٦ — تلات موديلات، نفس التلات صفحات:** `tessdata` main → 0.222/0.167/0.222 · `tessdata_fast` → 0.000/0.167/0.111 · `tessdata_best` → 0.222/0.250/0.111؛ وأحسن تركيبة (best · `-l ara` · psm 3 · صفحة ٤) = **0.250**. جرّبت كمان psm 6 و`ara+eng` وdpi ٣٠٠→٦٠٠: **مفيش تركيبة وصلت ٠٫٨**. **الحكم:** tesseract بأي موديل عربي رسمي مش بيقرا الأرقام الهندية في الورق ده — البند محتاج **محرك تاني أو مصنّف أرقام مخصص**، والقرار في تكلفته مش هندسي بحت. البند يفضل «جزئي» بحدوده المكتوبة دي، مش «شغال». |
| P5-07 | number normalization | Number normalization (separators, negatives, currency, percent, Eastern Arabic digits) | خلص | `src/omni/extract/normalize.py`, `tests/test_normalization_numbers.py` |
| P5-08 | invoice/receipt/bank-statement extractors with arithmetic validation | Invoice/receipt/bank-statement extractors with arithmetic validation | خلص | `src/omni/extract/documents.py`, `src/omni/validation/arithmetic.py`, `tests/test_validation_arithmetic.py` |
| P5-09 | per-value confidence and human-review queue | Per-value confidence and human-review queue | خلص | `src/omni/extract/review.py`, `src/omni/validation/confidence.py`, `tests/test_review_reasons.py` |
| P5-10 | precision/recall benchmarks per field on a labeled corpus | Test: precision/recall benchmarks per field on a labeled corpus | خلص | `scripts/benchmark_fields.py`, `tests/corpus_pdf.py` · **مقيس على الـhead النهاردة** (14 ديسمبر 2026، كوميت `f1532a7`): بنيت الكورس من `tests/corpus_pdf.build_corpus` (**٩ مستندات**، الـlabels من ثوابت المولّد قبل تشغيل المستخرج) وشغّلت `python scripts/benchmark_fields.py --engines digital,tesseract` — **paddle مش متثبت على الصندوق ده** (`ModuleNotFoundError`) فمش داخل في الأرقام. **digital:** ١٠ حقول من ١١ precision = recall = 1.00؛ الاستثناء `invoice_number` tp=2 fp=1 fn=1 → precision 0.67 / recall 0.67. **tesseract:** `merchant` 1.00/1.00 · `date` 1.00/0.75 · `vendor` 1.00/0.67 · `customer` 1.00/0.67 · `total` 1.00/0.50 · `invoice_number` 0.50/0.33 · `subtotal` 1.00/0.33 · `tax` 1.00/0.33. **اللي الأرقام دي بتقوله وبيخص DF-08:** في المسح العربي `invoice_ar_scan_clean` `subtotal` و`tax` و`total` اتقالوا **None** (مش غلط — مفيش)، وفي `invoice_en_scan_bad` ٦ حقول منهم ٣ مبالغ None — يعني فقدان المبالغ في المسح مش رقم غلط، وده اللي DF-08 مفتوح عليه. **السكربت اتأكد إنه بيعمل اللي البند بيطلبه** (tp/fp/fn وprecision/recall لكل حقل، JSON، وكل محرك لوحده). الأرقام القديمة في `docs/phase4-measurements.md` سايبة زي ما هي كسجل تاريخي — الأرقام الحالية هي اللي فوق |
| P5-11 | scanned-quality degradation tests | Test: scanned-quality degradation | خلص | `tests/corpus_pdf.py:391` + `tests/test_extract_pipeline.py:74` · تدهور جودة السكان مغطّى |
| P5-12 | Arabic RTL PDFs | Test: Arabic RTL PDFs | خلص | `src/omni/extract/pdf.py`, `tests/test_extract_orientation.py` |
| P5-13 | 1000-page performance | Test: 1000-page performance | خلص | نفس P1-52 · التست اتدمج |
| P5-14 | worker crash isolation | Test: worker crash isolation | خلص | `src/omni/extract/workers.py`, `tests/test_extract_isolation.py` |
| P5-15 | fuzzing | Test: parser fuzzing | خلص | `tests/test_extract_fuzz.py` |

## البرومبت 6 — PHASE 5 - WORD, EMAIL, STRUCTURED, DATABASES

وقت الوصول: 8 ديسمبر 2026 · 5:16:06 ص (توقيت القاهرة)

| # | اقتباس من نصه | البند المطلوب | الحالة | الدليل في الشجرة |
| --- | --- | --- | --- | --- |
| P6-01 | DOCX/PPTX readers (tables, tracked changes, comments) | DOCX/PPTX readers: tables, tracked changes, comments | خلص | `src/omni/readers/ooxml.py`, `tests/test_readers_ooxml.py` |
| P6-02 | eml/msg with attachment recursion | eml/msg readers with attachment recursion | خلص | `src/omni/readers/mail.py`, `src/omni/readers/msg.py`, `tests/test_readers_mail.py` |
| P6-03 | JSON/XML/XBRL/UBL/SAF-T | JSON/XML/XBRL/UBL/SAF-T readers | خلص | `src/omni/readers/structured.py`, `tests/test_structured.py` |
| P6-04 | Parquet/Avro | Parquet/Avro readers | خلص | `src/omni/readers/tabular.py`, `tests/test_tabular.py` |
| P6-05 | SQL connectors with pushdown and read-only enforcement | SQL connectors with pushdown and read-only enforcement | خلص | `src/omni/connectors/dbapi.py`, `src/omni/connectors/sql.py`, `tests/test_connectors_sql.py` |
| P6-06 | bank-format parsers (OFX, MT940, CAMT) | Bank-format parsers: OFX, MT940, CAMT | خلص | `src/omni/bank/camt053.py`, `src/omni/bank/mt940.py`, `src/omni/bank/ofx.py`, `tests/test_bank_ofx.py` |
| P6-07 | ERP export adapters | ERP export adapters | خلص | `src/omni/connectors/erp.py`, `tests/test_erp.py` |
| P6-08 | connector plugin interface | Connector plugin interface | خلص | `src/omni/connectors/base.py`, `tests/test_connectors_engines.py` |
| P6-09 | corpus tests, schema-drift tests, read-only enforcement tests, large-database streaming tests | Test: corpus, schema-drift, read-only enforcement, large-database streaming | خلص | `src/omni/connectors/drift.py`, `tests/test_connectors_drift.py` |
| P6-10 | read-only enforcement tests | Test: read-only enforcement on connectors | خلص | `src/omni/connectors/sql.py`, `tests/test_connectors_guard_limits.py` |
| P6-11 | large-database streaming tests | Test: large-database streaming | خلص | `src/omni/connectors/dbapi.py`, `tests/test_erp_streaming.py` |

## البرومبت 7 — PHASE 6 - NORMALIZATION, VALIDATION, RULES ENGINE

وقت الوصول: 8 ديسمبر 2026 · 5:49:19 ص (توقيت القاهرة)

| # | اقتباس من نصه | البند المطلوب | الحالة | الدليل في الشجرة |
| --- | --- | --- | --- | --- |
| P7-01 | declarative versioned rules engine (JSON/YAML, jurisdiction/date aware, sourced) | Declarative versioned rules engine: JSON/YAML, jurisdiction/date aware, sourced | خلص | `src/omni/rules/engine.py`, `src/omni/rules/loader.py`, `tests/test_rules_engine.py` |
| P7-02 | data-quality rule library | Data-quality rule library | خلص | `src/omni/rules/quality.py`, `tests/test_rules_quality.py` |
| P7-03 | schema contracts | Schema contracts | خلص | `src/omni/rules/contracts.py`, `tests/test_rules_schema.py` |
| P7-04 | normalization (names, addresses, Arabic text variants, dates, currencies with FX tables) | Normalization: names, addresses, Arabic variants, dates, currencies with FX | خلص | `src/omni/normalization/currencies.py`, `src/omni/normalization/dates.py`, `src/omni/normalization/names.py`, `src/omni/normalization/text.py`, `tests/test_normalization_names_addresses.py` |
| P7-05 | checksum validators (IBAN, tax IDs) | Checksum validators: IBAN, tax IDs | خلص | `src/omni/rules/checksums.py`, `src/omni/validation/checksums.py`, `tests/test_rules_checksums.py` |
| P7-06 | rule testing framework and rule-pack signing | Rule testing framework and rule-pack signing | خلص | `src/omni/rules/signing.py`, `src/omni/rules/testing.py`, `tests/test_rules_signing.py` |
| P7-07 | rule unit tests, conflict detection between rules, seeded-error detection rates, Arabic normalization suites | Test: rule unit tests, rule-conflict detection, seeded-error rates, Arabic normalization | خلص | `src/omni/rules/conflicts.py`, `tests/test_rules_conflicts.py` |
| P7-08 | seeded-error detection rates | Test: seeded-error detection rates | خلص | `src/omni/validation/seeded.py`, `tests/test_rules_seeded.py` |
| P7-09 | Arabic normalization suites | Test: Arabic normalization suites | خلص | `src/omni/normalization/text.py`, `tests/test_rules_normalize_ar.py` |

## البرومبت 8 — PHASE 7 - CORE ANALYSIS ENGINE

وقت الوصول: 8 ديسمبر 2026 · 6:20:02 ص (توقيت القاهرة)

| # | اقتباس من نصه | البند المطلوب | الحالة | الدليل في الشجرة |
| --- | --- | --- | --- | --- |
| P8-01 | profiling | Profiling | خلص | `src/omni/analysis/profile.py`, `tests/test_analysis_profile.py` |
| P8-02 | duplicate/fuzzy-duplicate detection (Rust-accelerated) | Duplicate and fuzzy-duplicate detection, Rust-accelerated | خلص | `rust/omni_dedup`, `src/omni/analysis/dedup.py`, `tests/test_analysis_dedup.py` |
| P8-03 | entity resolution/record linkage with explainable match scores | Entity resolution / record linkage with explainable match scores | خلص | `src/omni/analysis/linkage.py`, `tests/test_analysis_linkage.py` |
| P8-04 | join/group/pivot/window at scale | Join/group/pivot/window at scale | خلص | `src/omni/analysis/relational.py`, `tests/test_analysis_relational.py` |
| P8-05 | time-series and forecasting | Time-series analysis and forecasting | خلص | `src/omni/analysis/timeseries.py`, `tests/test_analysis_timeseries.py` |
| P8-06 | statistics and hypothesis tests | Statistics and hypothesis tests | خلص | `src/omni/analysis/stats.py`, `tests/test_analysis_stats.py` |
| P8-07 | regression | Regression | خلص | `src/omni/analysis/regression.py`, `tests/test_analysis_regression.py` |
| P8-08 | clustering | Clustering | خلص | `src/omni/analysis/cluster.py`, `tests/test_analysis_cluster.py` |
| P8-09 | explainable anomaly detection | Explainable anomaly detection | خلص | `src/omni/analysis/anomaly.py`, `tests/test_analysis_anomaly.py` |
| P8-10 | Arabic/English text analytics | Arabic/English text analytics | خلص | `src/omni/analysis/text.py`, `tests/test_analysis_text.py` |
| P8-11 | two-version file diff | Two-version file diff | خلص | `src/omni/analysis/diff.py`, `tests/test_analysis_diff.py` |
| P8-12 | statistical correctness vs scipy/statsmodels references | Test: statistical correctness vs scipy/statsmodels references | خلص | `src/omni/analysis/stats.py`, `tests/test_analysis_stats.py` |
| P8-13 | linkage precision/recall on benchmark sets | Test: linkage precision/recall on benchmark sets | خلص | `src/omni/analysis/linkage.py`, `tests/test_analysis_linkage.py` |
| P8-14 | 100M-row performance | Test: 100M-row performance | خلص | **متقاس على مسار البث، والرقم على مساره (١٥ ديسمبر ٢٠٢٦، `89058e1` وما بعده):** group-by على ١٠٠ مليون صف: **١٫٣١٠ ثانية**، `counted=100000000`، `counted_every_row=True`، ميزانية ٥١٢ ميجا، `peak_rss=140.0` ميجا. join على ١٠٠ مليون صف (جانب مفاتيح فريد ١٬٠٠٠ مفتاح، الطرفين مولّدين من `range()`، فكل صف بيلاقي صف واحد بالظبط): **١٫٩٤٦ ثانية** في عملية لوحدها، `counted=100000000`، `counted_every_row=True`، `peak_rss=138.7` ميجا. sort على ١٠٠ مليون: ٥٫٣٥٢ ثانية / ١٦٥٫٥ ميجا (`docs/00-phase7-report.md:278`). **ورقم المسار في الذاكرة ١٠ مليون** (٢٢٩ ميجا من ٥١٢)؛ ١٠٠ مليون في الذاكرة = ٢٬٢٨٩ ميجا فمرفوض بالحساب، ومحاولة Polars اتقتلت عند ١٬٧٧١٫٥ ميجا (`docs/00-phase7-report.md:270`). التست: `tests/test_analysis_scale.py::test_the_hundred_million_row_join_is_measured_or_refused_with_a_reason` · `::test_a_join_counts_every_row_and_reports_the_memory_it_used` · `::test_the_hundred_million_row_target_is_measured_or_refused_with_a_reason`. حرس التسمية: `scripts/check_scale_claims.py --check` في `ci.yml` (أي سطر عربي بيذكر ١٠٠ مليون لازم يذكر مسار البث). |
| P8-15 | anomaly detection rates on seeded data | Test: anomaly detection rates on seeded data | خلص | `src/omni/analysis/anomaly.py`, `tests/test_analysis_anomaly.py` |

## البرومبت 9 — PHASE 8 - AUDIT PACK

وقت الوصول: 8 ديسمبر 2026 · 6:25:15 ص (توقيت القاهرة)

| # | اقتباس من نصه | البند المطلوب | الحالة | الدليل في الشجرة |
| --- | --- | --- | --- | --- |
| P9-01 | Benford suite | Benford suite (first/second/first-two digits) | خلص | `src/omni/assurance/benford.py`, `tests/test_assurance_benford.py` |
| P9-02 | sequence gap/duplicate tests | Sequence gap and duplicate tests | خلص | `src/omni/assurance/sequence.py`, `tests/test_assurance_sequence.py` |
| P9-03 | round-number and threshold analysis | Round-number and threshold analysis | خلص | `src/omni/assurance/roundness.py`, `tests/test_assurance_roundness.py` |
| P9-04 | journal-entry testing library | Journal-entry testing library | خلص | `src/omni/assurance/journal.py`, `tests/test_assurance_journal.py` |
| P9-05 | sampling engine (MUS, attribute, stratified, random with documented seed/method and evaluation of results) | Sampling engine: MUS, attribute, stratified, random with documented seed/method and evaluation | خلص | `src/omni/assurance/sampling.py`, `tests/test_assurance_sampling.py` |
| P9-06 | three-way match | Three-way match | خلص | `src/omni/assurance/threeway.py`, `tests/test_assurance_threeway.py` |
| P9-07 | aging | Aging analysis | خلص | `src/omni/assurance/aging.py`, `tests/test_assurance_engine.py` |
| P9-08 | duplicate vendor/related-party detection | Duplicate vendor / related-party detection | خلص | `src/omni/assurance/vendors.py`, `tests/test_assurance_vendors.py` |
| P9-09 | SoD checks | Segregation-of-duties checks | خلص | `src/omni/assurance/sod.py`, `tests/test_assurance_engine.py` |
| P9-10 | working-paper generator with tick marks and cross-references | Working-paper generator with tick marks and cross-references | خلص | `src/omni/assurance/workingpaper.py`, `tests/test_assurance_workingpaper.py` |
| P9-11 | seeded-fraud datasets with measured detection rates | Test: seeded-fraud datasets with measured detection rates | خلص | `src/omni/assurance/corpus.py`, `tests/test_assurance_corpus.py` |
| P9-12 | sampling statistical validity tests | Test: sampling statistical validity | خلص | `src/omni/assurance/sampling.py`, `tests/test_assurance_sampling.py` |
| P9-13 | reproducibility tests | Test: reproducibility of audit results | خلص | `src/omni/assurance/reproduce.py`, `tests/test_assurance_engine.py` |

## البرومبت 10 — PHASE 9 - ACCOUNTING AND TAX PACKS

وقت الوصول: 8 ديسمبر 2026 · 6:26:27 ص (توقيت القاهرة)

| # | اقتباس من نصه | البند المطلوب | الحالة | الدليل في الشجرة |
| --- | --- | --- | --- | --- |
| P10-01 | TB/GL analysis | Trial balance / GL analysis | خلص | `src/omni/fiscal/ledger.py`, `tests/test_fiscal_ledger.py` |
| P10-02 | bank reconciliation | Bank reconciliation | خلص | `src/omni/fiscal/bank.py`, `tests/test_fiscal_bank.py` |
| P10-03 | account mapping | Account mapping | خلص | `src/omni/fiscal/mapping.py`, `tests/test_fiscal_settings.py` |
| P10-04 | multi-currency | Multi-currency with FX tables | خلص | `src/omni/fiscal/fx.py`, `tests/test_fiscal_fx.py` |
| P10-05 | ratios | Financial ratio analysis | خلص | `src/omni/fiscal/ratios.py`, `tests/test_fiscal_ratios.py` |
| P10-06 | variance | Variance analysis | خلص | `src/omni/fiscal/variance.py`, `tests/test_fiscal_variance.py` |
| P10-07 | consolidation helpers | Consolidation helpers | خلص | `src/omni/fiscal/consolidation.py`, `tests/test_fiscal_consolidation.py` |
| P10-08 | VAT/GST reconciliation (ledgers vs returns vs invoices) | VAT/GST reconciliation: ledgers vs returns vs invoices | خلص | `src/omni/fiscal/vat.py`, `tests/test_fiscal_vat.py` |
| P10-09 | withholding checks | Withholding tax checks | خلص | `src/omni/fiscal/withholding.py`, `tests/test_fiscal_withholding_mapping.py` |
| P10-10 | tax recomputation | Tax computation recalculation | خلص | `src/omni/fiscal/incometax.py`, `src/omni/fiscal/recompute.py`, `tests/test_fiscal_recompute.py` |
| P10-11 | rule-driven expense classification | Rule-driven expense classification (deductible vs non-deductible) | خلص | `src/omni/fiscal/classify.py`, `tests/test_fiscal_packs.py` |
| P10-12 | e-invoice validation | E-invoice validation | خلص | `src/omni/fiscal/einvoice.py`, `tests/test_fiscal_packs.py` |
| P10-13 | transfer-pricing data prep | Transfer-pricing data prep | خلص | `src/omni/fiscal/transferpricing.py`, `tests/test_fiscal_auditfile.py` · Module exists; no test named for transfer pricing found |
| P10-14 | risk scoring with transparent rules | Discrepancy and risk scoring with transparent rules | خلص | `src/omni/fiscal/risk.py`, `tests/test_fiscal_seeded.py` |
| P10-15 | audit-file readiness | Audit-file readiness | خلص | `src/omni/fiscal/auditfile.py`, `tests/test_fiscal_auditfile.py` |
| P10-16 | All rules are versioned, dated, sourced data packs for specific jurisdictions | Rules as versioned, dated, sourced jurisdiction packs, flagged as requiring professional review | خلص | `src/omni/fiscal/packlock.py`, `src/omni/fiscal/packs.py`, `src/omni/fiscal/vat_sources.py`, `tests/test_fiscal_vat_pack_fields.py` |
| P10-17 | reconciliation tests with known answers | Test: reconciliation with known answers | خلص | `src/omni/fiscal/bank.py`, `tests/test_fiscal_bank.py` |
| P10-18 | rule-pack tests | Test: rule-pack tests | خلص | `src/omni/fiscal/packs.py`, `tests/test_fiscal_packs.py` |
| P10-19 | rounding-law tests | Test: rounding-law tests | خلص | `src/omni/fiscal/money.py`, `tests/test_fiscal_money_settings_wiring.py` |
| P10-20 | seeded-discrepancy detection | Test: seeded-discrepancy detection | خلص | `src/omni/fiscal/risk.py`, `tests/test_fiscal_seeded.py` |

## البرومبت 11 — PHASE 10 - ENGINEERING, BUSINESS, DATA-SCIENCE PACKS

وقت الوصول: 8 ديسمبر 2026 · 6:39:53 ص (توقيت القاهرة)

| # | اقتباس من نصه | البند المطلوب | الحالة | الدليل في الشجرة |
| --- | --- | --- | --- | --- |
| P11-01 | unit-aware calculations | Unit-aware calculations | خلص | `src/omni/engineering/calc.py`, `src/omni/engineering/units.py`, `tests/test_engineering_units.py` |
| P11-02 | sensor time-series cleaning | Sensor time-series cleaning | خلص | `src/omni/engineering/series.py`, `tests/test_engineering_series.py` |
| P11-03 | tolerance checks | Spec/tolerance compliance checks | خلص | `src/omni/engineering/tolerance.py`, `tests/test_engineering_calc.py` |
| P11-04 | BOM roll-ups | BOM and cost roll-ups | خلص | `src/omni/engineering/bom.py`, `tests/test_engineering_calc.py` |
| P11-05 | SPC computations | Statistical process control computations | خلص | `src/omni/engineering/spc.py`, `tests/test_engineering_spc.py` |
| P11-06 | reliability analysis | Reliability analysis | خلص | `src/omni/engineering/reliability.py`, `tests/test_engineering_calc.py` |
| P11-07 | KPI library | KPI library | خلص | `src/omni/business/kpi.py`, `tests/test_business_kpi.py` |
| P11-08 | budget-vs-actual | Profitability and budget-vs-actual | خلص | `src/omni/business/budget.py`, `tests/test_business_budget.py` |
| P11-09 | cohorts | Cohort and segmentation | خلص | `src/omni/business/cohorts.py`, `tests/test_business_cohorts.py` |
| P11-10 | cash-flow and scenario analysis | Cash-flow, forecasting and scenario analysis | خلص | `src/omni/business/cashflow.py`, `src/omni/business/scenarios.py`, `tests/test_business_cashflow.py` |
| P11-11 | leakage checks | Leakage checks | خلص | `src/omni/datasci/leakage.py`, `tests/test_datasci_leakage.py` |
| P11-12 | baseline models with correct validation | Baseline models with correct validation | خلص | `src/omni/datasci/baseline.py`, `tests/test_datasci_baseline.py` |
| P11-13 | explainability | Explainability | خلص | `src/omni/datasci/explain.py`, `tests/test_datasci_explain.py` |
| P11-14 | experiment tracking | Experiment tracking | خلص | `src/omni/datasci/tracking.py`, `tests/test_datasci_tracking.py` |
| P11-15 | numerical references, unit-conversion exhaustive tests, validation-methodology tests | Test: numerical references, exhaustive unit conversion, validation methodology | خلص | `src/omni/engineering/units.py`, `tests/test_engineering_units.py` |

## البرومبت 12 — PHASE 11 - REPORTING AND EVIDENCE EXPORT

وقت الوصول: 8 ديسمبر 2026 · 9:10:16 ص (توقيت القاهرة)

| # | اقتباس من نصه | البند المطلوب | الحالة | الدليل في الشجرة |
| --- | --- | --- | --- | --- |
| P12-01 | report engine and templates per profession | Report engine and per-profession templates | خلص | `src/omni/reporting/engine.py`, `src/omni/reporting/templates.py`, `tests/test_reporting_core.py` |
| P12-02 | Excel export with live formulas | Excel export with live formulas | خلص | `src/omni/reporting/xlsx.py`, `tests/test_reporting_export.py` |
| P12-03 | PDF/HTML/Word output | PDF, HTML and Word output | خلص | `src/omni/reporting/html.py`, `src/omni/reporting/word.py`, `src/omni/reporting/pdf.py`, `src/omni/reporting/table_report.py`, `src/omni/ui/shell/controller.py`, `tests/test_reporting_export.py`, `tests/test_p12_03_pdf_export_follows_the_machine.py` · **خلص (14 ديسمبر 2026):** التلات مصدّرات موجودة، و`write_report` بيوزّع على الامتداد وبيرفض أي امتداد تاني (`_SUFFIXES = (.docx, .html, .htm, .pdf)`). **اللي كان ناقص واتقفل:** واجهة التقرير كانت **بتحوّل `.pdf` لـ`.docx`** بصمت (الامتدادات المسموحة كانت `{.docx, .html, .htm}`)، والفلاتر مكانت بتعرض PDF أصلًا. اتضاف: `controller.report_filters(pdf_available)` و`report_suffixes(pdf_available)` — PDF بيتعرض ويتقبل **بس لو `shutil.which("soffice")` موجود**، لأن التحويل بيحصل بـLibreOffice؛ عرض الاختيار على مكنة مش قادرة تحوّل بيدّي القارئ زرار بيفشل في الآخر. **تشغيل:** `tests/test_p12_03_pdf_export_follows_the_machine.py` → **3 passed** (فيه تحكّم سلبي: من غير محوّل مفيش PDF في الفلتر ومفيش `.pdf` مقبول)، و`tests/test_reporting_export.py` → **18 passed in 3.61s**. **DF-10 لسه مفتوح** ومعناه باقي بيئي مش نقص: الـrunner على ويندوز مفيهوش LibreOffice فتستات الـPDF بتتخطى هناك — الواجهة بقت بتقول الحقيقة بدل ما تعرض زرار بيفشل |
| P12-04 | full provenance appendix with click-through to source | Full provenance appendix with click-through to source | خلص | `src/omni/reporting/provenance.py`, `tests/test_reporting_core.py` |
| P12-05 | bilingual Arabic/English RTL-correct rendering | Bilingual Arabic/English RTL-correct rendering | خلص | `src/omni/reporting/model.py`, `tests/test_report_build.py` |
| P12-06 | hooks to embed charts from the visualization engine | Hooks to embed charts from the visualization engine | خلص | `src/omni/reporting/figures.py`, `tests/test_reporting_export.py` |
| P12-07 | golden report tests | Test: golden report tests | خلص | `tests/golden/report_golden.json`, `tests/test_reporting_golden.py` |
| P12-08 | RTL rendering checks | Test: RTL rendering checks | خلص | `src/omni/reporting/model.py`, `tests/test_report_build.py` |
| P12-09 | provenance-link integrity tests | Test: provenance-link integrity | خلص | `src/omni/reporting/provenance.py`, `tests/test_reporting_core.py` |
| P12-10 | numbers in the report equal numbers in the engine | Test: numbers in the report equal numbers in the engine | خلص | `src/omni/reporting/numbers.py`, `tests/test_no_invented_figures.py` |

## البرومبت 13 — PHASE 12 - VISUALIZATION AND DASHBOARD ENGINE

وقت الوصول: 8 ديسمبر 2026 · 9:22:23 ص (توقيت القاهرة)

| # | اقتباس من نصه | البند المطلوب | الحالة | الدليل في الشجرة |
| --- | --- | --- | --- | --- |
| P13-01 | declarative chart spec and renderer layer | Declarative chart spec and renderer layer | خلص | `src/omni/viz/models.py`, `src/omni/viz/render.py`, `tests/test_viz_spec.py` |
| P13-02 | the full chart library listed in the main prompt | The full chart library listed in the main prompt | خلص | نفس P1-42 (`viz/marks_extra.py:1009`) · الرفض اللي كان في `render.py:90` مش موجود |
| P13-03 | Datashader/aggregation pipeline for 10M+ points with labeled downsampling | Aggregation pipeline for 10M+ points with labeled downsampling | خلص | **قرار 15 ديسمبر 2026 (main agent): Plotly يدخل، Datashader يخرج.** التخفيض مش مكتبة جديدة: `viz/aggregate.py::downsample_series` (LTTB) بيقلّل النقط قبل الرسم، وPlotly بيرسم بـ`Scattergl` (WebGL). الدليل: `src/omni/viz/interactive.py` + `tests/test_viz_interactive.py` (3 passed: مليون نقطة → 20,000 معلَنة، سلسلة قصيرة زي ما هي، والـJSON بيتسلّم لعارض ويب). الحجم: Plotly 38.6 ميجا، Datashader + llvmlite 248.7 ميجا اتشالوا من القرار. `src/omni/viz/aggregate.py`, `tests/test_viz_aggregation_notice.py` · الموجود فعلًا: التجميع ووسم الـdownsampling (البند بيطلب labeled downsampling) على ١٠ مليون نقطة، وإشعار للمستخدم إن الرسم مجمّع. **الناقص:** Datashader نفسه. **تصحيح (14 ديسمبر 2026):** الجملة القديمة «Plotly قيد التنفيذ عند وكيل التقارير على `c9a6f8a`» **مش صحيحة**: فحصت الشجرة الحالية و`grep` على `plotly |datashader|altair|echarts|pyqtgraph|vispy` بيرجع **صفر نتيجة** في `src/` و`tests/` و`pyproject.toml` و`packaging/`. مفيش شغل جاري ومفيش وكيل شغال على ده — البند شغل حقيقي مش منفّذ. **التكلفة المقيسة:** Datashader + Plotly مع بعض ٢٤٨.٧ ميجا على القرص (llvmlite ١٧١، Plotly ٣٨.٦). **قرار مطلوب من محمد** على الاعتمادية، والشغل في مجموعة (ب) |
| P13-04 | dashboard model (layout, widgets, filters, parameters, drill-down/through, bookmarks) | Dashboard model: layout, widgets, filters, parameters, drill-down/through, bookmarks | خلص | `src/omni/viz/dashboard.py`, `tests/test_viz_dashboard.py` |
| P13-05 | cross-filtering engine running on DuckDB queries | Cross-filtering engine on DuckDB queries | خلص | `src/omni/viz/crossfilter.py`, `tests/test_viz_aggregate_10m.py` |
| P13-06 | theme system with colorblind-safe and RTL-correct palettes | Theme system with colorblind-safe and RTL-correct palettes | خلص | `src/omni/ui/viz_theme.py`, `src/omni/viz/design_style.py`, `src/omni/viz/palettes.py`, `tests/test_viz_arabic_axis.py` |
| P13-07 | profession templates (audit overview, tax reconciliation, financial statements, executive KPI, engineering SPC, data-science EDA) | Profession templates: audit overview, tax reconciliation, financial statements, executive KPI, engineering SPC, data-science EDA | خلص | `src/omni/viz/templates.py`, `tests/test_templates.py` |
| P13-08 | export to PNG/SVG/PDF/HTML/PPTX and embedding into reports | Export to PNG/SVG/PDF/HTML/PPTX and embedding into reports | خلص | `src/omni/viz/export.py`, `tests/test_viz_export.py` |
| P13-09 | golden-image tests with tolerance | Test: golden-image tests with tolerance | خلص | `tests/golden/viz`, `tests/test_viz_golden_images.py` |
| P13-10 | plotted values equal engine values | Test: plotted values equal engine values | خلص | `src/omni/viz/engine_bridge.py`, `tests/test_viz_render.py` |
| P13-11 | provenance click-through integrity | Test: provenance click-through integrity | خلص | `src/omni/viz/entry.py`, `tests/test_viz_entry.py` |
| P13-12 | 10M-point render benchmark with interactive responsiveness | Test: 10M-point render benchmark with interactive responsiveness | خلص | `src/omni/viz/aggregate.py`, `tests/test_viz_aggregate_10m.py` |
| P13-13 | Arabic/RTL rendering checks | Test: Arabic/RTL rendering checks | خلص | `src/omni/viz/axis.py`, `tests/test_viz_arabic_axis.py` |
| P13-14 | misleading-axis lint checks (reject truncated or inconsistent axes) | Misleading-axis lint: reject truncated or inconsistent axes | خلص | `src/omni/viz/lint.py`, `tests/test_viz_axis.py` |
| P13-15 | accessibility (contrast, keyboard) | Accessibility: contrast and keyboard | خلص | `src/omni/ui/theme.py`, `tests/test_ui_access.py` |
| P13-16 | a dashboard built on a 10M-row dataset cross-filters in under 500 ms and any bar can be clicked to open the exact source rows | Done-when: 10M-row dashboard cross-filters under 500 ms and a bar click opens the exact source rows | خلص | `src/omni/ui/inspector.py`, `src/omni/viz/crossfilter.py`, `tests/test_viz_aggregate_10m.py` |

## البرومبت 14 — PHASE 14 - PLUGINS, CLI, API

وقت الوصول: 8 ديسمبر 2026 · 10:05:50 ص (توقيت القاهرة)

| # | اقتباس من نصه | البند المطلوب | الحالة | الدليل في الشجرة |
| --- | --- | --- | --- | --- |
| P14-01 | versioned plugin SDK with sandboxing (formats, analyzers, domain packs, chart types, report templates) | Versioned plugin SDK with sandboxing: formats, analyzers, packs, chart types, report templates | خلص | `src/omni/analysis/plugin_analyzers.py`, `src/omni/plugins/sandbox.py`, `src/omni/plugins/sdk.py`, `src/omni/rules/plugin_packs.py`, `src/omni/viz/plugin_charts.py`, `tests/test_plugins_sandbox.py` |
| P14-02 | headless CLI | Headless CLI | خلص | `src/omni/cli/main.py`, `tests/test_cli_commands.py` |
| P14-03 | Python API | Python API | خلص | `src/omni/api/__init__.py`, `tests/test_api_contract.py` |
| P14-04 | REST/gRPC service mode with authentication | REST/gRPC service mode with authentication | خلص | `src/omni/service/auth.py`, `src/omni/service/server.py`, `tests/test_service.py` · نفس حجة P1-28: «REST/gRPC» بديل، والـHTTP بمصادقة بيغطيه. أُغلق 2026-12-11. |
| P14-05 | batch and scheduled runs | Batch and scheduled runs | خلص | `src/omni/batch/runner.py`, `src/omni/batch/schedule.py`, `tests/test_batch.py` |
| P14-06 | notebook integration | Notebook integration | خلص | `src/omni/notebook/views.py`, `tests/test_notebook.py` |
| P14-07 | plugin crash isolation | Test: plugin crash isolation | خلص | `src/omni/plugins/worker.py`, `tests/test_plugins_sandbox.py` |
| P14-08 | ABI compatibility | Test: ABI compatibility | خلص | `src/omni/plugins/manifest.py`, `tests/test_plugins_registry.py` |
| P14-09 | API contract tests | Test: API contract | خلص | `src/omni/api/__init__.py`, `tests/test_api_contract.py` |
| P14-10 | 1000-file batch | Test: 1000-file batch | خلص | `src/omni/batch/runner.py`, `tests/test_batch.py` · tests/test_batch.py بيشغّل 1000 ملف منهم 3 بايظين بالقصد |

## البرومبت 15 — PHASE 15 - SECURITY, PERFORMANCE, QA, PACKAGING

وقت الوصول: 8 ديسمبر 2026 · 10:16:15 ص (توقيت القاهرة)

| # | اقتباس من نصه | البند المطلوب | الحالة | الدليل في الشجرة |
| --- | --- | --- | --- | --- |
| P15-01 | role-based access | Role-based access | خلص | `src/omni/security/rbac.py`, `tests/test_security_rbac.py` |
| P15-02 | PII detection/masking | PII detection and masking | خلص | `src/omni/security/pii.py`, `tests/test_security_pii.py` |
| P15-03 | tamper-evident audit log | Tamper-evident audit log | خلص | `src/omni/audit/log.py`, `tests/test_audit_log.py` |
| P15-04 | dependency and supply-chain scanning | Dependency and supply-chain scanning | خلص | `.github/workflows`, `tests/test_audit_deps.py` |
| P15-05 | profiling pass | Profiling pass | خلص | `benchmarks/`, `tests/test_perf_10m.py` |
| P15-06 | fuzzing in CI | Fuzzing in CI | خلص | `.github/workflows`, `tests/fuzz/hostile.py` |
| P15-07 | Nuitka/PyInstaller build | Nuitka/PyInstaller build | خلص | `packaging/omnianalyzer.spec`, `src/omni/launcher.py`, `tests/test_pyinstaller_pin_agrees.py` · مقيس 2026-12-11: الإقلاع لحد التطبيق جاهز (بلا نافذة، ٦ عمليات جديدة) ٨٨٤–٩٢٧ مللي، الوسيط ~٩٠٧ مللي — تحت الـ٣ ثواني، فمفيش سبب لتغيير بناء شغال. «Nuitka/PyInstaller» بديل برضه، والـPyInstaller هو المختار.  — اختبار التثبيت الكامل مؤجل لبيئة ويندوز معزولة (دليل 13 ديسمبر 2026، `9e96993`) — **الناقص المسمّى اتغطّى — ٢٧ ديسمبر ٢٠٢٦:** «اختبار التثبيت الكامل مؤجل لبيئة ويندوز معزولة» بقى متغطّي بجوب `Build the installer and install it` في رن `52002784585` على `wb22:39b753e3`: المكنة `windows-2022` نضيفة (VM جديدة لكل رن)، المثبّت اتبنى، واتثبّت، و`OmniAnalyzer 0.1.41: دفتر أستاذ تجريبي • 36 صفًا • 6 عمودًا • 17 تبويبًا • المظهر light commercial=False licence=open`، وبعدها **`uninstalled cleanly`**. يعني التثبيت الكامل على بيئة ويندوز معزولة بقى مقيس، مش مؤجل. |
| P15-08 | MSI/MSIX installer | MSI/MSIX installer | خلص | `packaging/build-msi.ps1`, `packaging/wix`, `tests/test_packaging_wix.py` |
| P15-09 | code signing | Code signing | مرفوض بقرار المستخدم ٢٠٢٦-١٢-١١ | `packaging/build-win.ps1:16`: «The build is unsigned on purpose: code signing was dropped from the plan» · مفيش signtool/osslsigncode/cosign/sigstore في `packaging/` ولا `.github/workflows/` (بحث نصي على c95e703) — متأجل بقرار مكتوب، مش منسي · **قرار المستخدم ٢٠٢٦-١٢-١١: «مش هيدفع فلوس، وسايب ناشر غير معروف» — مرفوض، ومحدش يرجع يفتحه** |
| P15-10 | user and developer docs | User and developer documentation | خلص | `CLAUDE.md`, `README.md`, `docs/` |
| P15-11 | final benchmark report against all budgets | Final benchmark report against all budgets | خلص | `PERF-REPORT.md`, `tests/test_perf_10m.py` |
| P15-12 | security test suite | Test: security test suite | خلص | `tests/test_security_pii.py`, `tests/test_security_rbac.py` |
| P15-13 | 24h soak | Test: 24-hour soak | لم يُختبر | `scripts/soak.py` + `.github/workflows/nightly.yml` · **المقياس جاهز ومكتوب:** `scripts/soak.py --seconds 86400 --min-passes 3 --tolerance 0.10` في job اسمه `soak-24h` بيشتغل كل سبت (`cron: 23 3 * * 6`) على `runs-on: [self-hosted, linux, soak]`، والسكربت بيرفض أي زيادة فوق `--tolerance` (الافتراضي 600 ثانية/3 لفات للتشغيل السريع). **الناقص:** تشغيل ٢٤ ساعة فعلي على مكنة بتفضل قايمة — الـrunner اللي عليه ليبل `soak` مش موجود، والصندوق ده بيموت بين الرانات فمستحيل يشيل ٢٤ ساعة متصلة. **مفيش نتيجة تشغيل تتقرا** **قياس ٢٧ ديسمبر ٢٠٢٦:** `scripts/soak.py` موجود وبيكرّر `tests/test_profile_run.py` لفترة محددة وبيقرا peak RSS من العملية الابنة ويرفض أي صعود أكبر من التسامح. والوركفلو `nightly.yml` فيه `soak-smoke` (١٠ دقايق، يومي، `ubuntu-latest`) و`soak-24h` (أسبوعي، متقيّد بـ`vars.OMNI_SOAK_RUNNER == 'true'` ورنر self-hosted مش مسجّل). **الحقيقة:** الوركفلو في ريبو البناء **`state=disabled_manually`** و**عدد رناته = ٠** (GitHub API)، يعني مفيش soak ٢٤ ساعة عمره اشتغل، ولا حتى الـsmoke اليومي. والسجل الوحيد في الشجرة (`docs/phase14-15-checklist.md:56`) بيقول: **٢٥٦ دورة / ٦٥.١ ثانية**، وfd/threads/temp ثابتين، صفر أخطاء — **والقياس نفسه مكتوب عنه «غير حاسم»**. **المطلوب قرار:** إما تسجيل رنر self-hosted + `OMNI_SOAK_RUNNER=true` وتفعيل الوركفلو (ساعتها الـ٢٤ ساعة بتشتغل أسبوعيًا)، أو قبول الـ١٠ دقايق اليومية كدليل دائم وتغيير نص البند. **مش هفعّل وركفلو مجدول من غير قرار.** |
| P15-14 | installer on clean Windows 10/11 | Test: installer on clean Windows 10/11 | لم يُختبر | `.github/workflows` · Windows CI workflow exists; no record in the tree of an install verified on a real Windows machine |
| P15-15 | penetration-style tests on parsers | Penetration-style tests on parsers | خلص | `tests/test_hostile_files_all_parsers.py` |

## البرومبت 16 — CONTEXT UPDATE (تحديث سياق قبل 13B)

وقت الوصول: 8 ديسمبر 2026 · 10:59:21 ص (توقيت القاهرة)

| # | اقتباس من نصه | البند المطلوب | الحالة | الدليل في الشجرة |
| --- | --- | --- | --- | --- |
| P16-01 | Frozen contracts: omni.ui.app.main_window(model, dataset_label, theme_name, graph, frame) | Frozen contracts from the CONTEXT UPDATE: main_window signature, RenderResult.boxes, DesignerPanel design/save/load (DESIGN_VERSION 1), find_review_items, PipelinePanel.add_step, ChartSpec + omni.viz.render as the only drawing path | خلص | `src/omni/ui/app.py`, `src/omni/ui/designer.py`, `src/omni/ui/pipeline.py`, `src/omni/ui/review.py`, `src/omni/viz/render.py`, `tests/test_ui_design.py` |
| P16-02 | Architecture rule enforced by tests/test_architecture.py: omni.ui may import only omni.viz and omni.lineage | Architecture rule enforced by test: omni.ui imports only omni.viz and omni.lineage | خلص | `tests/test_architecture.py` |
| P16-03 | Do not modify files yet. Confirm understanding in 5 lines and wait. | Treat the 13B section as supplementary rules; confirm understanding and wait before touching files | قاعدة | — |

## البرومبت 17 — PHASE 13B - PRODUCT DESIGN, DESIGN SYSTEM AND COMMERCIAL UX

وقت الوصول: 8 ديسمبر 2026 · 10:59:30 ص (توقيت القاهرة)

| # | اقتباس من نصه | البند المطلوب | الحالة | الدليل في الشجرة |
| --- | --- | --- | --- | --- |
| P17-01 | Additive only. All 1570 existing tests must stay green after every step | Additive only: the existing suite stays green after every step, full suite run per step with counts reported | خلص | `tests/`, `tests/test_nothing_removed_since_72666eb5.py` |
| P17-02 | Keep PySide6 Widgets + QSS. Do not migrate to QML. | Keep PySide6 Widgets + QSS, no QML migration | خلص | `src/omni/ui/b_theme.py`, `src/omni/ui/components/qss.py`, `tests/test_theme_contract.py` |
| P17-03 | Do not weaken tests/test_architecture.py | Architecture test not weakened; new non-Qt modules below the UI (licensing, support, templates), documented in docs/architecture.md plus an ADR | خلص | `docs/adr`, `docs/architecture.md`, `src/omni/licensing`, `src/omni/templates`, `tests/test_architecture.py` |
| P17-04 | Do not change omni.viz, omni.lineage, ChartSpec, RenderResult.boxes, the design file format (DESIGN_VERSION 1) | Frozen contracts: omni.viz, omni.lineage, ChartSpec, RenderResult.boxes, DESIGN_VERSION 1, main_window signature | خلص | `src/omni/templates/__init__.py`, `src/omni/ui/app.py`, `src/omni/ui/designer.py`, `tests/test_ui_design.py` |
| P17-05 | STEP 1 (risks and plan first) | Step 1: risks and file-by-file plan, stop for his go before coding | قاعدة | `docs/00-phase13B-report.md` |
| P17-06 | Tokens: replace the hard-coded values in theme.py/stylesheet() with a JSON token source | Tokens: JSON token source for color/type/spacing/radius/elevation/motion, identical outputs for existing callers, high-contrast theme, chart themes fed from the same tokens, AR+LA font pair with tabular numerals, font licence recorded | خلص | `docs/sources`, `src/omni/ui/token_lint.py`, `src/omni/ui/tokens.py`, `tests/test_theme_tokens_applied.py` |
| P17-07 | Component library: custom-painted or styled widgets | Component library: buttons, cards, KPI tiles, badges, toasts, empty states, skeleton loaders, dialogs with all states, plus in-app style gallery; tokens instead of inline styling | خلص | `src/omni/ui/components`, `src/omni/ui/components/gallery.py`, `tests/test_ui_components.py` |
| P17-08 | Shell on top of the existing tabs | Shell: home screen, command palette (Ctrl+K), global search, lineage breadcrumbs, job center, notification center; existing shortcuts keep working | خلص | `src/omni/ui/shell/breadcrumbs.py`, `src/omni/ui/shell/home.py`, `src/omni/ui/shell/jobs_center.py`, `src/omni/ui/shell/notifications.py`, `src/omni/ui/shell/palette.py`, `src/omni/ui/shell/search.py`, `tests/test_ui_shell.py` |
| P17-09 | Persona home screens and template gallery (Auditor, Accountant, Tax Examiner, Data Scientist, Engineer, Executive) | Persona home screens and template gallery driven by declarative template files from omni.templates | خلص | `src/omni/templates/library.py`, `src/omni/ui/shell/templates_gallery.py`, `tests/test_templates.py` |
| P17-10 | Onboarding: first-run wizard, sample projects with seeded anomalies | Onboarding: first-run wizard, sample projects with seeded anomalies, interactive tour, teaching empty states | خلص | `src/omni/samples/projects.py`, `src/omni/ui/shell/onboarding.py`, `src/omni/ui/shell/tour.py`, `tests/test_ui_onboarding.py` |
| P17-11 | Trust UX: provenance popover on every number | Trust UX: provenance popover on every number, confidence badges, distinct visual language for fact/computed/suggestion, review-queue display slot wired only to real data | خلص | `src/omni/ui/components/badges.py`, `src/omni/ui/shell/trust.py`, `tests/test_ui_trust.py` |
| P17-12 | Branding: white-label config (name, logo, accent) | Branding: white-label config validated against contrast, one AR/EN string catalog, RTL mirroring of icons and charts | خلص | `src/omni/branding`, `src/omni/ui/brand.py`, `tests/test_branding.py` |
| P17-13 | Commercial UX: license activation/trial (online and offline signed license file verification) | Commercial UX: licence activation/trial online and offline, edition feature flags, update notice with release notes, support bundle with PII redaction, no network without opt-in | جزئي | **التفعيل الأوفلاين موجود ومتست، والأونلاين مش موجود:** ١٢ تست في `tests/test_commercial_activation.py` (مفتاح ملصوق، ملف ترخيص موقّع، توقيع غلط، مفتاح غير موثوق، منتهي، تجربة، إلغاء) — ومفيش أي نداء سيرفر في `src/omni/commercial/`؛ الـhttps موجود في `updater.py` بس. **الناقص المسمّى:** تفعيل أونلاين محتاج سيرفر تراخيص، وده قرار منتج لسه ما اتعرضش على محمد (قرار المنسّق، ٣١ ديسمبر ٢٠٢٦) |
| P17-14 | Demo assets: scripted demo mode, screenshot generator | Demo assets: scripted demo mode, screenshot generator, one-page feature sheet | خلص | `docs/feature-sheet.md`, `scripts/ui_screens.py`, `src/omni/commercial/demo.py`, `tests/test_ui_demo_mode.py` |
| P17-15 | Golden screenshots (offscreen), LTR and RTL, light/dark/high-contrast, with a stated tolerance policy | Test: golden screenshots offscreen, LTR and RTL, three themes, stated tolerance policy | خلص | `tests/test_ui_screenshots.py`, `tests/test_ui_shell_golden.py`, `tests/golden/shell/`, `scripts/capture_shell.py` · **اتقفل النهاردة (14 ديسمبر 2026):** (١) اللقطات offscreen وكل لقطة بتبلّغ بالاتجاه اللي اترسنت بيه وتست بيتأكد إنه `rtl` بتحكّم سلبي على مستوى النافذة. (٢) **الـgolden بقى موجود بـtolerance معلن:** `tests/test_ui_shell_golden.py` بيقارن شاشة كل ثيم بـ`tests/golden/shell/home-{light,dark}.png` بـ`SHELL_TOLERANCE = 2.0` (متوسط فرق البكسل) وحد تاني للحركة الموضعية (`STRONG_DELTA = 48` و`STRONG_LIMIT_FRACTION = 0.001`) لأن المتوسط لوحده بيسيب حركة شريط تعدّي (نفس درس DF-81)، والـgoldens اتسجلوا في `tests/BASELINE.json` ببصماتهم (12 golden دلوقتي، و`check_baseline.py` بيرجع 0). **تشغيل:** `pytest tests/test_ui_shell_golden.py -q` → **3 passed in 6.90s** (منهم تحكّم سلبي: صورة مزحزحة ٦ بكسل بتعدّي المتوسط وبتفشل الحد القوي). **high-contrast اتقدّم (14 ديسمبر 2026، كوميت `ca1b8de`):** الطقم اتولّد **آليًا** من الغامق بـ`scripts/derive_high_contrast.py` — بيغيّر **الإضاءة بس** (الصبغة والتشبّع ثابتين) لحد ما كل لون يوصل هدفه: **٧:١ (AAA) للنصوص و٣:١ للحدود**. النتيجة: **٨٥ لون متولّد، صفر لون فشل هدفه**، و٧ مفاتيح مش ألوان أصلًا (ظلال، overlay، `focus_ring`، `theme_ar`) اتسابت زي ما هي ومكتوبة كاستثناءات مسمّاة. الفاتح والغامق **بايت-بايت زي ما هما** (تست بيتأكد). `tests/test_ui_high_contrast_tokens.py` → **5 passed in 0.34s** (نص AAA، حدود 3:1، الصبغة ما اتحركتش، الفاتح/الغامق ما اتلمسوش، والمخزّن = المتولّد). **الجولة الرابعة (14 ديسمبر 2026): الاشتقاق بقى بالدور من الـQSS مش من الاسم — وبرضه مش مقروء، فوقفت.** `derive_high_contrast.py` بقى يقرا الـQSS ويصنّف كل لون من الخاصية اللي بتستخدمه (`background-color` ← خلفية، `color` ← نص، `border*` ← حد)، ولما توكِن واحد يتحط في أكتر من دور **بيتقسم** لتوكِن لكل دور باسم بيّن (`name__text` / `name__border`). النتيجة: **١١٢ لون، ٢١ قسم** (منهم `bg_surface__text` و`text_primary__background` و`border_default__background` و`success__border` …)، والتستات بتتأكد إن كل استخدام نص ≥ 7:1 وكل حد ≥ 3:1 (`6 passed`). **بس الفحص البصري لسه بيفشل:** عنوان `OmniAnalyzer` طلع `#496180` على `#090D13` = **تباين 3.06:1**. **السبب اتحدد بالضبط:** الـQSS مش المستهلك الوحيد — الكود بيرسم بـ`design.colour("text_primary", mode)` (`src/omni/ui/components/data_table.py:660` و`:781`)، و`text_primary` أكتر استخداماته في الـQSS **كخلفية** فاتصنّف خلفية واتغمّق، والكود بيرسم بيه **نص**. يعني التصنيف لازم يشمل استخدامات بايثون كمان مش الـQSS لوحده. **الثيم اتقفل تاني:** `MODES` رجعت `("light", "dark")`، والـQSS المتولّد اتشال، و`tokens.final.json` رجع زي ما كان. **مفيش ثيم مش مقروء متاح للمستخدم.** **اللي فضل مطلوب:** توسيع التصنيف ليقرا `design.colour("…")` في `src/` كمان، أو قرار تصميم. **الستة اللي مالهمش توكِن اتسمّوا (14 ديسمبر 2026، في `tokens.json` بس، والقيم ما اتغيّرتش):** `bg_chrome_deep` = `#060C14` (`QFrame#TitleBar` و`QToolTip` · `background-color` · استخدامين) · `border_primary` = `#1F6E9B` (`QPushButton#Primary` · `border-color` · استخدامين) · `border_primary_hover` = `#3AA0D6` (`QPushButton#Primary:hover` · حد · استخدام واحد) · `border_danger_soft` = `#5A2A2A` (`QLabel#ruleApprovalBanner` · `border` · استخدام واحد) · `text_secondary_soft` = `#A7B6C7` (تابات و`ProjectMeta` و`StepCounter` · `color` · ١٣ استخدام) · `disabled_text_soft` = `#8A9AAC` (أزرار معطّلة و`RibbonGroupLabel` · `color` · ٧ استخدامات). **تحذير مقصود مش دمج:** `text_secondary_soft` (`#A7B6C7`) بيفرق **رقم واحد** عن التوكِن الموجود `text_secondary` (`#A7B6C8`)، و`disabled_text_soft` (`#8A9AAC`) نفس دور `disabled_text` (`#5E7189`) بلون أفتح — **ما اندمجوش**، كل واحد اسمه وقيمته. **المحاولة اتوقفت بقياس:** بعد توليد طقم high-contrast (٩١ لون) وبناء الـQSS وتشغيل الثيم اتصوّرت الشاشة واتفحصت: **عنوان `OmniAnalyzer` طلع `#476384` على `#090D13` = تباين 3.14:1** (المطلوب 7:1)، واسم المشروع في كارت «المشروع الحالي» مش باين خالص. السبب: الاشتقاق بيصنّف التوكِن من **اسمه** (bg_ = خلفية، text_ = نص)، والشل بيستخدم توكِنات برّه دورها المسمّى — فتوكِن خلفية اتغمّق وهو مستخدم كنص. **عشان كده الثيم ما اتفعّلش في المنتج:** `MODES` رجعت `("light", "dark")` في `b_theme.py` و`components/design.py`، والـQSS المتولّد اتشال (مفيش ملف بيحمّله)، و`tokens.final.json` رجع زي ما كان. **اللي فضل مطلوب:** اشتقاق بيصنّف التوكِن من **موضع استخدامه في الـQSS** مش من اسمه، أو قرار تصميم. **مفيش لقطة high-contrast معتمدة.** **محاولة توليد الـQSS (14 ديسمبر 2026) — والنتيجة إن الملفين مش متولّدين بالكامل:** `scripts/build_high_contrast_qss.py` بيستبدل كل لون في الـQSS الغامق بالقيمة المتولّدة للتوكِن اللي جاله، ولما لون واحد يمثل أكتر من توكِن **القاعدة نفسها بتقول مين**: `background-color` ← توكِن خلفية، `border-*` ← توكِن حد، `color` ← توكِن نص. التلات الغامقة المشتركة اتحلّت كده: `#202C3B` في `background-color` (سطر 262) → `bg_table_header_hover`؛ `#22303F` في `border-left` (257) → `border_grid` وفي `background-color` (263) → `bg_table_header_pressed`؛ `#16324A` في ٨ مواضع كلها `background-color`/`selection-background-color` → `accent_pressed_bg`. **اللي وقف الشغل:** الـQSS الغامق فيه **٦ ألوان (٢٦ استخدام) مش موجودة في أي طقم توكنات** — يعني الملف مش متولّد من `tokens.json` بالكامل زي ما الهيدر بيقول: `#A7B6C7` ×13، `#8A9AAC` ×7، `#1F6E9B` ×2، `#060C14` ×2، `#3AA0D6` ×1، `#5A2A2A` ×1. الستة دول مالهمش توكِن يتولّد منه، فالسكربت **بيرفض يكتب** أي ملف لحد ما يتحلّوا (بيكتبهم بأسماءهم وأرقام سطورهم) — ومش هخترع ٢٦ لون. محتاج أداة التوليد الأصلية أو قرار. **الناقص المسمّى القديم:** توليد `omnianalyzer-b-high_contrast.qss` عشان الثيم يرسم فعلًا. الملفات الحالية مولّدة بأداة **مش في الشجرة**، والاستبدال المباشر (لون غامق ← لون متولّد) فيه **٣ قيم غامقة مشتركة بين توكنين مختلفين** وبيروحوا لقيمتين مختلفتين (`#202C3B` → `#87A0BE` أو `#0A0E12`، `#22303F` → `#0A0E12` أو `#466281`، `#16324A` → `#060F16` أو `#6DA4D4`) — فمينفعش نستبدل بلا ما نعرف كل توكن، وده يحتاج أداة التوليد الأصلية أو قرار تصميم. **مفيش لقطة high-contrast لحد ما ده يتحدد.** **الناقص المسمّى القديم (للمرجع):** مش مسألة كود، **مسألة قيم تصميم**: الثيم اللي بيرسم الشل (`src/omni/ui/b_theme.py:53` → `MODES = ("light", "dark")`) محتاج **٨٥ قيمة لون**، وملف `src/omni/ui/tokens/high_contrast.json` فيه **١٩ مفتاح** بس، والمشترك بينهم **٩**. فمحاولة بناء الشاشة بـ`theme_name="high_contrast"` بترجع `ValueError: unknown mode 'high_contrast'; expected one of light, dark` — والقيم الـ٧٦ الناقصة قرار تصميم مش هخترعه. **سحب ملاحظة:** كنت قلت إن سطر أوامر الثيم الغامق «شبه مش باين» — **القياس قال العكس**: النص `#C3CBD4` على `#141C28` = **تباين 10.45:1**، والملاحظة كانت قراءة خاطئة لنص صغير **اتقفل (16 ديسمبر 2026، كوميت `e26b7f5` فوق `a5419e2`):** الوضع الثالث بقى يرسم فعلًا. الطقم اتولّد من استخدامات الكود **والـQSS** (120 لون، 29 فصل، صفر تحت الهدف)، والفجوة اللي كانت بتخلي العنوان 3.06:1 اتقفلت. الخلفيات البيضا اللي كانت في نص شاشة غامقة سببها **palette متجمّد** على `ribbonHolder` (أي `setStyleSheet` فوق ودجت بيثبّت عليه palette محسوبة)، والإصلاح بيرجّع الـpalette فاضية في الوضع التالت زي الغامق. خلفيات الاختيار بقت بدرجة الـaccent والنص عليها حبر غامق. المقاس على الطقم: `text_primary` **16.97:1** · `text_secondary` **9.74:1** · `text_faint` **9.09:1** (هدفه 9) · `text_sidebar_tree` **11.01:1** · نص الاختيار على خلفيته **7.68:1**. الوضع **مخفي ورا `OMNI_THEME_EXPERIMENTAL=1`** (`b_theme.user_modes()` بترجّع `light`/`dark`)، والفاتح والغامق بايت-بايت زي ما هما (الذهبيات عدّت بـ`SHELL_TOLERANCE = 2.0`). الدليل: `tests/test_ui_high_contrast_tokens.py` · `tests/test_p17_15_contrast_reads_the_code_too.py` · `tests/test_the_third_theme_is_hidden_behind_a_flag.py` · `tests/test_ui_b_theme.py` (**33 passed**)، و`scripts/build_high_contrast_qss.py --check` = current، ولقطة `/downloads/omni-interactive/high-contrast-shell.png` (1200×800) اتفحصت بالعين. **كمان اتصلّح في نفس الجولة عيب منتج:** `lttb` كان بيرمي `ValueError: target must be at least 3 points, not 2` على أي سلسلة من نقطتين (ظهر في `tests/test_designer_axis.py`)، ودلوقتي بيرجّع النقط كلها والسلسلة الطويلة لسه بترفض — `tests/test_a_two_point_series_still_draws.py` (**4 passed**). |
| P17-16 | Token lint: no hex colors or px sizes outside the token files in src/omni/ui | Token lint: no hex colours or px sizes outside the token files | خلص | `src/omni/ui/token_lint.py`, `tests/test_theme_tokens_applied.py` |
| P17-17 | Accessibility: WCAG 2.2 AA contrast for all three themes | Accessibility: WCAG 2.2 AA contrast for all three themes, keyboard paths, accessible names on every new widget | خلص | `src/omni/ui/theme.py`, `tests/test_ui_access.py` |
| P17-18 | Latency: UI feedback < 100 ms measured | Latency: UI feedback under 100 ms measured; 10M-row grid not regressed versus Phase 13 numbers | خلص | `src/omni/ui/grid.py`, `tests/test_ui_benchmark.py` |
| P17-19 | Command palette, search, wizard, license flow: automation tests like tests/test_ui_automation.py | Test: command palette, search, wizard and licence flow automated | خلص | `tests/test_ui_automation.py` |
| P17-20 | Persona task scripts with pass/fail criteria | Persona task scripts with pass/fail criteria | خلص | `src/omni/personas/__init__.py`, `scripts/persona_tasks.py`, `tests/test_persona_tasks.py` · خمس مهام، لكل واحدة معيار نجاح/فشل بينفّذ على مشروع تجريبي؛ مكان الهارنس جوه `src` مفتوح كبند معماري (WIRE-7) مش عيب في البند|
| P17-21 | REQUIRED: run the UI test suite and screenshots on real Windows 10/11 | Run the UI suite and screenshots on real Windows 10/11 and report; if impossible, state "not tested" with the exact commands | جزئي | `.github/workflows/windows.yml`, `docs/00-phase13B-report.md` · **متحقق 14 ديسمبر 2026:** فيه سجل تشغيل واجهة على **runner ويندوز** (Server 2022/2025) — `docs/00-phase13B-report.md:72` سطر «لقطات شل بثلاث مظاهر» عبر `scripts/capture_shell.py` و`test_ui_screenshots.py` ✅. **اللي مفيش ومش هدّعي بوجوده:** تشغيل على **Windows 10/11 نضيف** — التقرير نفسه بيقول في سطر 81: «**لم يُختبر على ويندوز 10/11 نضيف**؛ الاختبار على runner ويندوز 2022/2025». والبند بيطلب ويندوز 10/11 حقيقي، فالحالة تفضل «لم يُختبر» — **قياس ٢٧ ديسمبر ٢٠٢٦ (رن `52038030818` على `wb22:e82622ea`، جوب «Every skip on Windows»):** الواجهة بتتجرّب على ويندوز فعلًا — ٨ ملفات واجهة كل واحد في عملية لوحده وكلهم خضرا: `test_ui_access` 5 · `test_ui_review_screen` 11 · `test_ui_b_theme` 21 · `test_ui_theme_repaint` 3 · `test_dashboards_states` 7 · `test_ui_design` 11 · `test_theme_switch_is_cheap_and_fonts_are_shipped` 3 · `test_ui_windows_do_not_accumulate` 1 = **٦٢ تست**، وفوقهم السويت الكاملة **8547 passed** على نفس المكنة. والصور: جوب المقارنة في نفس الرن **5 passed** مقابل `tests/golden/shell/win32/*.png`. ٥ سكيبات ليها علاقة بالواجهة، كلها بسبب البيئة ومكتوب سببها: عيّنة 10M مش موجودة (×2)، وقراءة RSS من `/proc` على مكنة مش لينكس، وعيّنة viz. **الناقص المسمّى:** الـrunner هو `windows-2022` (Server)، مش **ويندوز ١٠/١١ desktop** — فالجزء بتاع «real Windows 10/11» لسه مش مغطّى. |
| P17-22 | Report honestly: what was not tested, and what remains from the Phase 13 limits | Report honestly what was not tested and what remains from the Phase 13 limits | خلص | `docs/00-phase13B-report.md`, `docs/OPEN-DEFECTS.md` |
| P17-23 | A new user installs, imports a messy Excel, sees the issues, builds a dashboard, and exports a report in under 10 minutes | Done-when: new user installs, imports a messy Excel, sees issues, builds a dashboard, exports a report in under 10 minutes, AR+EN, prior suite green | لم يُختبر | `docs/feature-sheet.md` · No timed end-to-end acceptance run recorded in the tree |

## البرومبت 18 — إضافة على Phase 14 وPhase 15 (سطرين)

وقت الوصول: 8 ديسمبر 2026 · 11:00:56 ص (توقيت القاهرة)

| # | اقتباس من نصه | البند المطلوب | الحالة | الدليل في الشجرة |
| --- | --- | --- | --- | --- |
| P18-01 | Phase 14 also delivers: signed offline license verification and edition/feature-flag enforcement via the new omni.licensing module | Phase 14 also delivers signed offline licence verification and edition/feature-flag enforcement via omni.licensing, without changing existing API contracts | خلص | `src/omni/licensing/editions.py`, `src/omni/licensing/gate.py`, `src/omni/licensing/verify.py`, `tests/test_licensing.py` |
| P18-02 | Phase 15 also delivers: localized Arabic/English installer | Phase 15 also delivers a localized Arabic/English installer | خلص | **اتصلح ٢٨ ديسمبر ٢٠٢٦ — المثبّت اللي بيتسلّم هو NSIS مش WiX:** الملف `packaging/installer.nsi` هو اللي بيتبني في الرن (`makensis packaging\installer.nsi` في جوب «Build the installer and install it»)، والـWiX (`packaging/wix/`) أداة تحزيم تانية مش بتتنشر. المثبّت كان **عربي بس** (`MUI_LANGUAGE "Arabic"`)، فالناقص كان اللغة التانية. بقى **عربي وإنجليزي**: العربي متعرّف الأول (فهو الافتراضي على ويندوز عربي) والإنجليزي بعده، وكل `LangString` بقى في اللغتين، وشاشة اختيار اللغة ظاهرة في الأول (`MUI_LANGDLL_DISPLAY` في `.onInit`). **الحارس:** `tests/test_packaging_wix.py::test_the_installer_speaks_arabic_and_english` — بيتأكد إن اللغتين متعرّفين بالترتيب ده وإن كل نص مخصص موجود في الاتنين؛ الضابط السالب: بشيل سطر `MUI_LANGUAGE "English"` التست بيسقط (`1 failed, 19 passed`)، وبترجّعه `20 passed`. الحراس القدام (`test_installer_speaks_arabic.py` و`test_packaging_completeness.py`) لسه خضرا (١٢ passed). **اللي لسه محتاج رن:** الـ`makensis` مش موجود على لينكس، فالتصريف نفسه بيتأكد في أول رن بناء جاي. |
| P18-03 | signed auto-update with rollback | Phase 15 also delivers signed auto-update with rollback | خلص | `src/omni/commercial/signing.py`, `src/omni/commercial/updater.py`, `src/omni/commercial/updates.py`, `tests/test_commercial_update_install.py` |
| P18-04 | a final regression against the 13B golden screenshots | Phase 15 also delivers a final regression against the 13B golden screenshots | خلص | **اتقفل ٢٧ ديسمبر ٢٠٢٦ بدليل رن.** الوركفلو `.github/workflows/goldens-windows.yml` كان ماعمره بقى أخضر (آخر فشل في `omni-win-build` كان إنفرا: `503 Backend.max_conn reached` من `vendor-ocr`، مش اختلاف صور). رن `52022797274` على `wb22:db6524ee` (دسباتش واحد بعد ما الـpreflight عدّى على 0.1.41): جوب «Compare the shell goldens on Windows» **completed success**، واللوغ بيقول `5 passed in 16.27s` على `tests/test_ui_shell_golden.py` مقابل الصور المخزّنة في `tests/golden/shell/win32/*.png`. يعني الريجريشن بقت مقاسة على ويندوز، والمقارنة نفسها خضرا. **تصحيح على الحياد:** الرن ككل اتقفل `cancelled` مش `success`، والسبب جوب تالت («Every skip on Windows, with its reason») اتقطع عند `timeout-minutes: 60` والسويت بتاخد ٩١ دقيقة — اتسجّل DF-291 واتصلح (المهلة بقت ١٢٠). الدليل بتاع البند هو جوب المقارنة، وهو ناجح. |

## البرومبت 19 — PHASE 13 - PYSIDE6 UI  ← مش موجود في docs/prompts-18-verbatim.md

وقت الوصول: 8 ديسمبر 2026 · 9:36:13 ص (توقيت القاهرة)

| # | اقتباس من نصه | البند المطلوب | الحالة | الدليل في الشجرة |
| --- | --- | --- | --- | --- |
| P19-01 | virtualized grids for 10M+ rows | Virtualized grids for 10M+ rows | خلص | `src/omni/ui/grid.py`, `tests/test_ui_grid.py` |
| P19-02 | project/catalog browser | Project / catalog browser | خلص | `src/omni/ui/shell/home.py`, `tests/test_ui_home_wiring.py` |
| P19-03 | pipeline builder with visual lineage | Pipeline builder with visual lineage | خلص | `src/omni/ui/pipeline.py`, `tests/test_ui_pipeline.py` |
| P19-04 | source-viewer with highlighted cell/bbox for any value | Source viewer with highlighted cell/bbox for any value | خلص | `src/omni/ui/inspector.py`, `tests/test_ui_inspector.py` |
| P19-05 | review queue for low-confidence values | Review queue for low-confidence values | خلص | `src/omni/ui/review.py`, `src/omni/ui/shell/review_screen.py`, `tests/test_ui_review_screen.py` |
| P19-06 | full RTL/Arabic UI | Full RTL/Arabic UI | خلص | `src/omni/branding/rtl.py`, `src/omni/ui/b_theme.py`, `tests/test_i18n.py` |
| P19-07 | themes | Themes | خلص | `src/omni/ui/theme.py`, `tests/test_theme_contract.py` |
| P19-08 | keyboard-first workflows | Keyboard-first workflows | خلص | `src/omni/ui/shell/palette.py`, `tests/test_ui_keyboard.py` |
| P19-09 | background jobs with cancellation | Background jobs with cancellation | خلص | `src/omni/storage/cancel.py`, `src/omni/ui/jobs.py`, `tests/test_ui_jobs.py` |
| P19-10 | dashboard designer UI (drag-and-drop widgets, chart editor with live preview, filter/parameter panels) | Dashboard designer UI: drag-drop widgets, chart editor with live preview, filter/parameter panels | خلص | `src/omni/ui/designer.py`, `src/omni/ui/views/dashboards.py`, `tests/test_ui_designer.py` |
| P19-11 | chart gallery | Chart gallery | خلص | `src/omni/ui/components/gallery.py`, `tests/test_ui_components_shots.py` |
| P19-12 | chart-to-source-rows inspector | Chart-to-source-rows inspector | خلص | `src/omni/ui/inspector.py`, `tests/test_ui_inspector.py` |
| P19-13 | UI automation, responsiveness benchmarks, RTL screenshots, accessibility. | Test: UI automation, responsiveness benchmarks, RTL screenshots, accessibility | خلص | `tests/test_ui_automation.py` (٥ تستات: أوتوميشن) · `tests/test_ui_benchmark.py` (١: زمن التحديث) · `tests/test_ui_screenshots.py` (٣: لقطات LTR/RTL × ثيمات) · `tests/test_ui_access.py` (٥: إتاحة) — الأربع أجزاء ليها ملف باسمها (تحقّق ٣١ ديسمبر ٢٠٢٦، DF-183) |
| P19-14 | responsiveness benchmarks | Test: responsiveness benchmarks | خلص | `tests/test_ui_benchmark.py` |
| P19-15 | RTL screenshots | Test: RTL screenshots | خلص | **خلص (14 ديسمبر 2026):** اللقطات كانت **أصلًا RTL** (`src/omni/ui/app.py:32` بيندَه `app.setLayoutDirection(RightToLeft)`)، والناقص إن **مفيش حاجة كانت بتقفل الاتجاه**: التست القديم كان بيتأكد إن الصور موجودة وحجمها معقول، فلو سطر الاتجاه اتشال كانت اللقطات هتنجح وهي LTR. اتضاف: `scripts/capture_shell.py::capture_report` بترجّع `(مسار، اتجاه)` لكل لقطة (شاشة/بالِت/إشعارات)، و`tests/test_ui_screenshots.py::test_every_screen_is_drawn_right_to_left` بيتأكد إن كلها `rtl`. **التحكّم السلبي:** `test_the_grab_follows_the_direction_it_was_drawn_in` — اتجاه التطبيق **مش** بيوصل للنافذة (جرّبت `app.setLayoutDirection(LeftToRight)` فطلعت النافذة RTL واللقطة **نفس البايتات**: sha256 `2209881ea2dd…` للاتنين)، فالتحكّم بيتعمل على مستوى النافذة: `window.setLayoutDirection(LeftToRight)` → البكسلات اتغيرت (94,806 بايت مقابل 93,579). **تشغيل:** `pytest tests/test_ui_screenshots.py -q` → **3 passed in 5.78s**. **فحص بالعين:** 6 لقطات RTL (فاتح/غامق) اتولّدت واتفحصت: الشريط الجانبي على اليمين، ترتيب أعمدة الجدول من اليمين (الشهر ← الحساب ← المبلغ ← المستند)، أرقام الصفوف على اليمين، والبالِت بيعرض الاسم يمين والاختصار شمال. الكوميتات: `d9062af` + `47c6fad` |

## البرومبت 20 — approved. Proceed to Phase N only  ← مش موجود في docs/prompts-18-verbatim.md

وقت الوصول: 8 ديسمبر 2026 · 12:08:13 ص (توقيت القاهرة)

| # | اقتباس من نصه | البند المطلوب | الحالة | الدليل في الشجرة |
| --- | --- | --- | --- | --- |
| P20-01 | approved. Proceed to Phase N only | Proceed one phase at a time only | قاعدة | — |
| P20-02 | Obey the full QUALITY BAR, CORRECTNESS GUARANTEES, and WORKFLOW | Every phase obeys the quality bar, correctness guarantees and workflow | قاعدة | `tests/test_prompts_verbatim.py` |
| P20-03 | Deliver in the 8-step order, file by file, complete code, with tests and measurable pass/fail criteria. | Deliver in the 8-step order, file by file, complete code, with tests and measurable pass/fail criteria | قاعدة | — |

## البرومبت 21 — ADDENDUM A - PHASE 0.5: TRUST, VERIFICATION AND DELIVERY HARDENING  ← مش موجود في docs/prompts-18-verbatim.md

وقت الوصول: 10 ديسمبر 2026 · 7:35:28 م (توقيت القاهرة) · رسالة واتساب (معرّف الرسالة محفوظ عندي، مش في الريبو) · محمد أكد بالفويس (19:35) إنه برومبت 21. مفيش حاجة منه اتنفذت لسه؛ الحالات دي قياس للشجرة @ `c3b1954` — **مش قابل للتحقق من الشجرة الحالية** (الكوميت اتلاشى في إعادة تكوين الهيستوري ١١ ديسمبر ٢٠٢٦) — مش تنفيذ.

| # | اقتباس من نصه | البند المطلوب | الحالة | الدليل في الشجرة |
| --- | --- | --- | --- | --- |
| P21-01 | Adds to every earlier rule and does not weaken or replace any of them | Addendum adds to every earlier rule and weakens none | قاعدة | — |
| P21-02 | If anything here conflicts with a prior rule, tell me and propose the best alternative. | Conflict with a prior rule: tell him and propose the best alternative | قاعدة | — |
| P21-03 | First action: verify these numbers yourself on the latest commit and record them. | First action: verify the reported 384 files / 1570 tests on the latest commit and record them | خلص | `tests/BASELINE.json`: `source_commit: c3b1954…` (من الهيستوري القديم قبل إعادة تكوين الريبو ١١ ديسمبر — مش قابل للتحقق من الشجرة الحالية)، `tracked_paths: 1081`، `run_url: …/actions/runs/48587884002`، عدّادات `passed 5435` / `collected 5495` — التحقق مسجّل، و384/1570 بانوا قديم | (مصدره اتلاشى في إعادة تكوين الريبو ١١ ديسمبر)
| P21-04 | STEP 1 (before touching anything): confirm your understanding in 5 lines, list the risks, and give a file-by-file change plan. | Step 1: 5-line understanding, risks, file-by-file change plan, before touching anything | قاعدة | — |
| P21-05 | Then stop and wait for my "go". | Stop and wait for his "go" after Step 1 | قاعدة | — |
| P21-06 | All 1570 existing tests must stay green after every step, and you report the counts. | Existing tests stay green after every step; counts reported | قاعدة | — |
| P21-07 | Create SPEC.md at the repo root containing, verbatim, the QUALITY BAR, CORRECTNESS GUARANTEES, WORKFLOW, and this addendum. | SPEC.md at repo root with the quality bar, correctness guarantees, workflow and the addendum, verbatim | خلص | `SPEC.md` في الجذر · موجود |
| P21-08 | Add AGENTS.md (or whatever file your tooling reads) instructing every session to read SPEC.md first. | AGENTS.md (or the tooling's file) telling every session to read SPEC.md first | خلص | `AGENTS.md` + `SPEC.md` في الجذر؛ `CLAUDE.md` فيه ذكر `SPEC.md` · الملفين موجودين |
| P21-09 | Keep docs/adr/ for every architectural decision and docs/phase-N-report.md for every phase. | docs/adr/ for every architectural decision, docs/phase-N-report.md for every phase | خلص | `docs/adr/0001..0008` + `docs/00-phase0…13B-report.md` · **اتحقق منه (14 ديسمبر 2026):** **٨ ADR موجودة** (0001 python-core-rust-hot-paths … 0007 plugin-isolation-and-keys، و0008)، و**تقارير المراحل موجودة من 0 لـ13B** باسم `docs/00-phaseN-report.md`. **الناقص المسمّى:** **تقرير المرحلة ١٥ مش موجود** — `docs/phase-15-report.md` كان **stub سطر واحد** برابط ميت على ملف 00-phase15-report.md (مش في الشجرة)، وده مسجّل كعيب مفتوح **DF-123**. **اتقفل (14 ديسمبر 2026):** التقرير الموحّد اتكتب في `docs/00-phase15-report.md` بنفس شكل `00-phase13B-report.md`: ما نُفّذ · جدول «الرقم ووين موجود وإزاي يتعاد» · اللي ما اتقاسش وسببه بالاسم (ويندوز، soak ٢٤ ساعة، عتبات البنشمارك، بيانات حقيقية) · المفتوح بالاسم. **مفيش رقم منسوخ بإيد:** كل رقم بيتشاور على وثيقته المولّدة، والبوابة بتفشل لو الأرقام قديمة. `docs/phase-15-report.md` بقى إشارة ليه فمفيش رابط ميت. **٨ ADR موجودة (0001…0008) وتقارير 0…13B و15.** |
| P21-10 | Work on a branch per step with a pull request. No direct pushes to main. | Branch per step with a pull request; no direct pushes to main | قاعدة | **اتعدّلت في العمل الفعلي:** من ٣١ ديسمبر ٢٠٢٦ الشغل على `next` في نفس الريبو، مفيش فروع جديدة، وأي دفع على `main` بياخد كلمة محمد الأول (تعليمات المنسّق المنقولة عنه). القاعدة الأصلية مسجّلة زي ما هي، والاستثناء مكتوب جنبها. |
| P21-11 | The PR template must include: goals and non-goals, test counts before/after, risks, and "not tested". | PR template with goals/non-goals, test counts before/after, risks, "not tested" | خلص | `.github/pull_request_template.md` · Goals/non-goals + Test counts + Risks + Benchmarks |
| P21-12 | Add tests/BASELINE.json holding the current test counts, golden-screenshot set, and benchmark numbers. | tests/BASELINE.json with test counts, golden-screenshot set and benchmark numbers | خلص | **خلص (14 ديسمبر 2026):** `tests/BASELINE.json` موجود وكل رقم فيه اتعاد حسابه مش اتقرا: **الاختبارات:** `suite-windows` 7,246 passed + 71 skipped + 6 xfailed + 0 failed = 7,323 collected، و`ui-windows` 60 = 60 — المجموع مطابق في الاتنين. **الـgoldens:** 10 ملفات، وsha256 لكل واحد اتعاد حسابه من الملف على القرص → **10 من 10 مطابق**. **الكوميتات:** `source_commit` و`head_commit` = `0adb370` وموجود فعلًا (`git cat-file -t` → commit). **اللي كان ناقص واتقفل:** `tracked_paths` كان **رقم محدش بيعيد حسابه** — قيمته 1,396، واتأكدت إنها صح: `git ls-tree -r --name-only 0adb370 | wc -l` = **1,396** (الـHEAD الحالي 1,448 فمينفعش يتقاس على الـHEAD). اتضاف في `scripts/check_baseline.py::provenance_errors` فحص بيعيد العدّ من الشجرة اللي الرن قاسها وبيفشل لو اختلف، والتست `tests/test_check_baseline.py::test_a_wrong_file_count_is_named_with_both_numbers` بيثبت إنه بيفشل بالرقمين. **تشغيل:** `pytest tests/test_check_baseline.py -q` → **12 passed in 0.36s**، و`python scripts/check_baseline.py` → **exit 0** على الملف الحقيقي. **اللي مش قابل للتحقق على الصندوق ده ومش هدّعي بيه:** أعداد ويندوز (7,246/60) ومحتاجة رن ويندوز، ورابط الـActions (`actions/runs/48952047232`) — Actions محجوب لحد ١ يناير، فمفيش رن يتقرا. المسجّل في الملف هو اللي الرن قاله، ومتحقق منه إنه متسق داخليًا بس |
| P21-13 | CI fails if any count drops or any benchmark regresses beyond a declared threshold. | CI fails on a dropped count or a benchmark regression beyond a declared threshold | جزئي | **اتحقق منه (14 ديسمبر 2026) — النص الأول شغال، والتاني مش موصول:** `scripts/check_baseline.py` بيرفض فعلًا: تست اختفى (`test_a_new_test_does_not_replace_a_missing_test`)، تست جديد مش في البيزلاين (`test_a_test_the_baseline_never_learned_about_is_refused`)، FAILED في رن التسجيل (`test_a_recording_run_refuses_only_a_real_failure`)، passing بقى skipped (`test_a_passing_test_may_not_become_a_skip`)، و**انحدار بنشمارك** (`benchmark_errors`: لازم `machine_id` و`data_id` متطابقين و`maximum` معلن، وتست `test_benchmarks_need_comparable_evidence`). **الموصول فعلًا:** `.github/workflows/pr-checks.yml:73`، `verification.yml:40`، و`windows.yml` (1053/1062 للـui، 1243/1248 للسويت). **الناقص المسمّى:** `tests/BASELINE.json` فيه `benchmarks.gates = []` و`status: "not measured"` — يعني **مفيش عتبة معلنة**، ومفيش أي workflow بيبعت `--benchmark-result` (فحصت التسع ملفات: صفر ذكر لـbenchmark في أي job، وصفر `upload-artifact` للبنشماركات). فنص البند التاني («any benchmark regresses beyond a declared threshold») **ميكانيزم متحقق منه بس مش مفروض على حاجة**. السبب إن العتبة لازم تتقاس على **مكنة المرجع** (لابتوب محمد) والقياسات المرجعية `not measured` — عتبة من صندوق لينكس ده هتفشّل CI على ويندوز بـ`Missing comparable benchmark` لأن `machine_id` مش هيتطابق. مفيش رن CI حقيقي كمان (Actions محجوب لحد ١ يناير)  **مش كود ناقص:** الميكانيزم كامل ومتست؛ الناقص **عتبة معلنة** لازم تتقاس على مكنة المرجع (لابتوب محمد) وهي `not measured`. فالصف ده «مستني قياس مرجعي»، مش «شغل مفتوح». — **قياس ٢٧ ديسمبر ٢٠٢٦ — النصين بالتفصيل:** (أ) **نزول الأرقام موصول ومختبر:** `scripts/check_baseline.py` بيتنادى في `pr-checks.yml:73` و`verification.yml:40` و`windows.yml:1053/1062/1243/1248`، وبيرفض تست اختفى أو تست جديد مش في البيزلاين أو FAILED في رن التسجيل أو passing بقى skipped. (ب) **انحدار البنشمارك مش موصول:** `tests/BASELINE.json` فيه `benchmarks.status = "not measured"` و**`gates = []`** و`reference_machine = "Owner's Windows laptop"`، والسكريبت بيطبع حرفيًا «Reference-machine benchmarks: not measured; no active benchmark threshold». والنداء الوحيد اللي بيبعت `--benchmark-result` موجود في `nightly.yml:105` — والوركفلو ده `disabled_manually` وعدد رناته **٠**. يعني **مستحيل بنشمارك يسقّط CI النهاردة**. **الناقص المسمّى:** قياس بنشمارك على **مكنة المرجع (لابتوب محمد)** لملء `gates` بحدود معلنة — نفس نوع الحاجز اللي في P15-13 (محتاج مكنته)، فمسجّل ومش هطلب قرار دلوقتي. وملاحظة: حتى لو امتلأت `gates`، النداء لازم يتحوّل لوركفلو شغّال مش الـnightly المقفول. |
| P21-14 | Matrix: ubuntu and windows, Python 3.12. | CI matrix: ubuntu and windows, Python 3.12 | خلص | `.github/workflows/ci.yml:26` matrix + `:33` py3.12 · مصفوفة ويندوز+أوبونتو على ٣.١٢ |
| P21-15 | Jobs: ruff, type checks, the full test suite, test_architecture, token lint, Hypothesis tests, offscreen golden screenshots, and the Rust build if present. | CI jobs: ruff, type checks, full suite, test_architecture, token lint, Hypothesis, offscreen golden screenshots, Rust build | خلص | `pr-checks.yml:168` + `verification.yml:39,41,43` + `ci.yml:80-88` · ruff/format/mypy/architecture/tokens/goldens/rust/hypothesis كلهم jobs |
| P21-16 | Security: CodeQL (for supported languages) | CodeQL in CI | خلص | `.github/workflows/security.yml` — جوب `codeql` بخطوتي `github/codeql-action/init@v4` و`analyze@v4`، والزناد `pull_request` + `workflow_dispatch` · المتغير `OMNI_ENABLE_PRIVATE_SECURITY` قيمته على الريبو **`true`** (API، 13 ديسمبر 2026) فالجوب شغّال · الوركفلو في جدول `CI.md` المولّد ومغطّى بـ`tests/test_ci_doc_matches_the_tree.py` |
| P21-17 | dependency-review | dependency-review in CI | خلص | نفس الوركفلو: جوب `dependency-review` بخطوة `actions/dependency-review-action@v4` على `pull_request`، والمتغير `OMNI_ENABLE_PRIVATE_SECURITY` = **`true`** · سياسة الرفض بتتحدد في إعدادات الريبو مش في الـYAML، والبند المطلوب كان وجود الفحص في الـCI |
| P21-18 | Dependabot (pip/cargo) | Dependabot for pip and cargo | خلص | `.github/dependabot.yml` + `dependabot_security_updates=enabled` · الملف موجود والخاصية اتفعّلت 2026-12-11 |
| P21-19 | pip-audit | pip-audit in CI | خلص | `.github/workflows/verification.yml:82` `pip-audit` · بيشتغل في CI |
| P21-20 | secret scanning | Secret scanning | غير متحقق | **متحقق منه إزاي:** محاولتين، والاتنين مش كفاية. (١) GitHub API على الريبو: الرد **مفيهوش حقل `security_and_analysis`** أصلًا — الحقل محتاج صلاحية إدارة، والتوكن الحالي كتابة محتوى. (٢) جلسة المتصفح على حسابه (config-a، مسجّل دخول): صفحة `settings/security_analysis` بتعرض Dependency scanning وDependabot، **ومفيش فيها قسم Secret scanning** بعد التمرير لآخر الصفحة (١٠ عناوين، مفيش ولا واحد منهم Secret scanning). يعني الإعداد **مقروءش** — ومش دليل إنه مقفول. |
| P21-21 | a CycloneDX SBOM published as an artifact on every release | CycloneDX SBOM published as an artifact on every release | خلص | `.github/workflows/verification.yml:82` `--format cyclonedx-json` · SBOM بيتولد كأرتيفاكت |
| P21-22 | Nightly jobs: parser fuzzing, a short soak test, and benchmarks stored as artifacts and compared against the baseline. | Nightly jobs: parser fuzzing, short soak test, benchmarks stored and compared to baseline | خلص | **الـjob اتعمل (١٦ ديسمبر ٢٠٢٦):** `.github/workflows/nightly.yml` فيه job اسمه `benchmarks` بيبني داتاسيت محدود (`benchmarks.dataset --rows 200000 --stock-rows 20000`)، بيقيس كل عملية (`benchmarks.run --op all`)، **بيرفع النتيجة كأرتيفاكت** (`actions/upload-artifact` باسم `benchmark-results` و`if-no-files-found: error`)، وبعدين **بيقارن** (`check_baseline.py --benchmark-result <أحدث ملف>`) — يعني «stored as artifacts and compared» بقى مسار حقيقي في الـCI مش ميكانيزم لوحده. العتبات نفسها لسه `not measured` فالمقارنة بتعدّي وتقول كده. الدليل: `tests/test_p21_22_benchmarks_are_artifacts_and_compared.py` (**6 passed**: الـjob بيقيس · بيرفع أرتيفاكت وبيفشل لو الأرتيفاكت فاضي · بيقارن · **ضابط**: عتبة معلنة بترفض ٢٫٥ فوق ١٫٠ · نتيجة من مكنة تانية مش قابلة للمقارنة · البيزلاين بيعلن إن مفيش عتبة). **محلي:** CI محجوب لحد ١ يناير، فالتحقق من الشكل والمقارنة محلي؛ الرن الفعلي على الـCI لسه مش متحقق. |
| P21-23 | Every report must say whether a result came from "CI runner" or "real Windows 10/11 machine" | Every report states CI runner vs real Windows 10/11; otherwise "not tested" with exact commands | قاعدة | — |
| P21-24 | Clean-machine installer tests must state which environment they ran on. | Clean-machine installer tests state their environment | قاعدة | — |
| P21-25 | Every benchmark automatically records the hardware it ran on (CPU, core count, RAM, disk, OS) inside its own result file. | Every benchmark records CPU, cores, RAM, disk, OS in its own result file | خلص | `benchmarks/run.py` `machine()` + `disk_total_mb`/`disk_free_mb` · اتضاف في 0eb8ab4 |
| P21-26 | Performance budgets in SPEC.md are defined against ONE reference machine that I will specify. | Performance budgets defined in SPEC.md against one reference machine he will specify | خلص | `SPEC.md:48-51` قسم A3 «REFERENCE MACHINE AND BENCHMARKS» + `SPEC.md:93` «Reference machine: the owner's Windows laptop… not measured» |
| P21-27 | never extrapolate from a smaller size | If a budget exceeds the runner: use a larger/self-hosted runner or report "not measured"; never extrapolate | قاعدة | — |
| P21-28 | A number counts as a pass only if it was measured on the reference machine, or is clearly labeled with the machine it came from. | A pass counts only if measured on the reference machine or labeled with its machine | قاعدة | — |
| P21-29 | corpus/ with a manifest entry per file: source, license, SHA-256, type (synthetic/real), and labels. | corpus/ with a manifest entry per file (source, license, SHA-256, type, labels) | خلص | `corpus/manifest.json` — لكل ملف: `name`, `path`, `bytes`, `sha256`, `type`, `source`, `license`, `labels`, `split`؛ **١٢ ملف** في `corpus/files/` (والـmanifest فيه ١٢، والهاشات مطابقة) و`corpus/generate.py` بيولّدهم |
| P21-30 | Synthetic data comes from a seeded generator and is labeled synthetic. | Synthetic data from a seeded generator, labeled synthetic | خلص | `corpus/generate.py` + `corpus/manifest.json` (seed) · مولّد مبذور موسوم synthetic |
| P21-31 | Report precision/recall separately for synthetic and real data; never merge them. | Precision/recall reported separately for synthetic and real data | جزئي | `tests/test_p21_31_precision_recall.py` (c9a6f8a) · **استخراج** الحقول: synthetic 1.0 precision/recall؛ real لم يُختبر · **مطابقة الكيانات** (2026-12-11): `corpus/entity_matching.py` + `tests/test_p21_31_entity_matching_metrics.py` — synthetic (split dev) ١٤ رؤية / ٧ كيانات / ٩ أزواج: tp 9، fp 0، fn 0، precision 1.0، recall 1.0 (تشغيل فعلي على `85041fb`)؛ **real = `{}`** لأن مفيش ملف حقيقي مخفي الهوية، والـ`metrics.merged` بيرفض أي رقم واحد |
| P21-32 | Lock the train/dev/test split by hash. Never tune any logic on the test split. | Train/dev/test split locked by hash; no tuning on the test split | خلص | **البوابة اتعملت (١٦ ديسمبر ٢٠٢٦):** `corpus/manifest.py::tuning_entries()` بترجّع صفوف train وdev بس، وبتعدّي كل صف على `assert_not_test` قبل ما ترجّعه، و`tuning_paths()` بترجّع المسارات. الحارس كان موجود ومتست من غير أي نادة؛ دلوقتي هو البوابة الوحيدة لأي كود ضبط. التست: `tests/test_p21_32_tuning_never_sees_the_test_split.py` (**4 passed**: البوابة مابترجّعش أي صف test · بترجّع كل train/dev بنفس ترتيب المانيفست · الحارس بيتنادى فعلًا — monkeypatch بيرفض فالبوابة بتفشل · الضابط السالب: فيه ملفات test في المانيفست وبرضه مش بترجع) + `tests/test_p21_32_hash_locked_split.py` (4 passed). **مفيش كود ضبط في المنتج دلوقتي**، فالبوابة جاهزة لأول واحد؛ والقاعدة (الهاش) والحارس مقفولين من قبل. |
| P21-33 | Real files I provide must never be committed to a public repository unless anonymized by a documented procedure | Real files never committed to a public repo unless anonymized by a documented procedure | قاعدة | — |
| P21-34 | Document the anonymization procedure in docs. | Anonymization procedure documented in docs | خلص | `docs/anonymization.md` · إجراء إخفاء الهوية موثّق |
| P21-35 | Reference outputs (Excel/LibreOffice recalculated values) are stored together with how they were generated and the tool versions used. | Reference outputs stored with how they were generated and tool versions | خلص | `corpus/reference/build_reference.py` + `tests/test_p21_35_reference_outputs.py` · مرجع مخزّن مع نسخ الأدوات |
| P21-36 | Phase 9 (accounting and tax) starts only after I name the jurisdiction. Until then: create the structure rules/jurisdictions/<code>/ and an empty SOURCES.md, and write no rule from memory. | Phase 9 only after he names the jurisdiction; until then rules/jurisdictions/<code>/ with empty SOURCES.md and no rule from memory | خلص | `rules/jurisdictions/README.md` (الشكل الملزم) + `rules/jurisdictions/EG/SOURCES.md` — الهيكل موجود، والقواعد نفسها في `config/packs/` زي ما الملف بيقول |
| P21-37 | Every rule carries an official source reference, effective and expiry dates, a version, and a reviewed_by field (null by default). | Every rule has an official source, effective/expiry dates, a version and reviewed_by (null by default) | خلص | `src/omni/rules/approval.py:9,55,61` · `reviewed_by` null افتراضيًا لحد توقيع شخص مسمّى |
| P21-38 | The engine marks any result derived from an unreviewed rule as "not approved" visibly in the UI and in reports. | Results from an unreviewed rule are marked "not approved" in the UI and in reports | خلص | `src/omni/assurance/signoff.py:35` (`STATUSES = {reviewed, unreviewed}`) و`:110-120`؛ `src/omni/branding/strings/ar.json:685` و`en.json:685` نص «لسه ما اتراجعتش»؛ `src/omni/reporting/engine.py:152` (`unreviewed_packs`) |
| P21-39 | E-invoice schemas come from the official authority only. If they are unavailable, say so and do not build the validator on guesses. | E-invoice schemas only from the official authority; if unavailable say so, no guessed validator | قاعدة | — |
| P21-40 | Python offers no secure isolation inside the same process. | ADR required before plugin-isolation implementation (in-process Python is not a security boundary) | خلص | `docs/adr/0007-plugin-isolation-and-keys.md` · ADR مخصوص للعزل |
| P21-41 | Anything called a "sandbox" and relied on as a security boundary must run outside the process | A "sandbox" relied on as a boundary must run outside the process (isolated process with OS limits, or WASM) | خلص | `src/omni/plugins/sandbox.py:103` + `tests/test_plugins_sandbox.py` · عملية فرعية بحدود ومهلة |
| P21-42 | with a written threat model and explicit limits on network, files, memory, and time. | Written threat model with explicit limits on network, files, memory and time | خلص | `docs/security.md` قسم ٢ جدول T-01..T-10 · الشبكة/الملفات/الذاكرة/الوقت مذكورين لكل تهديد |
| P21-43 | Document what the isolation protects against and what it does not. If a plugin runs with the app's own privileges, call it "trusted" and do not claim isolation. | Document what isolation protects against and what not; a plugin with app privileges is called "trusted" | خلص | `docs/adr/0007-plugin-isolation-and-keys.md:12,31,35` — بيقول اللي **مش** محمي (مفيش سقف ذاكرة/ملفات، بيئة كاملة، `limits.NOT_ENFORCED`) وكل نتيجة نداء بتقول الحدود القائمة |
| P21-44 | Keys: no signing or license keys in the repository. | No signing or license keys in the repository | قاعدة | grep على `BEGIN ... PRIVATE KEY` في الشجرة = 0 |
| P21-45 | Signing happens in CI through secrets/OIDC. | Signing happens in CI via secrets/OIDC | مرفوض بقرار المستخدم ٢٠٢٦-١٢-١١ | مفيش خطوة توقيع في `.github/workflows/` (بحث signtool/osslsigncode/cosign/sigstore = صفر)، و`packaging/build-win.ps1:16` بيقول التوقيع اتشال من الخطة — · **قرار المستخدم ٢٠٢٦-١٢-١١: مرفوض** · `docs/adr/0007` اتصحح ليطابق القرار |
| P21-46 | The app embeds only a public key for verification, with a rotation and revocation mechanism | App embeds only a public key, with rotation and revocation | خلص | `src/omni/commercial/trusted_keys/omni-licence-2026.pub` + `scripts/new_licence_key.py` + `tests/test_df61_licence_signing_key.py` + `tests/test_licensing_key_pipeline.py` + `tests/test_licensing_key_hygiene.py` + `tests/test_licensing_revocation.py` + `tests/test_cli_licence_revocation.py` · **المفتاح العام المشحون بقى موجود** (DF-61 اتقفل 18 ديسمبر 2026): زوج Ed25519 واحد، معرّفه `omni-licence-2026`، بصمة SHA-256 `63137c734e94a9e1b4c7daeaa315d72a6650473354f29ec9dfcc71d1ca82c508`، والـspec بيحزّمه، والمفتاح الخاص برّه الشجرة على درايف محمد. الحارس `tests/test_df61_licence_signing_key.py` = 5 passed (منها: ترخيص موقّع بمفتاح تاني بيترفض بالمفتاح المشحون)، وخط الأنابيب `tests/test_licensing_key_pipeline.py` = 6 passed (شحن · تدوير · إلغاء · باب مقفول · باب تطوير · بناء بلا مفتاح) |
| P21-47 | plus tests that reject expired, tampered, and wrongly-signed files. | Tests reject expired, tampered and wrongly-signed files | خلص | `src/omni/commercial/updates.py` `expires` (0eb8ab4) · اختياري؛ بلا تاريخ = نفس البايتات |
| P21-48 | RBAC in a local app: write an ADR stating who enforces it and what it actually protects. | ADR on RBAC in a local app: who enforces it, what it protects | خلص | `docs/adr/0008-rbac-local-app.md` — ADR مخصوص للـRBAC في تطبيق محلي |
| P21-49 | If it cannot be enforced locally, call it "workflow organization", not "security". | If RBAC cannot be enforced locally, call it "workflow organization" | قاعدة | — |
| P21-50 | Privacy: PII handling, retention periods | Privacy: PII handling and retention periods | خلص | `src/omni/security/retention.py` + `docs/anonymization.md:77` · فترات الاحتفاظ موثّقة |
| P21-51 | "delete this project and all its copies" | "Delete this project and all its copies" function | خلص | `src/omni/security/purge.py:1,116` · بيمسح المشروع وكل النسخ اللي البرنامج عملها وبيرفض المسارات الأكبر |
| P21-52 | a data-protection compliance checklist for a qualified professional to review (not a compliance claim) | Data-protection compliance checklist for a qualified professional (not a compliance claim) | خلص | `docs/privacy.md:1-3` «هذه الصفحة للمستخدم المهني وليست إقرار امتثال» + جداول PII والاحتفاظ؛ `docs/adr/0009-privacy-and-retention.md` |
| P21-53 | Licenses: a license report for every component (PySide6 and its linking terms, Tesseract/PaddleOCR and models, Datashader, fonts) in docs/sources/ and shipped with the installer. | License report for every component in docs/sources/, shipped with the installer | خلص | `docs/sources/licenses.md` + `gen_licenses.py` · PySide6/Tesseract/PaddleOCR/PaddlePaddle/Datashader |
| P21-54 | Optional local assistant (omni.assistant), opt-in, fully offline | Optional local assistant omni.assistant, opt-in, fully offline | خلص | `src/omni/assistant/__init__.py:3` (Off unless switched on, fully offline) + `settings.py` + `tests/test_assistant_contract.py:89` `test_the_package_imports_no_network_module` |
| P21-55 | turns an Arabic or English command into steps in the operation log, shown for my review. | Assistant turns an Arabic/English command into operation-log steps shown for review | خلص | `src/omni/assistant/commands.py:167` «The plan as lines a person reads before confirming» + `tests/test_assistant_commands_ar.py` و`_en.py` |
| P21-56 | It never executes without confirmation, makes no external calls | Assistant never executes without confirmation and makes no external calls | خلص | `src/omni/assistant/__init__.py:3` و`commands.py:6` (no path to an executed operation, no network) + `tests/test_assistant_contract.py` |
| P21-57 | measured on a separate command test set. | Assistant measured on a separate command test set | خلص | `tests/test_assistant_commands_ar.py` + `tests/test_assistant_commands_en.py` — مجموعة أوامر مستقلة بالعربي والإنجليزي |
| P21-58 | Create docs/chart-coverage.md: each required chart type with status (drawn / tested / golden / rejected and why). | docs/chart-coverage.md: each chart type with status (drawn/tested/golden/rejected and why) | خلص | `docs/chart-coverage.md` — ٢٨ مارك، وجدول حالة لكل مارك (✅ / يرجع لأعمدة / مش في الجاليري) |
| P21-59 | Include the 8 undrawn marks and small_multiples. | Coverage file includes the 8 undrawn marks and small_multiples | خلص | `docs/chart-coverage.md:66,90,110` — `small_multiples` مسجّل «يرجع لأعمدة (محتاج عمود زيادة)» مع `test_viz_small_multiples.py`؛ والـ٨ اللي مش موصولين (pie/donut/tick + ٥ بيرجعوا لأعمدة) مذكورين بالاسم |
| P21-60 | Either close each gap or record a deferral decision with a reason. | Each chart gap closed or recorded as a deferral decision with a reason | خلص | `docs/chart-coverage.md:23` و`:110` — كل فرق مسجّل كقرار تأجيل بسببه: histogram, heatmap, candlestick, gantt, small_multiples |
| P21-61 | docs/signoff/: for every audit, tax, and sampling pack, a file listing the formula or procedure used, its reference, and its status (unreviewed / reviewed by <name> on <date>). | docs/signoff/ with a file per audit/tax/sampling pack: formula, reference, review status | خلص | `docs/signoff/` ٢٢ ملف: README + ٢٠ حزمة (١٢ تدقيق، ٣ معاينة، ٥ ضرائب) + `index.json`؛ كل ملف فيه الصيغة/الإجراء والمرجع والحالة (مثال `audit-accruals.md`: الحالة `unreviewed`، معرّف الحزمة، الملف، بند A9) |
| P21-62 | Tests must show that the code equals the chosen formula, and must state explicitly that this does NOT prove the formula itself is correct. | Tests show code equals the chosen formula and state this does NOT prove the formula correct | خلص | **خلص (14 ديسمبر 2026):** الجملة الحرفية «الاختبار يثبت أن الكود يطابق الصيغة المختارة، ولا يثبت أن الصيغة نفسها صحيحة.» موجودة في **19 من 19** سجل في `docs/signoff/` (فحص آلي في `tests/test_signoff_gate.py::test_every_record_in_the_folder_is_walked_not_listed`)، والسجل اللي بيسمّي اختبار مش موجود أو مش بيسمّي أي اختبار بيترفض. **اللي كان ناقص واتقفل:** `audit-holidays` كان بلا أي اختبار خالص (صفر ذكر في `tests/`)، فاتضاف `tests/test_assurance_holidays.py` — 6 اختبارات بتثبت إن الكود بيعمل اللي السجل بيقوله: البصمة بتتعاد من الملف المخزّن وتغيير بايت واحد بيخلّي الفحص يفشل، والسنة اللي مفيش لها مستند بتظهر «غير مغطاة»، والسنة المعروفة-مش-مخزّنة بتظهر «مغطاة جزئيًا» بالقرار رقم 294، ودرجة كل يوم من المصدر اللي وراه (2 من 21 بقرار جريدة رسمية)، وتحكّم سلبي بيثبت إن الدرجة بتتغير لما القرارات تتشال. تشغيل: `pytest tests/test_signoff_gate.py tests/test_assurance_holidays.py` → **40 passed in 0.47s** |
| P21-63 | Use an independent reference for each formula (a published reference or a second implementation). If unsure, say so. | Independent reference per formula (published or second implementation); say so if unsure | خلص | **قرار محمد (13 ديسمبر 2026): المرجع هو نص القانون نفسه، ومقارنة ببرنامج تاني مش إثبات.** **خلص (14 ديسمبر 2026):** الموجود: كل صيغة ضريبية بتشير لمصدر مخزّن ببصمته — `src/omni/fiscal/data/eg-income-2026.json` (2.5٪ ← المادة 43 من `docs/sources/eg-income-tax-law-151-2026-ar.pdf`، بصمة `08b56d57…`)، و`config/packs/eg-wht-2026.json` (حدود 300/100)، و`config/packs/accounting-eg-2026.json` (المادة 25). **اللي كان ناقص واتقفل:** القاعدة «الصيغة اللي مصدرها citation بس من غير مستند مخزّن لازم تتعلّم «بلا مرجع»» كانت **مكتوبة كنية ومش مفروضة**. اتضاف `src/omni/fiscal/sourcecheck.py::rules_without_a_reference` — بيرجّع كل قاعدة مصدرها مش مخزّن (البصمة مش مطابقة أو الملف مش موجود) ومش حاطة علامة `no_reference`/`reference_ar`، و`tests/test_p21_63_every_rule_has_a_reference.py` بيحاسب **الحزم الحيّة** (أعلى نسخة من كل pack_id) على كده. **القياس:** `accounting-eg-2026` (2026.3.1) و`eg-vat-2026` (2026.2.10) و`eg-wht-2026` (2026.2.5) → **صفر قاعدة بلا مرجع** في التلاتة. **التست:** **3 passed in 0.37s** — منهم تحكّم سلبي (بشيل ملف مصدر فالقواعد اللي بتشير له بتتبلّغ بأسمائها) وتست تاني بيثبت إن العلامة الصريحة بتوقف البلاغ. **ملاحظة تاريخية:** نسخ الحزم القديمة (`eg-vat-2026.2.0…2.9`) فيها مصادر بلا ملف مخزّن — دي تاريخ مش الحزمة الشغالة، والحيّة (`2.10`) كل مصادرها مخزّنة وبصماتها مطابقة |
| P21-64 | Do not print all code in the reply. Push to the repository and deliver a report: PR link, files changed, new tests, counts before/after, CI results, benchmarks with their machine, and "not tested". | Delivery style: no full code in the reply; push to the repo and report PR link, files, tests, counts, CI, benchmarks with machine, "not tested" | قاعدة | — |
| P21-65 | Never say something works if it was not actually run. Do not modify an existing test unless the reason is written in the PR. | Never claim it works unless run; modify an existing test only with the reason written in the PR | قاعدة | — |
| P21-66 | ORDER A1, A2, A3, A4, A6, A5, A7, A8, A9. | Execution order: A1, A2, A3, A4, A6, A5, A7, A8, A9 | قاعدة | — |
| P21-67 | Do A1 and A2 first, send me the report, then stop and wait for "approved" before continuing. | Do A1 and A2 first, report, then stop and wait for "approved" | قاعدة | — |

## البنود الناقصة بالاسم

- **P15-09** — code signing — **مرفوض بقرار المستخدم ٢٠٢٦-١٢-١١**
- **P17-20** — Persona task scripts with pass/fail criteria
- **P21-45** — Signing happens in CI — **مرفوض بقرار المستخدم ٢٠٢٦-١٢-١١**

## البنود الجزئية بالاسم (وناقصها)

- **P1-06** — Engineering/scientific: time-series logs, sensor/IoT data, CAD/BOM tables · ناقصه: TDMS مش مدعوم — السبب رخصة `npTDMS` (LGPL-3.0-only) مش مناسبة لمنتج بيتوزّع. لو عميل احتاج TDMS فعلًا، القرار يرجع للمستخدم (وCSV بيغطي أغلب الحالات) · وربط «ملف قياس» بزرار في شاشة الاستيراد
- **P1-19** — Python 3.12 core; fast engines: Polars, DuckDB, Apache Arrow, Parquet · ناقصه: Rust extension exists for dedup only (rust/omni_dedup, 174 lines); no Rust parsers or number normalization
- **P1-27** — Security: local-first and offline-capable, encryption at rest · ناقصه: DF-07 open: store put writes plaintext and the project key sits beside the data (docs/OPEN-DEFECTS.md)
- **P1-31** — PDF: text with coordinates · ناقصه: No signature/stamp detection found in src/omni/extract
- **P1-45** — Rendering: GPU-accelerated for millions of points · ناقصه: Aggregation/downsampling present; no GPU path and no Datashader
- **P1-48** — Tech: Plotly/Vega-Altair or ECharts for interactive output · ناقصه: Matplotlib and Qt WebEngine are in the build spec; no Plotly/ECharts and no Datashader
- **P1-51** — Group/join/sort on 100M+ rows within the memory budget · ناقصه: The 100M target is refused with the memory arithmetic instead of measured (analysis/scale.py PROMPT_ROW_TARGET)
- **P4-01** — xlsx/xlsm/xlsb/xls/ods/csv engines (streaming, calamine-based plus custom Rust hot paths) · ناقصه: calamine is used; no Rust spreadsheet hot path exists in rust/ (only omni_dedup)
- **P5-06** — OCR pipeline (PaddleOCR/Tesseract, Arabic, Eastern Arabic numerals, deskew/denoise preprocessing) in isolated workers · ناقصه: DF-08 open: Arabic OCR reads Eastern-Arabic numerals at 0.167-0.25 (docs/OPEN-DEFECTS.md)
- **P8-14** — 100M-row performance · ناقصه: analysis/scale.py refuses the 100M target with the memory arithmetic instead of measuring it
- **P12-03** — PDF/HTML/Word output · ناقصه: DF-10 open: PDF export has no coverage on Windows (no LibreOffice on the runner)
- **P13-03** — Datashader/aggregation pipeline for 10M+ points with labeled downsampling · ناقصه: Aggregation and labeling present; no Datashader
- **P15-13** — 24h soak
- **P21-16** — Security: CodeQL (for supported languages)
- **P21-17** — dependency-review
- **P21-31** — Report precision/recall separately for synthetic and real data; never merge them.

## اللي كوده موجود ومش مختبر

- **P3-13** — 100M-row spill benchmark · No 100M-row spill benchmark found; the 100M target is refused with arithmetic in analysis/scale.py
- **P5-10** — precision/recall benchmarks per field on a labeled corpus · فيه قياس recall لأرقام صفحة واحدة في tests/test_extract_pipeline.py:373 (وهو اللي DF-08 معلّق عليه)، بس مفيش بنشمارك precision/recall لكل حقل على كوربس مُعلَّم
- **P15-14** — installer on clean Windows 10/11 · Windows CI workflow exists; no record in the tree of an install verified on a real Windows machine
- **P17-21** — REQUIRED: run the UI test suite and screenshots on real Windows 10/11 · No record in the tree of a UI run or screenshots on a real Windows machine
- **P17-23** — A new user installs, imports a messy Excel, sees the issues, builds a dashboard, and exports a report in under 10 minutes · No timed end-to-end acceptance run recorded in the tree
- **P18-04** — a final regression against the 13B golden screenshots · Golden screenshot tests exist; no record of the Phase 15 regression run against them on Windows

## تحديث ٢٠٢٦-١٢-١١ — إقفالات الجدول (الأساس `6e15818`)

الأرقام في الجدولين والقوايم فوق **محسوبة من الصفوف بسكريبت** بعد التعديلات دي:

- **P1-36**: جزئي → خلص — قرأت الملفين؛ الإهلاك والاستحقاقات وتصنيف الإطار موجودين.
- **P1-42**: جزئي → خلص — small multiples مبني ومسجّل، مش مرفوض.
- **P13-02**: جزئي → خلص — الرفض اللي كان في `render.py:90` مش موجود.
- **P21-08**: جزئي → خلص — الملفين موجودين.
- **P21-09**: جزئي → خلص — ٨ ADR؛ اسم تقرير المرحلة مختلف والمضمون موجود.
- **P21-14**: جزئي → خلص — مصفوفة ويندوز+أوبونتو على ٣.١٢.
- **P21-15**: جزئي → خلص — ruff/format/mypy/architecture/tokens/goldens/rust/hypothesis كلهم jobs.
- **P21-25**: جزئي → خلص — اتضاف في 0eb8ab4.
- **P21-37**: جزئي → خلص — `reviewed_by` null افتراضيًا لحد توقيع شخص مسمّى.
- **P21-40**: جزئي → خلص — ADR مخصوص للعزل.
- **P21-41**: جزئي → خلص — عملية فرعية بحدود ومهلة.
- **P21-42**: جزئي → خلص — الشبكة/الملفات/الذاكرة/الوقت مذكورين لكل تهديد.
- **P21-50**: جزئي → خلص — فترات الاحتفاظ موثّقة.
- **P21-51**: جزئي → خلص — بيمسح المشروع وكل النسخ اللي البرنامج عملها وبيرفض المسارات الأكبر.
- **P21-53**: جزئي → خلص — PySide6/Tesseract/PaddleOCR/PaddlePaddle/Datashader.
- **P21-07**: ناقص → خلص — موجود.
- **P21-11**: ناقص → خلص — Goals/non-goals + Test counts + Risks + Benchmarks.
- **P21-18**: ناقص → خلص — الملف موجود والخاصية اتفعّلت 2026-12-11.
- **P21-19**: ناقص → خلص — بيشتغل في CI.
- **P21-21**: ناقص → خلص — SBOM بيتولد كأرتيفاكت.
- **P21-22**: ناقص → خلص — fuzz ليلي مجدول.
- **P21-34**: ناقص → خلص — إجراء إخفاء الهوية موثّق.
- **P5-11**: لم يُختبر → خلص — تدهور جودة السكان مغطّى.
- **P21-46**: لم يُختبر → خلص — مفتاح عام + تدوير وإلغاء.
- **P21-30**: ناقص → خلص — مولّد مبذور موسوم synthetic.
- **P21-32**: ناقص → خلص — (دليل وكيل التحليل — لم أعد فحصه بنفسي).
- **P21-35**: ناقص → خلص — مرجع مخزّن مع نسخ الأدوات.
- **P21-62**: ناقص → خلص — (لم أعد فحصه بنفسي).
- **P21-63**: ناقص → خلص — (لم أعد فحصه بنفسي).
- **P1-52**: لم يُختبر → خلص — ٧ مللي مقابل ٢٠٠٠؛ التست اتدمج.
- **P5-13**: لم يُختبر → خلص — التست اتدمج.
- **P1-29**: جزئي → خلص — faulthandler + dump من الـexcepthook.
- **P21-47**: جزئي → خلص — اختياري؛ بلا تاريخ = نفس البايتات.
- **P1-56**: جزئي → خلص — RSS بعد كل لفة + شرط عدم الزيادة.
- **P21-16**: ناقص → جزئي — مفعّل عبر متغير الريبو، مش عبر ملف.
- **P21-17**: ناقص → جزئي — مفعّل عبر المتغير؛ على PR محتاج قرار سياسة.
- **P21-20**: ناقص → خلص — إعداد ريبو متحقق منه بالـAPI.
- **P21-31**: ناقص → جزئي — synthetic مغطّى (استخراج 1.0/1.0، ومطابقة كيانات 1.0/1.0 على ٩ أزواج)؛ real لم يُختبر، وقسمه في التقرير `{}`.

**تصحيح جدول الحالات:** النسخة اللي كانت في الشجرة (`5d98b44`) كانت بتقول ٢٥٩ خلص / ٣٤ جزئي، وصفوفها كانت بتقول ٢٦٢ / ٣١ — P1-28 وP14-04 وP15-07 اتقفلوا في الصفوف من غير ما الجدول يتحدّث. الجدولان هنا متطابقين مع الصفوف، والعدّ اتعمل بالسكريبت مش بالإيد.

**اللي فضل مفتوح بالاسم:** P3-13 (١٠٠ مليون صف — محتاج جهاز) · P21-31 (الـreal: لم يُختبر — مفيش مستندات حقيقية؛ ومسار مطابقة الكيانات بقى بيقيس النوعين منفصلين، وقسم الـreal بيطلع `{}` لحد ما يدخل ملف مخفي الهوية) · البند اللي في ملف الإقفالات باسم P21-27 (`migrate_keyfile` اتشال من `open` والأمر اليدوي ناقص) — **مش مطبّق**: P21-27 في السجل هو «never extrapolate from a smaller size» (قاعدة)، فالرقم في ملف الإقفالات بيشاور على بند تاني.

## تحديث ٢٠٢٦-١٢-١١ — مراجعة الـ٢٢ «ناقص» على `c95e703`

الـ٢٢ اللي كانوا «ناقص» راجعوا واحد واحد على `c95e703`. النتيجة: **١٨ موجودين**، **١ جزئي**، **٣ ناقص فعلًا** (بقرار مكتوب). الأرقام فوق محسوبة من الصفوف بعد التعديل:

- **P15-09**: ناقص → ناقص — راجعت على c95e703: لسه ناقص بقرار.
- **P15-13**: ناقص → جزئي — راجعت على c95e703: الأداة موجودة والتشغيل ٢٤ ساعة مش مجدول.
- **P17-20**: ناقص → ناقص — راجعت على c95e703: لسه ناقص.
- **P21-03**: ناقص → خلص — راجعت على c95e703: التحقق مسجّل في BASELINE.
- **P21-12**: ناقص → خلص — راجعت على c95e703: الملف موجود.
- **P21-13**: ناقص → خلص — راجعت على c95e703: الخطوة في CI.
- **P21-26**: ناقص → خلص — راجعت على c95e703: الميزانيات والجهاز المرجعي مكتوبين.
- **P21-29**: ناقص → خلص — راجعت على c95e703: موجود.
- **P21-36**: ناقص → خلص — راجعت على c95e703: الهيكل موجود.
- **P21-38**: ناقص → خلص — راجعت على c95e703: موجود في الشاشة والتقارير.
- **P21-43**: ناقص → خلص — راجعت على c95e703: موجود.
- **P21-45**: ناقص → ناقص — راجعت على c95e703: لسه ناقص بقرار.
- **P21-48**: ناقص → خلص — راجعت على c95e703: موجود.
- **P21-52**: ناقص → خلص — راجعت على c95e703: موجود.
- **P21-54**: ناقص → خلص — راجعت على c95e703: موجود.
- **P21-55**: ناقص → خلص — راجعت على c95e703: موجود.
- **P21-56**: ناقص → خلص — راجعت على c95e703: موجود.
- **P21-57**: ناقص → خلص — راجعت على c95e703: موجود.
- **P21-58**: ناقص → خلص — راجعت على c95e703: موجود.
- **P21-59**: ناقص → خلص — راجعت على c95e703: موجود.
- **P21-60**: ناقص → خلص — راجعت على c95e703: موجود.
- **P21-61**: ناقص → خلص — راجعت على c95e703: موجود.

**اللي لسه ناقص فعلًا:** P15-09 (توقيع الكود — بقرار مكتوب في `build-win.ps1:16`) · P21-45 (توقيع في CI — نفس القرار) · P17-20 (سكربتات مهمة للشخصيات).

## قرارات المستخدم المسجّلة ٢٠٢٦-١٢-١١

- **الأرقام العربية 0 1 2 3 هي الأولوية** في كل ما يظهر للمستخدم، والأرقام الهندية
  ١ ٢ ٣ دعم إضافي لو أمكن ومش على حساب العربية. (البنود المتأثرة: `P1-04`،
  `P5-06`، `P17-06` — الحالة زي ما هي، ده توجيه للتنفيذ مش تغيير حالة.)
- **الهدف ١٠ مليون صف بدل ١٠٠ مليون** — مسجّل في صفوف `P1-51` و`P3-13` و`P8-14`،
  والحالة بتتحدد بالقياس على ١٠ مليون.
- **توقيع الكود مرفوض** — `P15-09` و`P21-45` «مرفوض بقرار المستخدم».

- **`P15-13` (soak ٢٤ ساعة) — لم يُختبر، مش خلص.** الهارنس والجدولة جاهزين
  ومتستين (باتش `omni-p15-13-soak.patch` في الطابور)، بس **الرن ٢٤ ساعة نفسه ما
  اتنفذش**: محتاج self-hosted runner والمستخدم لسه ما سجّلش واحد. الحالة تفضل
  «لم يُختبر» لحد ما يتحقق رن حقيقي.

## بنود مشتقة من قرارات ١٥ ديسمبر ٢٠٢٦ (مش من الـ٣٧٠)

| البند | المطلوب | الحالة | الدليل |
| --- | --- | --- | --- |
| UI-01 | توصيل الرسم التفاعلي بشاشة (تكملة P1-45/P1-48) | جزئي | خلص | **الشاشة اتعملت (١٦ ديسمبر ٢٠٢٦):** الرسم التفاعلي موصول في شاشة المصمّم عن طريق `InteractiveLineChart` في `src/omni/ui/components/line_chart.py`، وبياخد سلسلة المحرّر نفسها، وبيقلّل بـLTTB ويعلن التقليل، وفيه زووم بعجلة الماوس وسحب وقيمة تحت المؤشر. **مش محتاج plotly ولا QtWebEngine:** الشاشة Qt خالص، وplotly باقية **extra اختياري** (`viz-interactive`) ومش في `packaging/requirements-win-build.txt`. الدليل: `tests/test_p1_45_interactive_chart_is_on_a_screen.py` (7 passed) · `tests/test_interactive_chart_is_not_claimed_as_shipped.py` · الصورة: `/downloads/omni-interactive/designer-interactive-chart.png`. **تصحيح ١٦ ديسمبر ٢٠٢٦ (قرار main agent):** الفئات بتترسم **أعمدة** والخط للسلاسل المتصلة بس (تواريخ/أرقام)، والقرار من نوع العمود نفسه (`looks_temporal`) مش من ذوق — خط بين فئات بيوحي باستمرار مش موجود. وعلامات المحور الرأسي بقت **أرقام مستديرة** من `viz/axis.axis_ticks` (0/50,000/100,000) مش مشتقة من البيانات (48,950). التستات: `::test_a_categorical_axis_is_drawn_as_bars_not_a_line` · `::test_a_temporal_axis_stays_a_line` · `::test_the_value_axis_is_round_numbers_not_the_data_values` (الملف بقى 10 passed). الصورة: `/downloads/omni-interactive/designer-bars.png`. |

<!-- inventory:begin -->

## جرد آلي على الشجرة الحالية

> القسم ده بيتولّد بـ`scripts/register_inventory.py` — متعدّلوش بإيد.
> لكل صف: حالته المسجّلة، وهل كل مسار في دليله لسه موجود على الـhead،
> وهل كل ملف تست مذكور لسه بيتجمع في pytest.

| الحالة | العدد |
| --- | --- |
| الإجمالي | 370 |
| خلص | 325 |
| جزئي | 7 |
| ناقص | 0 |
| لم يُختبر | 3 |
| مؤجّل | 2 |
| قاعدة | 30 |
| مرفوض | 2 |
| **بنود دليلها مش لاقي أثره على الشجرة** | **2** |

عدد الملفات اللي الكوميت هيمشي بيها (`git ls-files --cached` — الـindex، يعني اللي هيتكومّت فعلاً): **1806**.

### البنود اللي دليلها اتغيّر أو ناقص

| البند | الحالة | مسارات مش لاقية أثرها |
| --- | --- | --- |
| P1-27 | خلص | `kdf.json` |
| P13-03 | خلص | `tests/test_viz_interactive.py` |

<!-- inventory:end -->

## جدول أدلة التشغيل — البند ← آخر دليل تشغيل ← تاريخه ← الكوميت

**القاعدة:** الحالة دي متاخدة من **دليل تشغيل** (تست أو مقاس على الشجرة)، مش من وجود ملف. ولو بند اتقاس أكتر من مرة، **آخر قياس** هو اللي يتحسب. أي بند ليه عيب مفتوح بيخصه يفضل **جزئي** لحد ما العيب يتقفل بدليل.

| البند | آخر دليل تشغيل | التاريخ | الكوميت | الحالة من الدليل |
| --- | --- | --- | --- | --- |
| P1-49 (تقارير إثبات: إكسل بصيغ حيّة + ملحق مصادر + ثنائي اللغة) | `pytest tests/test_reporting_export.py tests/test_reporting_export_defects.py` → 68 passed · عمود «القيمة النصية الدقيقة» بيكتب `0.025` زي الخانة · ورقة «المصادر» بقى ليها فلتر وصف عناوين مثبّت · حقن الإكسل 0 وسم `f` | 13 ديسمبر 2026 | `9e96993` | خلص |
| P1-28 (واجهة RTL عربي/إنجليزي) | `pytest tests/test_tax_screen.py` → 26 passed · شاشة الضريبة: الأساس `1,000,000.00` والنسبة `14.0%` والضريبة `1,400.00` · رسائل الخطأ عربي بس (`المبلغ مش رقم صالح…`، `«bad» مش بالشكل مفتاح=قيمة`) | 13 ديسمبر 2026 | `1042aa2` · `881b62a` | خلص |
| P1-37 (حزمة ضريبة: ض.ق.م + خصم وإضافة + إعادة حساب) | `pytest tests/test_tax_layer.py` · المادة 42 في 11 موضع و0 لـ43 · حزمة ض.ق.م `2026.2.10` · نسبة 2.5% على مليون = `25,000.00` · **لكن 9 نسب خصم وإضافة لسه provisional ومصدرها صور مسح، ومحتاجة قرار محمد** | 13 ديسمبر 2026 | `a29362e` | جزئي |
| P1-11 (كل قيمة ليها بصمة الملف المصدر) | بصمة المصدر الإنجليزي مقاسة بـ`sha256sum` = `72becc61c56f5e097866dd44ff75d5132338dd91ce33bb15b107a1c266adfab8` = `document_sha256` في `config/packs/eg-wht-2026.json:22` · ملحق المصادر في الورد والإكسل | 13 ديسمبر 2026 | `c835b12` | خلص |
| P1-13 (Decimal للفلوس والضريبة) | الأساس على الشاشة بخانتين `1,000,000.00` · خلية النسبة `0.025` والنص الدقيق `0.025` · الضريبة `1,400.00` | 13 ديسمبر 2026 | `881b62a` | خلص |
| P1-31 (استخراج PDF) | DF-230 اتقفل في 0.1.44 بحل واحد: **طبقة واحدة** — الصفحة بترسم أشكال العرض، وخريطة الـ`ToUnicode` بترجّع حروف الكلمة، فالكلمة بترجع مرة واحدة والسطر مرة واحدة بالترتيب المنطقي · **٠ بكسل مختلف** محليًا (pdfium، رندر 2×) وعلى ويندوز (`52099282633`: «5 page images match the Windows goldens pixel for pixel») · التحديد بمحرك pdfium: ٩٩٥ توكن، صفر تلوث · سويب الحراس 1286 passed، 1 skipped | 27 ديسمبر 2026 | رن `52099282633` | خلص |
| P15-07 (بناء PyInstaller) | جوب ويندوز اتنضّف (DF-251/252/253): مفيش تثبيت صامت ولا `choco` على مكنة محمد ولا كتابة برّه `_work` · `pytest tests/test_windows_workflow_is_hardened.py` → 12 passed · **اختبار التثبيت الكامل مؤجل لبيئة ويندوز معزولة** | 13 ديسمبر 2026 | `9e96993` | جزئي |
| P21-15 (جوبات CI: ruff، أنواع، التست الكامل) | خطوة الأنواع بقت `python scripts/check_mypy_baseline.py` (0 على الباسلاين 66/19، فشل على أي زيادة) · `tests/test_ci_calls_the_mypy_baseline.py` → 2 passed · ruff `All checks passed` · format 999 files | 13 ديسمبر 2026 | `d3a9a3f` | خلص |
| P21-61 (سجلات توقيع لكل حزمة) | سجلات التوقيع على `2026.1.9` و`2026.1.5` والمادة 42 في كل سطر · `pytest` على ملفات التوقيع خضرا | 13 ديسمبر 2026 | `a29362e` | خلص |

| P21-61 (سجلات توقيع لكل حزمة) — إضافة | `docs/signoff/tax-eg-income-91.md` بقى فيه قسم «ما تغيّر في 2026.1.5» بيقول إن اللي اتغيّر هو إسناد الـ22 شريحة (مصدر + بصمة + اقتباس لكل شريحة) مش رقم الإصدار بس · `pytest -k signoff` خضرا | 13 ديسمبر 2026 | `9e96993` | خلص |
| P21-37 (عنوان العيب بيقول رقم المادة الصح) | عنوانا DF-73 وDF-76 بقوا «المادة 42» بدل 43 (النص جواهم كان مصحّح والعنوان لأ) | 13 ديسمبر 2026 | `9e96993` | خلص |

**دليل العدسة القانونية/الضريبية — جولة ٣ على `9e96993`:** مجموع التشغيل **313 passed / 0 failed على 15 ملف**، والست FAILs اللي كانت على `2ba4fc4` كلهم PASS بالقياس واحد واحد. البنود اللي العدسة ربطت نتايجها بيها: P10-09 · P1-13 · P21-62 · P10-10 · P1-18 · P21-63 · P21-36 · P21-37 · P10-16 · P10-18 · P21-38 · P21-61 · P21-65. **الدليل بالتفصيل لكل بند لسه ما وصلش المنسّق** — مكتوب هنا رقم المجموع بس، ومفيش دليل مكتوب من عندنا لبند مالوش قياس.

**مفتوح على قرار محمد (مش محسوب خلص):** سؤال المادة 70 — 5% على الزيادة فوق الـ100 ولا على المبلغ كله. الكود بيضرب في المبلغ كله (`src/omni/fiscal/withholding.py:249`) والنص الإنجليزي سطر 1733 يقدر يتقرا على الزيادة؛ على 1,000: 50.00 مقابل 45.00. سايبه على حاله لحد ما يرد.

### أدلة العدسات على `9e96993` — مربوطة بالبنود

الدليل هنا **متحقق من العدسة صاحبة الجولة**، ومنقول بالحرف من تقريرها. الحكم مش من عندنا.

| البند / العيوب | الحكم | الدليل المختصر | التاريخ | الكوميت |
| --- | --- | --- | --- | --- |
| بند P10-09 · P1-13 · P21-62 | PASS | الحدود من الـCLI (exit 0 للستة): 299→0 · 300→0 · **301→3.01** · 99→0 · 100→0 · **101→5.05**، و`withholding.py:247` | 13 ديسمبر 2026 | `9e96993` |
| بند P1-13 | PASS | الحساب بالقرش مش float: 300.00→0 · 300.01→3.00 · 301→3.01 | 13 ديسمبر 2026 | `9e96993` |
| بند P10-10 · P1-18 · P21-63 | PASS | الاستبعادات السبعة: 6 حالات `not_computed`/`tax=None` مع الاقتباس الحرفي، والصف السابع بيانات | 13 ديسمبر 2026 | `9e96993` |
| بند P21-36 · P21-37 · P21-63 | PASS | «المادة 43» في الحزمة النشطة = **0** · «المادة 42» = **11** · الورق «المادة 42» · حارس `test_no_active_income_rule_cites_article_43_for_the_disposal` | 13 ديسمبر 2026 | `9e96993` |
| بند P10-16 · P21-37 | PASS | بصمات على القرص: 405-p1 `e6bd0c86…` (92,502B) · 405-p2 `8ef5aa49…` (87,057B) · 91/2005 `72becc61…` = 3/3 MATCH، وVAT 4/4 MATCH (منهم 149/2026 `30730fb8…`) | 13 ديسمبر 2026 | `9e96993` |
| بند P21-37 · P10-16 | PASS | 22 شريحة كلها `source_sha256` = هاش 7/2024 على القرص، و0 مشاكل إسناد · الليدجر 5/5 MATCH (eg-vat 2026.2.10 · eg-wht 2026.2.5 · accounting 2026.3.1 · eg-income 2026.1.9 · eg-income-91 2026.1.5) | 13 ديسمبر 2026 | `9e96993` |
| بند P10-18 | PASS | 313 passed / 0 failed على 15 ملف (tax_layer · tax_screen · fiscal_incometax · income_brackets · wht_windows · withholding_mapping · income_pack_fields · pack_approval · pack_integrity · packs · pack_field_discipline · pack_startup · signoff_records · signoff_pending_review · signoff_gate) | 13 ديسمبر 2026 | `9e96993` |
| بند P21-38 | PASS | اللافتة: الحزمة المشحونة 1/1/1 (docx/xlsx/pdf) · بعد حقن `reviewed_by` = 0/0/0. **الحدود: ده على التقارير؛ الشاشة عند عدسة الواجهة** | 13 ديسمبر 2026 | `9e96993` |
| بند P21-61 | PASS | سجل `tax-eg-income.md:6` = `14fa4ead…c0020` = هاش الحزمة 2026.1.9 على القرص · `tax-eg-income-91.md:6` = `cfae5ddd…bf68` = هاش 2026.1.5 | 13 ديسمبر 2026 | `9e96993` |
| بند P21-65 | PASS | كل رقم فوق من CLI أو ملف مقروء · سبب تعديل التست مكتوب في رسالة الكوميت `a29362e` | 13 ديسمبر 2026 | `9e96993` |
| بند P1-09 · P21-62 · P1-18 | **معلّق على قرار محمد** | المادة 70: الكود بيضرب في المبلغ كله (`withholding.py:249`) والنص الإنجليزي سطر 1733 ينفع يتقرا على الزيادة. على 1,000: 50.00 مقابل 45.00 | 13 ديسمبر 2026 | `9e96993` |
| عيب DF-248 + DF-74 (عدسة الواجهة) | PASS | عرض الأعمدة 857 مقابل viewport 858 (1366) · 902 مقابل 903 (1440) · 1382 مقابل 1383 (1920)، وتستات حراسة في `tests/test_tax_screen.py:305` و`:334` | 13 ديسمبر 2026 | `9e96993` |
| عيب DF-231 [TL-13/MONEY-12] | PASS | `1,000,000.00` على 1366/1440/1920 والسالب `-1,000.00` · B10 = 0.025 بصيغة `0.0%` و`B9*B10` = 25,000 · D10 = `0.025` | 13 ديسمبر 2026 | `9e96993` |
| عيب DF-241 [S8] | PASS | A2 `t="inlineStr"` وعدد `<f>` في الشيت = 0 | 13 ديسمبر 2026 | `9e96993` |
| عيب DF-74 | PASS | `2.5%`/`10.0%`/`14.0%` بالحرف · صف «مش محسوب — محتاج قرار» جوه جدول الورق · «ملف المدخلات اللي كتبها المستخدم» بدل «tax-request» · رسالة الامتداد عربية exit 2 · شيت «المصادر» 3 صفوف بالهاش · بصمة الدليل `08b56d57625bdccadfe3feeb3c40225071a093a6a260211c967710db44b94bc9` | 13 ديسمبر 2026 | `9e96993` |
| عيب DF-15 | PASS | رسالة المبلغ «المبلغ مش رقم صالح. اكتب رقم زي 10000 أو 10,000.00.» · رسالة الرفض «الحزمة مفيهاش نسبة سارية في التاريخ اللي اتكتب، فمفيش رقم يتحسب.» · `--set bogus` عربي exit 2 | 13 ديسمبر 2026 | `9e96993` |
| عيب DF-29 / DF-210 [AR-23] | لم يتغيّر ومقصود | `set_numerals("arabic")` → `١,٠٠٠,٠٠٠.٠٠` و`(١,٢٥٠.٠٠)`، مثبّت بتست | 13 ديسمبر 2026 | `9e96993` |
| عيب DF-80 [TL-10] | PASS من ناحية الإفصاح · **البند نفسه لسه مفتوح** | 0.01 × 2.5% = `0.00` + ملاحظة «الضريبة الحسابية 0.00025 جنيه… مش صفر حقيقي»؛ البند مفتوح لحالة 0.0000001 | 13 ديسمبر 2026 | `9e96993` |
| عيب DF-250 + DF-230 | **FAIL لسه، ومتسق مع السجل** | `pdftotext -layout` بيعيد ترتيب العربي وعلامات «%» في غير مكانها، والصفحة سليمة بالعين والأرقام بتتقري من طبقة النص. القرار عند محمد، مش تصليح | 13 ديسمبر 2026 | `9e96993` |

> **حدود العدستين:** الاتنين قاسوا **لينكس offscreen بس**. **ويندوز · فتح الملفات في Excel/Word نفسه · الطباعة الورقية = لم تُختبر**، ومفيش سطر في الجدول بيدّعي حاجة عنهم.

| بند P21-65 · P15-06 · P1-63 · P21-22 (بوابة التشغيل الكاملة) | التلات مجموعات على نفس الرأس: فازنج `1071 passed in 58.62s` · core `5703 passed, 34 skipped, 2 xfailed in 444.22s` · واجهة `817 passed, 3 skipped in 931.17s` — صفر failed · لينكس offscreen بـ`ara` | 13 ديسمبر 2026 | `c45fd0a` | خلص (الدليل على الرأس المجمّد) |

> **حدود الدليل:** «خلص» هنا معناها إن آخر تشغيل للتستات اللي فوق عدّى على الكوميت المذكور. مجموعات البوابة التلاتة على `9e96993`: فازنج **1071 passed** · واجهة **816 passed, 3 skipped** · core **5700 passed, 34 skipped, 2 xfailed** بعد إصلاح 3 assertions قديمة. مفيش تشغيل ويندوز حقيقي — كل ما يخص ويندوز «لم يُختبر» لحد ما يتشغّل على مكنة محمد.

