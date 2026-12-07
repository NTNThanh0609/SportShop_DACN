
from django.urls import path
from . import views

app_name = "recommender"

urlpatterns = [
    path("", views.recommend_form, name="form"),
    path("results/", views.results, name="results"),
    path("compare/", views.smart_compare, name="compare"),
]
