"""مسح اعتمادية الرسوم الثقيلة جوه البناء المتجمّد (P13-03).

الشغل الحقيقي لسه مكتوبش: الملف ده **مسبار** بيتشغّل من المثبت نفسه
(`OmniAnalyzer.exe --jit-check`) عشان نعرف بدري — قبل أي ٣٠ ساعة شغل — هل
numba/llvmlite بيشتغلوا جوه تطبيق PyInstaller one-file على ويندوز: الـDLLs
بتتفك على مسار حقيقي، ومجلد كاش الـJIT قابل للكتابة، والتجميع بيرجع رقم.

مفيش رقم مكتوب بالإيد هنا: كل رقم في السطر المطبوع بيتحسب في اللحظة.
"""

from __future__ import annotations

import time
from typing import Any

#: عدد النقط في المسبار: كفاية عشان يشغّل الـJIT ويقيس التجميع، ومش تقيل
#: على مكنة بناء مشغولة.
PROBE_POINTS = 2_000_000


def jit_probe(points: int = PROBE_POINTS) -> str:
    """شغّل numba وdatashader فعلًا وارجع سطر بالنتيجة.

    أي فشل بيرجع سطر فيه السبب بدل ما يرمي: المسبار غرضه يقول الحقيقة،
    والفشل نفسه نتيجة.
    """
    import numpy as np  # noqa: PLC0415 - المسبار بيحمّل وقت ما يتشغّل بس

    try:
        import datashader as ds  # noqa: PLC0415
        import llvmlite  # noqa: PLC0415
        import numba  # noqa: PLC0415
        import pandas as pd  # noqa: PLC0415
    except Exception as error:  # noqa: BLE001 - الفشل هو النتيجة
        return f"jit: unavailable ({type(error).__name__}: {error})"

    started = time.perf_counter()
    try:

        @numba.njit(cache=True)  # type: ignore[misc]
        def total(values: Any) -> float:
            running = 0.0
            for value in values:
                running += value
            return running

        values = np.linspace(0.0, 1.0, points)
        summed = float(total(values))
        jit_seconds = time.perf_counter() - started

        frame = pd.DataFrame(
            {
                "x": np.random.default_rng(7).random(points),
                "y": np.random.default_rng(11).random(points),
                "v": np.ones(points),
            }
        )
        canvas = ds.Canvas(plot_width=200, plot_height=200)
        aggregate = canvas.points(frame, "x", "y", ds.count("v"))
        cells = int(np.count_nonzero(np.asarray(aggregate)))
        total_seconds = time.perf_counter() - started
    except Exception as error:  # noqa: BLE001 - الفشل هو النتيجة
        return f"jit: failed after {time.perf_counter() - started:.2f}s ({type(error).__name__}: {error})"

    return (
        f"jit: numba {numba.__version__} · llvmlite {llvmlite.__version__} · "
        f"datashader {ds.__version__} · {points:,} points · sum {summed:.1f} · "
        f"{cells:,} cells · jit {jit_seconds:.2f}s · total {total_seconds:.2f}s"
    )
