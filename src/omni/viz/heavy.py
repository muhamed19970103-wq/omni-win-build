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
PROBE_POINTS = 10_000_000


def jit_probe(points: int = PROBE_POINTS) -> str:
    """شغّل مسار datashader/numba الحقيقي وارجع سطر بالنتيجة.

    المسبار القديم كان بيعرّف دالة `@numba.njit` **جوه** الدالة، فـnumba كان
    بيدوّر على سورسها بـ`inspect.getsource` ومايلاقيهوش في الملف المتجمّد:
    `OSError: could not get source code`. ده كان بيقيس حاجة مش موجودة في
    البرنامج أصلًا (مفيش دالة njit مكتوبة في كودنا)، وكان بيخفي السؤال الحقيقي:
    هل كيرنلات datashader نفسها بتشتغل جوه الملف المتجمّد؟

    المسبار ده بيقيس اللي المستخدم بيشوفه: تجميع ١٠ مليون نقطة على قماشة
    1200×700 + الرسم، بالزمنين، وبأي استثناء بالحرف.
    """
    import numpy as np  # noqa: PLC0415 - المسبار بيحمّل وقت ما يتشغّل بس

    try:
        import datashader as ds  # noqa: PLC0415
        import datashader.transfer_functions as tf  # noqa: PLC0415
        import llvmlite  # noqa: PLC0415
        import numba  # noqa: PLC0415
    except Exception as error:
        return f"jit: unavailable ({type(error).__name__}: {error})"

    from omni.viz.heavy import heavy_points  # noqa: PLC0415 - مشترك مع الشاشة

    frame = heavy_points(points)
    started = time.perf_counter()
    try:
        canvas = ds.Canvas(plot_width=1200, plot_height=700)
        aggregate = canvas.points(frame, "x", "y", ds.count())
        aggregate_seconds = time.perf_counter() - started
        render_started = time.perf_counter()
        image = tf.shade(aggregate, cmap=["#000000", "#ffffff"])
        render_seconds = time.perf_counter() - render_started
        cells = int(np.count_nonzero(np.asarray(aggregate)))
        if image is None:
            return "jit: failed (datashader رجّع صورة فاضية)"
    except Exception as error:
        elapsed = time.perf_counter() - started
        return f"jit: failed after {elapsed:.2f}s ({type(error).__name__}: {error})"

    return (
        f"jit: numba {numba.__version__} · llvmlite {llvmlite.__version__} · "
        f"datashader {ds.__version__} · {points:,} points · {cells:,} cells · "
        f"aggregate {aggregate_seconds:.2f}s · first render {render_seconds:.2f}s"
    )


def heavy_points(points: int) -> Any:
    """نقاط الاختبار: نفس الشكل في المسبار وفي الشاشة، ومولّدة بنفس البذرة."""
    import numpy as np  # noqa: PLC0415
    import pandas as pd  # noqa: PLC0415

    generator = np.random.default_rng(7)
    return pd.DataFrame(
        {
            "x": generator.random(points, dtype="float32"),
            "y": generator.random(points, dtype="float32"),
        }
    )
