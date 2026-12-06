from django.urls import path
from . import views

app_name = 'orders'
urlpatterns = [
    path('', views.order_list, name='list'),
    path('checkout/', views.checkout, name='checkout'),
    path('<int:pk>/', views.order_detail, name='detail'),
    # SS_PAYMENT_REPORT_V1
    path('<int:pk>/report-payment/', views.report_payment, name='report_payment'),
    path('<int:pk>/cancel/', views.cancel_order, name='cancel'),
]
