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

step "refresh generated numbers" bash scripts/refresh_start_here.sh
step "ruff check" "$PYTHON" -m ruff check src tests scripts
step "ruff format --check" "$PYTHON" -m ruff format --check src tests scripts
step "mypy baseline" "$PYTHON" scripts/check_mypy_baseline.py
step "schema export" "$PYTHON" -m omni.schema_export --check
if [ "$run_tests" -eq 1 ]; then
  step "pytest" "$PYTHON" -m pytest -q -p no:randomly
fi

if [ "$failed" -ne 0 ]; then
  printf '== GATE RED\n' >&2
  exit 1
fi
printf '== GATE GREEN\n'
exit 0
