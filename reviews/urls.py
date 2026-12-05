from django.urls import path

from . import views

app_name = "reviews"

urlpatterns = [
    path("<slug:slug>/save/", views.save_review, name="save"),
    path("<slug:slug>/delete/", views.delete_review, name="delete"),
]
