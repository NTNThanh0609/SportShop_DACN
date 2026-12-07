from django.contrib import messages
from django.db.models import Min, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.db.models import Prefetch
from .models import Category, Product, ProductVariant
from reviews.services import product_reviews_context
from django.views.decorators.http import require_GET
from .similar import find_alternatives

from django.contrib.staticfiles import finders
from django.templatetags.static import static
from django.utils.text import slugify

from decimal import Decimal

from recommender.forms import RecommendForm
from recommender.services import (
    SHOE_KINDS,
    preferences_for,
    score_variant,
)

def available_products():
    return Product.objects.filter(is_active=True).select_related('category').annotate(
        min_price=Min('variants__price', filter=Q(variants__is_active=True, variants__stock__gt=0))
    )


def home(request):
    products = available_products().filter(min_price__isnull=False).order_by('-created_at')[:8]
    return render(request, 'catalog/home.html', {'products': products, 'categories': Category.objects.all()})


def product_list(request):
    products = available_products()
    q = request.GET.get('q', '').strip()
    category = request.GET.get('category', '')
    max_price = request.GET.get('max_price', '')
    sort = request.GET.get('sort', '')
    if q:
        products = products.filter(Q(name__icontains=q) | Q(brand__icontains=q))
    if category:
        products = products.filter(category__slug=category)
    if max_price:
        try:
            limit = int(max_price)
            if limit >= 0:
                products = products.filter(min_price__lte=limit)
        except ValueError:
            pass
    if sort == 'price_asc':
        products = products.order_by('min_price', 'id')
    elif sort == 'price_desc':
        products = products.order_by('-min_price', 'id')
    else:
        products = products.order_by('name')
    return render(request, 'catalog/list.html', {
        'products': products, 'categories': Category.objects.all(),
        'q': q, 'category_selected': category, 'max_price': max_price, 'sort': sort,
    })



def product_detail(request, slug):
    product = get_object_or_404(
        Product.objects.select_related('category').prefetch_related(
            Prefetch(
                'variants',
                queryset=ProductVariant.objects.filter(
                    is_active=True
                ).order_by('size', 'surface', 'price'),
            ),
            'images',
        ),
        slug=slug,
        is_active=True,
    )

    variants = list(product.variants.all())
    
    # San pham tuong tu tren trang chi tiet
    saved_preferences = request.session.get(
        "sportshop_recommend_needs"
    )

    similar_items = find_alternatives(
        product,
        saved_preferences,
        limit=4,
    )

    all_out_of_stock = not any(
        variant.stock > 0
        for variant in variants
    )

    # SPORTSHOP SMART FIT - V1
    personal_match = None
    fit_checked = False

    saved_needs = request.session.get(
        "sportshop_recommend_needs"
    )

    if isinstance(saved_needs, dict):
        saved_form = RecommendForm(saved_needs)

        if saved_form.is_valid():
            needs = saved_form.cleaned_data

            if needs["kind"] == product.category.slug:
                fit_checked = True

                preferences = preferences_for(
                    needs["kind"],
                    needs,
                )

                candidates = [
                    variant
                    for variant in variants
                    if (
                        variant.is_active
                        and variant.stock > 0
                        and variant.price <= Decimal(needs["budget"])
                        and (
                            needs["kind"] not in SHOE_KINDS
                            or (
                                variant.size == needs["size"]
                                and variant.surface == needs["surface"]
                            )
                        )
                    )
                ]

                scored = [
                    score_variant(
                        variant,
                        needs,
                        preferences,
                    )
                    for variant in candidates
                ]

                # SKU diem cao nhat, neu bang diem
                # thi uu tien gia thap hon.
                personal_match = min(
                    scored,
                    key=lambda item: (
                        -(item.score or 0),
                        item.variant.price,
                        item.variant.sku,
                    ),
                    default=None,
                )

    image_by_color = {}

    # Tim anh theo slug san pham va ten mau
    for variant in variants:
        color = variant.option.strip()

        if not color or color in image_by_color:
            continue

        color_file = slugify(
            color.replace('đ', 'd').replace('Đ', 'D')
        )

        image_by_color[color] = ''

        for extension in ('webp', 'jpg', 'jpeg', 'png'):
            path = (
                f'images/products/{product.slug}/'
                f'{color_file}.{extension}'
            )

            if finders.find(path):
                image_by_color[color] = static(path)
                break


    # Du phong cho san pham chi co mot mau.
    # Neu Vercel khong tim thay anh qua staticfiles,
    # su dung anh chinh cua san pham.
    if (
        len(image_by_color) == 1
        and not any(image_by_color.values())
        and product.image_url
    ):
        only_color = next(iter(image_by_color))
        image_by_color[only_color] = product.image_url

    color_options = [
        {'name': color, 'image': image}
        for color, image in image_by_color.items()
    ]

    # Neu chua gan mau cho tat ca SKU,
    # giu giao dien chon SKU cu.
    use_color_picker = (
        bool(variants)
        and all(v.option.strip() for v in variants)
        and any(c['image'] for c in color_options)
    )

    variants_data = [
        {
            'id': v.pk,
            'color': v.option.strip(),
            'size': v.size,
            'surface': v.surface,
            'sku': v.sku,
            'price': int(v.price),
            'stock': v.stock,
        }
        for v in variants
    ]

    main_image = next(
        (
            c['image']
            for c in color_options
            if c['image']
        ),
        product.image_url,
    )

    
    context = {
        "product": product,
        "color_options": color_options,
        "use_color_picker": use_color_picker,
        "variants_data": variants_data,
        "main_image": main_image,
        "personal_match": personal_match,
        "fit_checked": fit_checked,
        "similar_items": similar_items,
        "all_out_of_stock": all_out_of_stock,
    }

    context.update(product_reviews_context(request, product))
    return render(request, 'catalog/detail.html', context)



def compare(request):
    raw = request.GET.getlist('product')
    try:
        ids = list(dict.fromkeys(int(i) for i in raw))
    except (TypeError, ValueError):
        messages.error(request, 'Lựa chọn sản phẩm không hợp lệ.')
        return redirect('catalog:products')
    if len(ids) < 2 or len(ids) > 3:
        messages.error(request, 'Chọn từ 2 đến 3 sản phẩm để so sánh.')
        return redirect('catalog:products')
    products = list(available_products().filter(pk__in=ids))
    if len(products) != len(ids) or len({p.category_id for p in products}) != 1:
        messages.error(request, 'Chỉ so sánh các sản phẩm đang bán cùng danh mục.')
        return redirect('catalog:products')
    products.sort(key=lambda p: ids.index(p.pk))
    return render(request, 'catalog/compare.html', {'products': products})

@require_GET
def alternative_suggestions(request, slug):
    product = get_object_or_404(
        Product.objects.select_related("category"),
        slug=slug,
        is_active=True,
    )

    size = request.GET.get("size", "").strip()[:12]
    surface = request.GET.get("surface", "").strip()[:12]

    similar_items = find_alternatives(
        product,
        request.session.get(
            "sportshop_recommend_needs"
        ),
        size=size,
        surface=surface,
        limit=4,
    )

    return render(
        request,
        "catalog/_alternative_cards.html",
        {
            "similar_items": similar_items,
        },
    )
