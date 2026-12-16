from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('catalog.urls')),
    path('accounts/', include('accounts.urls')),
    path('cart/', include('cart.urls')),
    path('orders/', include('orders.urls')),
    path('recommend/', include('recommender.urls')),
    path("wishlist/", include("wishlist.urls")),
    path("reviews/", include("reviews.urls")),
]
admin.site.site_header = "SportShop - Quản trị cửa hàng"
admin.site.site_title = "SportShop Admin"
admin.site.index_title = "Tổng quan hoạt động cửa hàng"