# CI في المستودع ده / CI in this repository

**الملف اللي بيبني ويندوز هو `.github/workflows/windows.yml` بس.** بيتشغّل
بـ`workflow_dispatch` بس، ومحتاج input إجباري اسمه `expected_sha` (40 حرف hex):
أول خطوة في جوب البناء بتطبع `GITHUB_SHA` وبتوقف الجوب قبل أي بناء لو مش هو نفس
الكوميت المطلوب. دقايق ويندوز بتتحاسب الضعف، والريبو خاص.

**The only workflow that builds Windows is `.github/workflows/windows.yml`.**
It is started by `workflow_dispatch` only, with a required `expected_sha` input (40
hex characters): the first step of the build job prints `GITHUB_SHA` and stops the
job before anything is built unless it is that commit.

الشجرة فيها وركفلوهات تانية كتير، وبعضها بيشتغل لوحده. الجدول تحت هو الحقيقة،
و`tests/test_ci_doc_matches_the_tree.py` بيقارنه بالملفات نفسها: أسماء الملفات
والزناد والجوبات لازم تطابق الشجرة، فالسطور دي مش ممكن تقدم لوحدها. أرقام
الاختبارات اللي مكتوبة تحت مش جزء من المقارنة دي — العدد الحالي في
`python scripts/start_here_numbers.py`.

The tree carries other workflows, and some of them start on their own. The table
below is the fact, and `tests/test_ci_doc_matches_the_tree.py` compares it against
the files themselves so it cannot go stale.

<!-- workflows:begin -->
| الملف / File | الزناد / Trigger | الجوبات / Jobs |
| --- | --- | --- |
| `build-windows.yml` | `workflow_dispatch` | `build` · `smoke` · `diagnose` · `installer` |
| `ci.yml` | `push` (main) · `workflow_dispatch` | `quality` · `fuzz` · `windows-paths` · `build` |
| `connectors-db-extra.yml` | `workflow_dispatch` | `real-servers-mssql-oracle` |
| `connectors-db.yml` | `workflow_dispatch` | `real-servers` |
| `nightly.yml` | `schedule` · `workflow_dispatch` | `fuzz` · `soak-smoke` · `soak-24h` · `benchmarks` |
| `public-build.yml` | `workflow_dispatch` | `suite` · `button-sweep` · `installer` · `release` |
| `benchmarks-windows.yml` | `workflow_dispatch` | `bench` |
| `crash-ab-windows.yml` | `workflow_dispatch` | `crash-plain` · `crash-pumped` |
| `diagnose-windows.yml` | `workflow_dispatch` | `diagnose` |
| `goldens-windows.yml` | `push` (next, main) · `pull_request` (main) · `workflow_dispatch` | `goldens` · `pdf-pages` · `skips` · `crash` |
| `soak-windows.yml` | `workflow_dispatch` · `schedule` | `soak-ui` · `reporting-libreoffice` · `session-windows` |
| `pdf-text-windows.yml` | `workflow_dispatch` | `pdf-text` |
| `ui-screenshots.yml` | `workflow_dispatch` | `screens` |
| `ui-windows.yml` | `workflow_dispatch` | `ui-windows` |
| `pr-checks.yml` | `pull_request` · `workflow_dispatch` | `ubuntu` |
| `security.yml` | `pull_request` · `workflow_dispatch` | `codeql` · `dependency-review` |
| `verification.yml` | `workflow_dispatch` | `checks` · `dependencies` |
| `windows.yml` | `workflow_dispatch` | `build-and-gate` · `ui-linux` · `suite-linux` |
<!-- workflows:end -->

`public-build.yml` runs `button-sweep` on Windows before packaging. It launches the
application from source with synthetic data and clicks each enabled control in its
tab sweep, one process per tab. A failed click blocks the installer and release.
This is separate from the checks that run after installing the built application.

The installer job then runs `--selftest` on the **installed** executable, after the
silent install and before the heavy check and the uninstall: a 120-second timeout,
stdout, stderr and the exit code written to `installed-selftest.log`, a non-zero
code or a missing `selftest: ok` line stops the job, and the log is uploaded as the
`installed-selftest-log` artifact with `if: always()` so a failed run still carries
its evidence. The release job needs the installer job, so a build whose installed
exe cannot open its own window, take the table and export rows never becomes a
release. The guard is
`tests/test_the_tree_at_the_tag_describes_itself.py::test_the_installed_executable_must_pass_its_selftest_before_release`.


## اللي بيشتغل لوحده / What starts by itself

<!-- automatic:begin -->
| الزناد | الوركفلو | السبب المسجّل |
| --- | --- | --- |
| `push` على `main` | `ci.yml` | الفحص الرخيص اللي بيمسك الغلط بدري (لينت وتايبس وتستات محدودة). بوابة بتحتاج حد يفتكر يشغّلها مش بوابة |
| `pull_request` | `pr-checks.yml` | جوب واحد على أوبنتو بمدة محدودة |
| `pull_request` | `security.yml` | فاحصات (CodeQL + dependency review)، مش رن تست، ومراجعة التبعيات مالهاش طريق غير الـPR نفسه |
| `schedule` | `nightly.yml` | الفازنج كله (العدد الحالي من `scripts/start_here_numbers.py`) في حدود دقيقة على جهاز واحد، مش عملي على كل PR |
| `push` على `next`/`main` و`pull_request` على `main` | `goldens-windows.yml` | الـgolden هو الحارس الوحيد على تغيير تصميم في ويندوز، وحراسة محدش بيشغّلها مش حراسة (DF-265). الجولة دي **بتقارن بس** ومبتولّدش: التوليد `workflow_dispatch` بمدخل `regen` بعد مراجعة مكتوبة |
> **`ui-windows.yml` (DF-24):** الثمانية ملفات واجهة اللي في `ui-linux` بيتشغّلوا واحد واحد على `windows-2022`.
> **بيقيس بس ومابيقفلش بوابة** (`continue-on-error`) لحد ما الأرقام تستقر — البرنامج بيتشحن لويندوز وكل قياس
> الواجهة كان بيتقاس على لينكس.

| `schedule` | `soak-windows.yml` | حرايس تصدير PDF (١٧ تست في `reporting-libreoffice`) وجلسة الثلاثين دقيقة (`session-windows`) بتتخطى في كل رن لأن LibreOffice مش متسطّب على مكنة السويت. رن أسبوعي (اتنين ٠٤:٠٠ UTC) بيسطّب المحوّل ويشغّلهم بجد. جوب ٢٠٠ دورة (`soak-ui`) مقفول على `workflow_dispatch` لأنه مش اختبار بل استنزاف |
<!-- automatic:end -->

الأسباب دي مكتوبة كمان في `tests/test_workflows_are_manual_only.py`، والتست بيمنع
أي زناد تلقائي تاني في أي وركفلو.

`nightly.yml` فيه جوب `soak-24h` على مشغّل self-hosted بلabels
`[self-hosted, linux, soak]` — ده مشغّل لينكس منفصل، مش المشغّل اللي بيبني ويندوز.

## `windows.yml` — تلات جوبات / three jobs

**١. `build-and-gate`** — ويندوز. ده اللي بيطلّع النتيجة، بالترتيب:

1. بوابة الـcommit: تطبع `expected_sha` و`GITHUB_SHA` وتخرج `exit 1` قبل أي بناء
   لو مش متطابقين.
2. Python 3.12 + `pip install -r packaging/requirements-win-build.txt` + `pip install -e .`.
3. `ruff check` / `ruff format --check` / `scripts/check_mypy_baseline.py` — كلها بكود الخروج.
4. تجهيز OCR (Tesseract + `ara`/`eng`/`osd` في `vendor/tesseract`) وسؤال الحارس
   `packaging/ocr_bundle.py:problems`.
5. بناء `packaging/omnianalyzer.spec` (PyInstaller).
6. بوابات على الـexe المبني: `--version` · `--ocr-check` · `--check` ·
   `--check --file <csv>` · `--check --file <pdf>` · فتح النافذة الحقيقية.
7. `--selftest` على الـexe: الجدول فتح بصفوف، الشاشات (تحليل + فحص) خدوا الجدول،
   والتصدير كتب ملف فيه صفوف. أول فحص بيفشل بيوقف الجوب.
8. مثبّت Inno Setup + أرشيف 7z، وبعدين **تثبيت صامت**، و`--selftest` تاني على
   النسخة المثبتة، وبعدها إزالة التثبيت.
9. لقطات الشاشات (`scripts/capture_shell.py`) ورفعها كـartifact، ورفع الـexe
   والمثبّت ولوجات البوابات.
10. آخر خطوة بتنضّف `_work` بتاع المشغّل.

**٢. `ui-linux`** و**٣. `suite-linux`** — على `ubuntu-latest`: ملفات الواجهة
والثيم كل ملف في عملية لوحده، والسويت الكاملة. أي واحد فيهم بيفشل بيحمّر
الوركفلو، ومش بيمنع جوب ويندوز من إنه يبني ويقيس ويطلّع أرقام.

## حدوده / Limits

- **مفيش شاشة على سيرفرات GitHub.** `QT_QPA_PLATFORM=offscreen` بيبني النافذة
  ويعدّ التابات، وده **مش بديل عن الفحص البصري** (عنوان النافذة، الخطوط، RTL) —
  ده بيفضل على جهاز ويندوز حقيقي.
- **الـOCR نفسه مش بيتقاس هنا:** البوابات بتتأكد إن المحرّك موجود وإنه بيشوف
  `ara`، مش إن صفحة عربية ممسوحة رجعت كلام صح. ده محتاج صفحة حقيقية على ويندوز.
- **مفيش رن واحد اشتغل من ١٢ ديسمبر ٢٠٢٦:** GitHub Actions موقوف على الحساب
  (فوترة) لحد ٢٠٢٧-٠١-٠١، والمشغّل الـself-hosted لسه مش شغال. اللي في الملف ده
  مُعدّ ومقروء، مش مُنفَّذ.

## ملفات الوركفلو التانية / the other workflow files

- `build-windows.yml` — نسخة قديمة من بناء ويندوز، `workflow_dispatch` بس، ومالهاش
  خطوة vendor للـOCR: لو اتشغّلت بإيدها بتفشل عند PyInstaller. `windows.yml` هو
  المسار اللي بيتسلّم منه.
- `verification.yml` — فحوص وتحقّق تبعيات على matrix، يدوي.
- `connectors-db.yml` و`connectors-db-extra.yml` — اختبارات موصّلات على سيرفرات
  حقيقية، يدوي.
