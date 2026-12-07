from django.shortcuts import render, redirect
from django.views.decorators.http import require_POST
from .forms import RecommendForm
from .services import RULES_VERSION, recommend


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
