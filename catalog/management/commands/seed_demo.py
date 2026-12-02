"""Dữ liệu hoàn toàn GIẢ LẬP, phục vụ chạy thử; KHÔNG xem là 60 sản phẩm nghiên cứu."""
from decimal import Decimal
from django.core.management.base import BaseCommand
from catalog.models import Category, Product, ProductFeature, ProductVariant

RACKETS = [
    ('Racket Start 100', 'start-100', 'Sport Demo', 450000, ['beginner'], ['practice'], 8),
    ('Racket Balance 200', 'balance-200', 'Sport Demo', 750000, ['beginner', 'intermediate'], ['practice', 'control'], 6),
    ('Racket Power 300', 'power-300', 'Sport Demo', 790000, ['intermediate', 'advanced'], ['attack'], 4),
    ('Racket Control 400', 'control-400', 'Sport Demo', 650000, ['beginner'], ['control'], 2),
]
SHOES = [
    ('Football TF Classic', 'tf-classic', 'Sport Demo', 690000, 'TF', 'low', 'synthetic', 5),
    ('Football TF High', 'tf-high', 'Sport Demo', 790000, 'TF', 'high', 'synthetic', 4),
    ('Football FG Speed', 'fg-speed', 'Sport Demo', 990000, 'FG', 'low', 'knit', 3),
    ('Football IC Touch', 'ic-touch', 'Sport Demo', 610000, 'IC', 'low', 'leather', 6),
]


class Command(BaseCommand):
    help = 'Tạo 8 sản phẩm GIẢ LẬP để trình diễn, có thể chạy lặp không tạo trùng.'

    def handle(self, *args, **options):
        racket, _ = Category.objects.update_or_create(slug='racket', defaults={
            'name': 'Vợt cầu lông', 'sport_name': 'Cầu lông',
        })
        shoes, _ = Category.objects.update_or_create(slug='shoes', defaults={
            'name': 'Giày đá bóng', 'sport_name': 'Bóng đá',
        })
        for name, slug, brand, price, levels, purposes, stock in RACKETS:
            product, _ = Product.objects.update_or_create(slug=slug, defaults={
                'category': racket, 'name': name, 'brand': brand,
                'description': 'SẢN PHẨM GIẢ LẬP dùng trong bài demo, không phải thông số của hãng.',
                'is_active': True,
            })
            ProductFeature.objects.update_or_create(product=product, defaults={
                'racket_levels': levels, 'racket_purposes': purposes,
                'label_evidence': 'Dữ liệu giả lập do người thực hiện tạo; không phải xác nhận của nhà sản xuất.',
            })
            ProductVariant.objects.get_or_create(product=product, sku='DEMO-' + slug.upper(), defaults={
                'price': Decimal(price), 'stock': stock,
            })
        for name, slug, brand, price, surface, collar, material, stock in SHOES:
            product, _ = Product.objects.update_or_create(slug=slug, defaults={
                'category': shoes, 'name': name, 'brand': brand,
                'description': 'SẢN PHẨM GIẢ LẬP dùng trong bài demo, không phải thông số của hãng.',
                'is_active': True,
            })
            ProductFeature.objects.update_or_create(product=product, defaults={
                'shoe_collar': collar, 'shoe_material': material,
                'label_evidence': 'Dữ liệu giả lập do người thực hiện tạo.',
            })
            for size in ('40', '41', '42', '43'):
                ProductVariant.objects.get_or_create(product=product, sku=f'DEMO-{slug.upper()}-{size}', defaults={
                    'size': size, 'surface': surface, 'price': Decimal(price), 'stock': stock,
                })
        self.stdout.write(self.style.SUCCESS('Đã tạo 8 sản phẩm GIẢ LẬP và các SKU.'))
