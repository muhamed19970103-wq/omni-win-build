"""المحرّكات اللي كانت مبنية وبلا طريق من الشاشة.

ثمانية باكات في `docs/access-map.md` كان صفر موديول فيها موصول: `business` ·
`engineering` · `datasci` · `security` · `bank` · `batch` · `service` ·
`notebook`. الموديول ده بيدي كل محرك **مُهايئ** واحد بيشتغل على الجدول المفتوح
فعلًا، ويرجّع نتيجة شكلها واحد للواجهة — فالشاشة ما بتعرفش حاجة عن دواخل
المحرّكات، والمحرك ما بيعرفش حاجة عن الواجهة.
"""

from omni.engines.adapters import (
    ADAPTERS,
    EngineError,
    EngineResult,
    adapter,
    run_engine,
)

__all__ = ["ADAPTERS", "EngineError", "EngineResult", "adapter", "run_engine"]
