from django.contrib import admin
from .models import Category, Product, ProductFeature, ProductImage, ProductVariant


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


@admin.register(ProductVariant)
class ProductVariantAdmin(admin.ModelAdmin):
    list_display = ('sku', 'product', 'size', 'surface', 'option', 'price', 'stock', 'is_active')
    search_fields = ('sku', 'product__name')
    list_filter = ('is_active', 'surface')
