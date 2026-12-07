from django.shortcuts import render, redirect
from django.views.decorators.http import require_POST
from .forms import RecommendForm
from .services import RULES_VERSION, recommend
from django.contrib import messages
from django.views.decorators.http import require_GET

def recommend_form(request):
    return render(request, 'recommender/form.html', {'form': RecommendForm()})


@require_POST
def results(request):
    form = RecommendForm(request.POST)
    if not form.is_valid():
        return render(request, 'recommender/form.html', {'form': form}, status=400)
    
    # Luu nhu cau da duoc Django kiem tra hop le
    # de su dung tren trang chi tiet san pham.
    request.session["sportshop_recommend_needs"] = dict(
        form.cleaned_data
    )

    items = recommend(form.cleaned_data)

    return render(request, 'recommender/results.html', {
        'items': items, 'needs': form.cleaned_data,
        'has_preferences': any(form.cleaned_data.get(key) for key in
                               (('level', 'purpose') if form.cleaned_data['kind'] == 'racket' else ('collar', 'material'))),
        'rules_version': RULES_VERSION,
    })

@require_GET
def smart_compare(request):
    # Lay nhu cau da luu tu he thong goi y V2
    saved_needs = request.session.get(
        "sportshop_recommend_needs"
    )

    if not isinstance(saved_needs, dict):
        messages.info(
            request,
            "Vui lòng chọn nhu cầu trước khi so sánh sản phẩm.",
        )
        return redirect("recommender:form")

    # Kiem tra lai du lieu session
    form = RecommendForm(saved_needs)

    if not form.is_valid():
        request.session.pop(
            "sportshop_recommend_needs",
            None,
        )
        messages.error(
            request,
            "Thông tin nhu cầu không hợp lệ. "
            "Vui lòng chọn lại.",
        )
        return redirect("recommender:form")

    needs = form.cleaned_data

    # Tinh lai danh sach Top 3 tu database hien tai
    items = recommend(needs)

    lowest_price = min(
        (item.variant.price for item in items),
        default=None,
    )

    comparisons = []

    for rank, item in enumerate(items, start=1):
        comparisons.append({
            "rank": rank,
            "item": item,
            "is_top_ranked": rank == 1,
            "is_cheapest": (
                item.variant.price == lowest_price
            ),
            "price_difference": (
                item.variant.price - lowest_price
            ),
        })

    kind_labels = dict(
        form.fields["kind"].choices
    )

    return render(
        request,
        "recommender/compare.html",
        {
            "comparisons": comparisons,
            "needs": needs,
            "kind_label": kind_labels.get(
                needs["kind"],
                "Sản phẩm thể thao",
            ),
            "rules_version": RULES_VERSION,
        },
    )
