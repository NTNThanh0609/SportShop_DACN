
from django.urls import path

from . import views
from .sepay_payment import payment_status, sepay_webhook


app_name = "orders"

urlpatterns = [
    path("", views.order_list, name="list"),
    path("checkout/", views.checkout, name="checkout"),

    # Webhook SePay - nhan thong bao giao dich ngan hang.
    path(
        "webhooks/sepay/",
        sepay_webhook,
        name="sepay_webhook",
    ),

    # Khach hang kiem tra trang thai thanh toan don cua minh.
    path(
        "<int:pk>/payment-status/",
        payment_status,
        name="payment_status",
    ),

    # Chi tiet don hang.
    path("<int:pk>/", views.order_detail, name="detail"),

    # Thong bao thanh toan thu cong - giu cho MoMo.
    path(
        "<int:pk>/report-payment/",
        views.report_payment,
        name="report_payment",
    ),

    # Huy don hang.
    path("<int:pk>/cancel/", views.cancel_order, name="cancel"),
]
