# بناء OmniAnalyzer من السورس

هذا الملف مكتوب لمن يفتح المشروع لأول مرة. كل أمر مكتوب بالحرف، وكل مسار مذكور كما يظهر بعد فك الضغط.

## 1) البرامج المطلوبة

| البرنامج | الإصدار | من أين |
| --- | --- | --- |
| Windows | 10 أو 11، 64 بت | نظام التشغيل |
| Python | **3.12.x** (64 بت) | https://www.python.org/downloads/windows/ |
| pip | يأتي مع Python | يُحدَّث في الخطوة 3 |
| Microsoft Visual C++ Redistributable | 2015–2022 (x64) | https://aka.ms/vs/17/release/vc_redist.x64.exe |

مهم عند تثبيت Python: علّم على **Add python.exe to PATH** في أول شاشة.

للتأكد أن Python في المسار، افتح PowerShell واكتب:

```powershell
py -3.12 --version
```

المتوقع أن يظهر `Python 3.12.x`. لو ظهر `3.10` أو `3.11` فالبناء سيفشل لأن المشروع يطلب `>=3.12`، وعليك تثبيت 3.12 من الرابط أعلاه.

## 2) فك الضغط

```powershell
Expand-Archive -Path omnianalyzer-src-<short>.zip -DestinationPath C:\OmniAnalyzer
cd C:\OmniAnalyzer\omnianalyzer
type COMMIT
```

`<short>` هو أول ٧ حروف من الكوميت، والاسم الكامل جوه `COMMIT` مع `tree:` و`oneline:`
— السطر ده هو اللي بيقول إن الحزمة هي الكوميت الصح (خطوة صفر في
`packaging/WINDOWS-BUILD-STEPS.md`). الحزمة بتتولد بـ`scripts/make_source_zip.py`
أو `scripts/make_source_zip.sh`، والاتنين بيكتبوا نفس الاسم ونفس الفولدر
`omnianalyzer/` جوّه.

المجلد `omnianalyzer` بعد الفك يحتوي: `pyproject.toml` و`src` و`tests` و`packaging` و`docs` و`schemas` و`config` و`README-BUILD.md` و`COMMIT`.

## 3) إنشاء بيئة وتثبيت المتطلبات

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[ui]"
```

لو ظهر خطأ في سياسة PowerShell عند التفعيل:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## 4) التحقق قبل أي بناء

```powershell
omni-desktop --check
```

المتوقع سطرين مثل:

```
OmniAnalyzer 0.1.8: دفتر أستاذ تجريبي • 36 صفًا • 6 عمودًا • 14 تبويبًا • المظهر light
commercial=False licence=open
```

السطر التاني بيقول إن مفتاح الترخيص مش موجود (الطبقة التجارية مقفولة)؛ في النسخة
المرخّصة بيطلع `commercial=True`.

لفتح الواجهة نفسها:

```powershell
omni-desktop
```

ولفتح ملف عندك:

```powershell
omni-desktop --file "C:\data\ledger.xlsx" --sheet "الدفتر"
```

الصيغ المدعومة الآن: `csv`, `tsv`, `xlsx`, `xlsm`, `parquet`.

## 5) بناء ملف exe

**قبل البناء — OCR:** الـspec بيرفض يبني لو مجلد `vendor/tesseract` مش موجود
(`this build would ship without OCR: vendor/tesseract is missing`). جهّز المجلد
زي ما `BUNDLED-OCR.md` بيقول، أو ابني نسخة بلا OCR **بقصد** بـ
`$env:OMNI_ALLOW_NO_OCR = "1"`. البناء العادي بلا واحد من الاتنين بيقف عند الخطوة دي.

```powershell
pip install "pyinstaller==6.22.3"
pyinstaller packaging\omnianalyzer.spec
```

مكان الناتج:

```
dist\OmniAnalyzer\OmniAnalyzer.exe
```

هذا مجلد كامل (Program Files-style): انسخ المجلد `dist\OmniAnalyzer` كما هو. تشغيل `OmniAnalyzer.exe` لا يحتاج Python ولا تثبيت أي شيء.

لو أردت ملفًا واحدًا بدل مجلد، استبدل أمر البناء بـ:

```powershell
pyinstaller --noconfirm --onefile --windowed --name OmniAnalyzer `
  --add-data "src\omni\ui\tokens;omni/ui/tokens" `
  --add-data "src\omni\ui\fonts;omni/ui/fonts" `
  --add-data "schemas;schemas" --add-data "config;config" `
  --paths src src\omni\desktop.py
```

الناتج حينها: `dist\OmniAnalyzer.exe`.

## 6) تشغيل الاختبارات (اختياري لكنه أسرع طريقة للتأكد أن كل شيء سليم)

```powershell
pip install -e ".[dev,ui]"
python -m pytest -q
```

## 7) لو حصل خطأ

| الرسالة | السبب | الحل |
| --- | --- | --- |
| `requires-python >=3.12` | Python قديم | ثبّت 3.12 واستخدم `py -3.12 -m venv .venv` من جديد |
| `No module named omni` | لم يُثبَّت المشروع | `pip install -e ".[ui]"` من مجلد المشروع |
| `DLL load failed` عند التشغيل | Visual C++ غير مثبت | ثبّت `vc_redist.x64.exe` |
| `PySide6` ناقص | ثُبّت بدون `[ui]` | `pip install -e ".[ui]"` |
| النافذة لا تفتح في الطرفية | تشغيل على سيرفر بلا شاشة | استخدم `--check` للتحقق، أو شغّل على جهاز به شاشة |

## 8) ما تم اختباره فعليًا

- بناء من مجلد نضيف بعد فك الزيب: نجح على Linux بنفس الأوامر أعلاه (باستثناء مسارات `.venv\Scripts` التي تخص Windows).
- `omni-desktop --check` بعد التثبيت: يطبع سطر الإصدار والبيانات.
- بناء exe على Windows: **لم يُختبر بعد** — يحتاج جهاز Windows أو بيئة Wine، والخطوات أعلاه هي المطلوبة حرفيًا.
