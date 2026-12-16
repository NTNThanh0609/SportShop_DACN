from django.contrib import admin
from .models import Category, Product, ProductFeature, ProductImage, ProductVariant
from django.utils.html import format_html

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'sport_name')
    prepopulated_fields = {'slug': ('name',)}


class ProductFeatureInline(admin.StackedInline):
    model = ProductFeature
    extra = 1
    max_num = 1


class ProductVariantInline(admin.TabularInline):
    model = ProductVariant
    extra = 1


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 0


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'brand', 'is_active')
    search_fields = ('name', 'brand')
    list_filter = ('category', 'is_active')
    prepopulated_fields = {'slug': ('name',)}
    inlines = (ProductFeatureInline, ProductVariantInline, ProductImageInline)



class StockLevelFilter(admin.SimpleListFilter):
    title = "Tình trạng tồn kho"
    parameter_name = "stock_level"

    def lookups(self, request, model_admin):
        return [
            ("out", "Đã hết hàng (0)"),
            ("near", "Sắp hết hàng (1–5)"),
            ("ok", "Còn hàng (trên 5)"),
            ("low", "Cảnh báo đang bán (0–5)"),
        ]

    def queryset(self, request, queryset):
        if self.value() == "out":
            return queryset.filter(stock=0)

        if self.value() == "near":
            return queryset.filter(
                stock__gte=1,
                stock__lte=5
            )

        if self.value() == "ok":
            return queryset.filter(stock__gt=5)

        if self.value() == "low":
            return queryset.filter(
                stock__lte=5,
                is_active=True,
                product__is_active=True
            )

        return queryset


@admin.register(ProductVariant)
class ProductVariantAdmin(admin.ModelAdmin):

    list_display = (
        "sku",
        "product",
        "size",
        "surface",
        "option",
        "gia_ban_vnd",
        "stock",
        "trang_thai_kho",
        "is_active",
    )

    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context["title"] = "Quản lý biến thể sản phẩm (SKU)"

        return super().changelist_view(
            request,
            extra_context=extra_context
        )

    search_fields = (
        "sku",
        "product__name",
    )

    list_filter = (
        "is_active",
        "surface",
        StockLevelFilter,
    )

    list_select_related = ("product",)
    list_per_page = 30
    ordering = ("stock", "sku")

    @admin.display(
        description="Giá bán (VNĐ)",
        ordering="price"
    )
    def gia_ban_vnd(self, obj):
        price = f"{obj.price:,.0f}".replace(",", ".")

        return format_html(
            "<strong>{} ₫</strong>",
            price
        )

    @admin.display(
        description="Tình trạng kho",
        ordering="stock"
    )
    def trang_thai_kho(self, obj):

        if obj.stock == 0:
            label = "Hết hàng"
            style = (
                "background:#fee2e2;"
                "color:#b91c1c;"
            )

        elif obj.stock <= 5:
            label = "Sắp hết"
            style = (
                "background:#fef3c7;"
                "color:#92400e;"
            )

        else:
            label = "Còn hàng"
            style = (
                "background:#d1fae5;"
                "color:#047857;"
            )

        return format_html(
            '<span style="{}'
            'padding:6px 12px;'
            'border-radius:20px;'
            'font-weight:700;'
            'font-size:12px;">{}</span>',
            style,
            label,
        )
