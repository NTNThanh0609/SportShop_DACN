"""Gợi ý dựa trên ràng buộc + xếp hạng theo thuộc tính, không dùng machine learning.

Đơn vị đánh giá là Product cơ sở; ứng viên lọc/chấm điểm ở ProductVariant (SKU).
Chưa chọn sở thích => không tính điểm, trả danh sách đủ điều kiện theo giá.
"""
from dataclasses import dataclass
from decimal import Decimal
from catalog.models import ProductVariant


RULES_VERSION = 'v2-top3-equal-weights'
SHOE_KINDS = ('shoes', 'volleyball-shoes', 'badminton-shoes')



@dataclass
class Recommendation:
    variant: ProductVariant
    score: int | None
    reasons: list[str]
    caveats: list[str]
    matched_preferences: int = 0
    total_preferences: int = 0

    @property
    def product(self):
        return self.variant.product


LABELS = {
    'beginner': 'người mới chơi', 'intermediate': 'trình độ trung bình',
    'advanced': 'trình độ nâng cao', 'practice': 'tập luyện',
    'attack': 'thiên về tấn công', 'control': 'ưu tiên kiểm soát',
    'low': 'cổ thấp', 'high': 'cổ cao',
    'synthetic': 'da tổng hợp', 'leather': 'da tự nhiên', 'knit': 'vải dệt',
}


def preferences_for(kind, needs):
    if kind == 'racket':
        return {k: needs[k] for k in ('level', 'purpose') if needs.get(k)}
    return {k: needs[k] for k in ('collar', 'material') if needs.get(k)}


def filter_variants(needs):
    kind = needs['kind']
    qs = ProductVariant.objects.select_related('product', 'product__category', 'product__features').filter(
        is_active=True, stock__gt=0, price__lte=Decimal(needs['budget']),
        product__is_active=True, product__category__slug=kind,
    )
    if kind in SHOE_KINDS:
        qs = qs.filter(size=needs['size'], surface=needs['surface'])
    return qs.order_by('id')


def score_variant(variant, needs, preferences):
    price_text = f"{int(variant.price):,}".replace(",", ".")

    reasons = [
        f"Giá {price_text} đ không vượt ngân sách"
    ]

    if needs["kind"] in SHOE_KINDS:
        reasons.append(
            f"Có đúng cỡ {variant.size} "
            f"và loại sân {variant.surface}"
        )

    features = getattr(variant.product, "features", None)
    caveats = []

    if not preferences:
        return Recommendation(
            variant=variant,
            score=None,
            reasons=reasons,
            caveats=caveats,
            matched_preferences=0,
            total_preferences=0,
        )

    hits = 0

    for key, requested in preferences.items():

        if key == "level":
            actual = features.racket_levels if features else []
            match = requested in actual
            known = bool(actual)
            label = "Trình độ"

        elif key == "purpose":
            actual = features.racket_purposes if features else []
            match = requested in actual
            known = bool(actual)
            label = "Mục đích"

        elif key == "collar":
            actual = features.shoe_collar if features else ""
            match = requested == actual
            known = bool(actual)
            label = "Kiểu cổ"

        else:
            actual = features.shoe_material if features else ""
            match = requested == actual
            known = bool(actual)
            label = "Chất liệu"

        if match:
            hits += 1
            reasons.append(
                f"{label} khớp: "
                f"{LABELS.get(requested, requested)}"
            )

        elif not known:
            caveats.append(
                f"{label}: chưa có dữ liệu để xác nhận"
            )

        else:
            caveats.append(
                f"{label}: không khớp sở thích ưu tiên"
            )

    score = round(100 * hits / len(preferences))

    return Recommendation(
        variant=variant,
        score=score,
        reasons=reasons,
        caveats=caveats,
        matched_preferences=hits,
        total_preferences=len(preferences),
    )


def recommend(needs, *, baseline=False):
    """Trả tối đa ba Product khác nhau; baseline chỉ lọc rồi sắp giá tăng.

    baseline dùng để đánh giá ngoại tuyến theo thiết kế đề cương.
    """
    preferences = {} if baseline else preferences_for(needs['kind'], needs)
    best = {}
    for variant in filter_variants(needs):
        item = score_variant(variant, needs, preferences)
        prev = best.get(variant.product_id)
        def ranking(x):
            # Khi cùng điểm: SKU rẻ hơn, rồi mã SKU ổn định.
            return (-(x.score or 0), x.variant.price, x.variant.sku)
        if prev is None or ranking(item) < ranking(prev):
            best[variant.product_id] = item
    results = list(best.values())
    results.sort(key=lambda x: (-(x.score or 0), x.variant.price, x.variant.product_id))
    return results[:3]

