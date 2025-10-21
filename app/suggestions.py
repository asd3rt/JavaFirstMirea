from __future__ import annotations

from typing import Dict, List

from .cost_model import CostBreakdown


def generate_suggestions(breakdown: CostBreakdown) -> List[str]:
    total = breakdown.total_cost or 1.0
    share_materials = breakdown.total_materials / total
    share_labor = breakdown.total_labor / total
    share_overhead = breakdown.total_overhead / total

    suggestions: List[str] = []

    # Materials-focused suggestions
    if share_materials >= 0.6:
        suggestions.append(
            "Материалы составляют высокий удельный вес. Пересмотрите спецификации, ищите альтернативы или удешевители."
        )
        suggestions.append(
            "Переговоры с ключевыми поставщиками: скидки за объём/предоплату, консигнация, тендер."
        )
        suggestions.append(
            "Оптимизируйте запасы: ABC/XYZ-анализ, сокращение мёртвых остатков, Just-in-Time."
        )

    # Labor-focused suggestions
    if share_labor >= 0.35:
        suggestions.append(
            "Высокая доля труда: стандартизируйте операции, внедрите 5S/SMED, кросс-обучение."
        )
        suggestions.append(
            "Используйте нормирование и контроль простоев, мотивацию за производительность."
        )

    # Overhead-focused suggestions
    if share_overhead >= 0.25:
        suggestions.append(
            "Накладные значимы: энергоаудит (переход на LED/ночные тарифы), оптимизация аренды/логистики."
        )
        suggestions.append(
            "Аутсорсинг непрофильных функций, пересмотр ИТ/связи, консолидируйте поставщиков услуг."
        )

    # Generic suggestions
    suggestions.append(
        "Внедрите контроль бюджета по статьям (материалы/труд/накладные) и ежемесячный variance-анализ."
    )
    suggestions.append(
        "Создайте карту чувствительности себестоимости: +5-20% по ключевым драйверам и план действий."
    )

    return suggestions
