#!/usr/bin/env bash
# جدّد بلوك START-HERE قبل الفحص، عشان حارس سطر الرأس ما يفشلش كل دفعة.
#
# البلوك فيه رقم الرأس، والكوميت اللي بيكتبه بيحرّك الرأس بنفسه، فتجديده جزء من
# البوابة مش خطوة يدوية.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 2
PYTHON="${PYTHON:-python3}"
"$PYTHON" scripts/start_here_numbers.py --write || exit 1
"$PYTHON" scripts/register_inventory.py --write || exit 1
"$PYTHON" scripts/count_open_defects.py > /dev/null || exit 1
exit 0
