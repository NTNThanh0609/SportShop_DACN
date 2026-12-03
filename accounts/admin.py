
from django.contrib import admin
from django.contrib.auth.models import User
from django.contrib.auth.admin import UserAdmin


class SportShopUserAdmin(UserAdmin):

    list_display = (
        "username",
        "ho_va_ten",
        "email",
        "date_joined",
        "last_login",
        "is_active",
        "vai_tro",
    )

    list_filter = (
        "is_active",
        "is_staff",
        "is_superuser",
        "date_joined",
    )

    search_fields = (
        "username",
        "first_name",
        "last_name",
        "email",
    )

    ordering = ("-date_joined",)
    list_per_page = 25

    @admin.display(description="Họ và tên")
    def ho_va_ten(self, obj):
        return obj.get_full_name() or "Chưa cập nhật"

    @admin.display(description="Vai trò")
    def vai_tro(self, obj):
        if obj.is_superuser:
            return "Quản trị viên"
        if obj.is_staff:
            return "Nhân viên"
        return "Khách hàng"


admin.site.unregister(User)
admin.site.register(User, SportShopUserAdmin)
