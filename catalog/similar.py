
from decimal import Decimal

from catalog.models import ProductVariant
from recommender.forms import RecommendForm
from recommender.services import (
    Recommendation,
    SHOE_KINDS,
    preferences_for,
    score_variant,
)


def valid_needs(raw, category_slug):
    """Chi su dung nhu cau session khi hop le va dung danh muc."""
    if not isinstance(raw, dict):
        return None

    form = RecommendForm(raw)

    if (
        form.is_valid()
        and form.cleaned_data["kind"] == category_slug
    ):
        return form.cleaned_data

    return None


def similarity_points(source, candidate):
    """Dem cac dac diem tuong dong co du lieu."""
    points = 0

    if (
        source.brand
        and candidate.brand
        and source.brand.casefold() == candidate.brand.casefold()
    ):
        points += 1

    a = getattr(source, "features", None)
    b = getattr(candidate, "features", None)

    if not a or not b:
        return points

    if source.category.slug == "racket":
        if set(a.racket_levels or []) & set(b.racket_levels or []):
            points += 1

        if set(a.racket_purposes or []) & set(b.racket_purposes or []):
            points += 1

    else:
        if (
            a.shoe_collar
            and a.shoe_collar == b.shoe_collar
        ):
            points += 1

        if (
            a.shoe_material
            and a.shoe_material == b.shoe_material
        ):
            points += 1

    return points


def find_alternatives(
    product,
    saved_needs=None,
    *,
    size="",
    surface="",
    limit=4,
):
    """
    Tim san pham thay the:
    - Cung danh muc, dang ban, con hang
    - Loai bo chinh san pham dang xem
    - Neu co nhu cau: giu ngan sach va uu tien
    - Neu chon size/san: loc chinh xac SKU tuong ung
    - Moi san pham chi xuat hien mot lan
    """
    kind = product.category.slug
    needs = valid_needs(saved_needs, kind)

    preferences = (
        preferences_for(kind, needs)
        if needs
        else {}
    )

    qs = ProductVariant.objects.select_related(
        "product",
        "product__category",
        "product__features",
    ).filter(
        is_active=True,
        stock__gt=0,
        product__is_active=True,
        product__category_id=product.category_id,
    ).exclude(
        product_id=product.pk,
    )

    if needs:
        qs = qs.filter(
            price__lte=Decimal(needs["budget"])
        )

    exact_size = (size or "").strip()[:12]
    exact_surface = (surface or "").strip()[:12]

    if kind in SHOE_KINDS:
        if not exact_size and needs:
            exact_size = needs.get("size", "")

        if not exact_surface and needs:
            exact_surface = needs.get("surface", "")

        if exact_size:
            qs = qs.filter(size=exact_size)

        if exact_surface:
            qs = qs.filter(surface=exact_surface)

    # Gia tham chieu cua san pham dang xem.
    reference_price = (
        product.variants.filter(is_active=True)
        .order_by("price")
        .values_list("price", flat=True)
        .first()
    )

    best_by_product = {}

    for variant in qs.order_by("pk"):
        similarity = similarity_points(
            product,
            variant.product,
        )

        if needs:
            item = score_variant(
                variant,
                needs,
                preferences,
            )
        else:
            reasons = [
                f"Cùng danh mục {product.category.name}",
                "Biến thể hiện còn hàng",
            ]

            if exact_size:
                reasons.append(
                    f"Có kích cỡ {exact_size}"
                )

            if exact_surface:
                reasons.append(
                    f"Phù hợp loại sân {exact_surface}"
                )

            if similarity > 0:
                reasons.append(
                    "Có thương hiệu hoặc thuộc tính tương đồng"
                )

            item = Recommendation(
                variant=variant,
                score=None,
                reasons=reasons,
                caveats=[],
            )

        price_distance = (
            abs(variant.price - reference_price)
            if reference_price is not None
            else Decimal("0")
        )

        ranking = (
            -(item.score or 0),
            -similarity,
            price_distance,
            variant.price,
            variant.product_id,
            variant.pk,
        )

        previous = best_by_product.get(
            variant.product_id
        )

        if previous is None or ranking < previous[0]:
            best_by_product[variant.product_id] = (
                ranking,
                item,
            )

    ranked = sorted(
        best_by_product.values(),
        key=lambda pair: pair[0],
    )

    return [
        item
        for _, item in ranked[:limit]
    ]
