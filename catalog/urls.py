
from django.urls import path
from . import views

app_name = "catalog"

urlpatterns = [
    path("", views.home, name="home"),
    path("products/", views.product_list, name="products"),
    path("products/compare/", views.compare, name="compare"),

    path(
        "products/<slug:slug>/alternatives/",
        views.alternative_suggestions,
        name="alternatives",
    ),

    path(
        "products/<slug:slug>/",
        views.product_detail,
        name="detail",
    ),
]
