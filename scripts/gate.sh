#!/usr/bin/env bash
# بوابة واحدة: كل خطوات الـCI، وكود خروج واحد.
#
# السبب: مرة اتدفع كوميت و`ruff check` كان أحمر لأن اللي اتقرا آخر سطر الطبع مش
# كود الخروج. الأمر ده بيقف عند أول خطوة حمرا وبيرجع كود غير صفر، فمفيش «نسيت
# أقرا السطر».
#
#   scripts/gate.sh              # كل حاجة: ruff + format + mypy + التست الكامل
#   scripts/gate.sh --no-tests   # كل حاجة ما عدا التست (للتعديل السريع، مش للكوميت)
set -uo pipefail

cd "$(dirname "$0")/.." || exit 2
if [ -z "${PYTHON:-}" ]; then
  for candidate in python3.12 python3 python; do
    if command -v "$candidate" >/dev/null 2>&1 &&
      "$candidate" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 12) else 1)' 2>/dev/null; then
      PYTHON="$candidate"
      break
    fi
  done
fi
if [ -z "${PYTHON:-}" ]; then
  echo "no Python 3.12+ on PATH; set PYTHON=/path/to/python3.12" >&2
  exit 2
fi
run_tests=1
for argument in "$@"; do
  case "$argument" in
    --no-tests) run_tests=0 ;;
    *) echo "unknown argument: $argument" >&2; exit 2 ;;
  esac
done

failed=0
step() {
  local name="$1"; shift
  printf '== %s\n' "$name"
  "$@"
  local code=$?
  if [ "$code" -ne 0 ]; then
    printf '== %s FAILED (exit %s)\n' "$name" "$code" >&2
    failed=1
  fi
  return 0
}

# البوابة بتفحص الأرقام المولّدة، مش بتجدّدها: التجديد هنا كان بيمسح أي تحريف
# بإيد ويطلّع البوابة خضرا (عدسة أمانة السجل، جولة ٦). التجديد في
# `scripts/refresh_all.sh` وبيتكومّت.
step "generated numbers are current (start here)" "$PYTHON" scripts/start_here_numbers.py --check
step "generated numbers are current (register)" "$PYTHON" scripts/register_inventory.py --check
step "generated numbers are current (sign-off records)" "$PYTHON" scripts/signoff_numbers.py --check
step "register rows are still true (no fixed defect called open)" "$PYTHON" scripts/check_register_staleness.py --check
# كل عيب «مفتوح» لازم يشاور على تست موجود فعلًا (F-05). العدّاد بيطبع كام
# مدخل بيشاور على تست وكام لأ — الرقم ده هو اللي لازم ينزل مع الوقت.
step "open defects cite real tests" "$PYTHON" scripts/check_open_defects_cite_real_tests.py
step "ruff check" "$PYTHON" -m ruff check src tests scripts
step "ruff format --check" "$PYTHON" -m ruff format --check src tests scripts
step "mypy baseline" "$PYTHON" scripts/check_mypy_baseline.py
step "schema export" "$PYTHON" -m omni.schema_export --check
# التستات الرخيصة اللي بتقارن الوثائق بالشجرة بتشتغل **دايمًا**، حتى مع
# `--no-tests`: `CI.md` وعدّاد سجل الأعطال وأرقام النسخة بتقع عليهم، ومرة
# فاتوا على بوابة محلية بلا تستات ووقّعوا السويت على ويندوز — الرن
# `50052147252` فشل بـ٣ تستات كلها من النوع ده. ثواني، ومكسبها كبير.
step "documentation and numbers match the tree" "$PYTHON" -m pytest -q -p no:randomly \
  tests/test_ci_doc_matches_the_tree.py \
  tests/test_open_defects_count_is_true.py \
  tests/test_packaging_completeness.py \
  tests/test_start_here_head_check.py

if [ "$run_tests" -eq 1 ]; then
  step "pytest" "$PYTHON" -m pytest -q -p no:randomly
fi

# آخر خطوة: مفيش ملف مولّد متسخ. التجديد لازم يبقى متعمول ومضاف قبل البوابة،
# فمستحيل تكمّت بلوك قديم.
step "no generated file is left uncommitted" \
  git diff --quiet -- docs/START-HERE.md docs/register/OMNI-PROMPTS-REGISTER-370-items.md docs/signoff

if [ "$failed" -ne 0 ]; then
  printf '== GATE RED\n' >&2
  exit 1
fi
printf '== GATE GREEN\n'
exit 0
