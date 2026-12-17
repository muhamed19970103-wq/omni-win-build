#!/usr/bin/env bash
# جدّد كل الأرقام المولّدة — أمر مستقل، **مش جوه البوابة**.
#
# السبب: `gate.sh` كان بيشغّل التجديد قبل الفحص، فأي رقم محرّف بإيد كان
# البوابة بتمسحه بصمت وبتطلع خضرا (عدسة أمانة السجل، جولة ٦). البوابة بتفحص،
# والتجديد قرار واعي بيتاخد لما تضيف أو تشيل ملفات، وناتجه بيتكومّت.
#
#   scripts/refresh_all.sh   # جدّد، وبعدها git add -A، وبعدها scripts/gate.sh
set -uo pipefail
cd "$(dirname "$0")/.." || exit 2
PYTHON="${PYTHON:-python3}"
"$PYTHON" scripts/start_here_numbers.py --write || exit 1
"$PYTHON" scripts/register_inventory.py --write || exit 1
"$PYTHON" scripts/signoff_numbers.py --write || exit 1
"$PYTHON" scripts/count_open_defects.py --write > /dev/null || exit 1
exit 0
