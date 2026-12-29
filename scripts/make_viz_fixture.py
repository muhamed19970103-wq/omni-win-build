"""عيّنة العرض الكبيرة (١٠ ملايين صف) — مولّدة ببذرة ثابتة، مش بيانات حقيقية.

أربع تستات بتقيس الـvirtualization وزمن التحديث على `/tmp/viz-10m.parquet`،
والملف مش في الشجرة (٢٥٢ ميجابايت). النتيجة: الحارس بيتخطى في كل رن، والرقم
اللي بنقوله عن الأداء مش مقيس في أي مكان (فجوة تغطية ٤-ب).

الأمر:
    python scripts/make_viz_fixture.py --out /tmp/viz-10m.parquet
    python scripts/make_viz_fixture.py --rows 2000 --out /tmp/small.parquet

الأعمدة هي اللي التستات بتتوقعها: `x` و`y` و`v` (floats) و`region` (٠ إلى ٣).
البذرة ثابتة (`default_rng(7)`)، فإعادة التوليد بتدي نفس الملف — وده اللي
بيخلي قياس الأداء قابل للتكرار.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import polars as pl

#: البذرة اللي اتولدت بيها العيّنة الأصلية، ومكتوبة في تقرير المرحلة ١٢.
SEED = 7

#: عدد الصفوف الافتراضي.
ROWS = 10_000_000

#: عدد المناطق في عمود `region` — التستات بتختار منها القيم ٠ إلى ٣.
REGIONS = 4


def frame(rows: int = ROWS, *, seed: int = SEED) -> pl.DataFrame:
    """الإطار نفسه اللي التستات بتقيس عليه."""
    rng = np.random.default_rng(seed)
    return pl.DataFrame(
        {
            "x": rng.normal(size=rows).astype("float64"),
            "y": rng.normal(size=rows).astype("float64"),
            "v": rng.random(size=rows).astype("float64"),
            "region": rng.integers(0, REGIONS, size=rows, dtype="int64"),
        }
    )


def write(path: Path, rows: int = ROWS, *, seed: int = SEED) -> Path:
    """اكتب العيّنة على القرص وارجع المسار."""
    path.parent.mkdir(parents=True, exist_ok=True)
    frame(rows, seed=seed).write_parquet(path)
    return path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="/tmp/viz-10m.parquet")
    parser.add_argument("--rows", type=int, default=ROWS)
    parser.add_argument("--seed", type=int, default=SEED)
    arguments = parser.parse_args(argv)
    path = write(Path(arguments.out), arguments.rows, seed=arguments.seed)
    print(f"{path} · {arguments.rows:,} rows · {path.stat().st_size:,} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
