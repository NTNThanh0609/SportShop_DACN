"""Import 15 badminton rackets supplied for the SportShop academic project.

Only creates missing data; never resets existing product attributes, price, stock.
Prices and skill labels are based on the supplied list (not verified retail facts).
"""

import json
from decimal import Decimal
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils.text import slugify

from catalog.models import Category, Product, ProductFeature, ProductVariant


DATA_FILE = Path(__file__).with_name("badminton_rackets_data.json")
LEVEL_LABELS = {
    "beginner": "M\u1edbi ch\u01a1i",
    "intermediate": "Trung b\u00ecnh",
    "advanced": "N\u00e2ng cao",
}


def load_rackets():
    with DATA_FILE.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if len(data) != 15:
        raise CommandError("Du lieu can chua chinh xac 15 mau vot cau long.")
    return data


def get_existing_product(category, name, slug):
    by_slug = Product.objects.filter(slug=slug).first()
    if by_slug:
        if by_slug.category_id != category.id or by_slug.name.casefold() != name.casefold():
            raise CommandError(
                "Trung slug voi san pham khac; khong ghi de: " + slug
            )
        return by_slug
    by_name = list(Product.objects.filter(category=category, name__iexact=name)[:2])
    if len(by_name) > 1:
        raise CommandError("Da co nhieu san pham cung ten: " + name)
    return by_name[0] if by_name else None


class Command(BaseCommand):
    help = "Nhap 15 mau vot cau long; tao 1 SKU/mau neu co --stock (so luong demo)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--preview", action="store_true",
            help="Xem danh sach 15 mau, khong ghi vao PostgreSQL.",
        )
        parser.add_argument(
            "--stock", type=int, default=None,
            help="Tao 1 SKU/mau, voi ton kho GIA LAP (vi du --stock 5).",
        )

    def handle(self, *args, **options):
        stock = options["stock"]
        if stock is not None and stock < 0:
            raise CommandError("--stock phai la so nguyen >= 0.")
        data = load_rackets()

        if options["preview"]:
            self.stdout.write("XEM TRUOC: KHONG ghi vao PostgreSQL")
            for i, (name, brand, price, levels, purposes, flex, balance, detail) in enumerate(data, 1):
                level_text = ", ".join(LEVEL_LABELS[k] for k in levels)
                self.stdout.write(
                    f"{i:02d}. {name} | {price:,} VND | {level_text} | "
                    f"Muc dich: {', '.join(purposes) or 'chua gan nhan'}"
                )
            self.stdout.write(f"Tong: {len(data)} mau. Chua them vao CSDL.")
            return

        new_products = old_products = new_features = old_features = new_skus = old_skus = 0
        with transaction.atomic():
            category, _ = Category.objects.get_or_create(
                slug="racket",
                defaults={
                    "name": "V\u1ee3t c\u1ea7u l\u00f4ng",
                    "sport_name": "C\u1ea7u l\u00f4ng",
                },
            )
            for i, row in enumerate(data, 1):
                name, brand, price, levels, purposes, flex, balance, detail = row
                slug = slugify(name)
                product = get_existing_product(category, name, slug)
                if product is None:
                    level_text = ", ".join(LEVEL_LABELS[x] for x in levels)
                    product = Product.objects.create(
                        category=category,
                        name=name,
                        slug=slug,
                        brand=brand,
                        is_active=True,
                        description=(
                            f"Gi\u00e1 tham kh\u1ea3o: {price:,} \u0111. "
                            f"Tr\u00ecnh \u0111\u1ed9 theo danh s\u00e1ch: {level_text}. "
                            f"\u0110\u1eb7c \u0111i\u1ec3m: {detail} "
                            "D\u1eef li\u1ec7u do ng\u01b0\u1eddi d\u00f9ng cung c\u1ea5p, "
                            "ch\u01b0a ki\u1ec3m ch\u1ee9ng \u0111\u1ed9c l\u1eadp. "
                            "T\u1ed3n kho n\u1ebfu nh\u1eadp qua l\u1ec7nh n\u00e0y l\u00e0 d\u1eef li\u1ec7u demo."
                        ),
                    )
                    new_products += 1
                else:
                    old_products += 1

                feature, created = ProductFeature.objects.get_or_create(
                    product=product,
                    defaults={
                        "racket_levels": levels,
                        "racket_purposes": purposes,
                        "racket_flex": flex,
                        "racket_balance": balance,
                        # No exact weight in grams supplied, including when "4U" appears.
                        "label_evidence": (
                            "Nhãn trình độ và mục đích suy ra thận trọng từ "
                            "danh sách/đặc điểm người dùng cung cấp; "
                            "chưa xác minh từ nguồn nhà sản xuất."
                        ),
                    },
                )
                if created:
                    new_features += 1
                else:
                    old_features += 1
                    # Existing feature values are intentionally never overwritten.
                    if not feature.racket_levels:
                        feature.racket_levels = levels
                        feature.save(update_fields=["racket_levels"])

                if stock is not None:
                    sku = f"RKT-{i:02d}-{slug[:40].upper()}"
                    existing_sku = ProductVariant.objects.filter(sku=sku).first()
                    if existing_sku is not None and existing_sku.product_id != product.id:
                        raise CommandError("Trung ma SKU voi san pham khac: " + sku)
                    _, created_variant = ProductVariant.objects.get_or_create(
                        product=product, size="", surface="", option="",
                        defaults={
                            "sku": sku,
                            "price": Decimal(price),
                            "stock": stock,
                            "is_active": True,
                        },
                    )
                    if created_variant:
                        new_skus += 1
                    else:
                        old_skus += 1
                self.stdout.write(f"[{i:02d}/15] {name} | {price:,} VND")

        self.stdout.write(self.style.SUCCESS(
            f"HOAN TAT: {new_products} san pham moi; {old_products} san pham da co; "
            f"{new_features} feature moi; {old_features} feature da co; "
            f"{new_skus} SKU moi; {old_skus} SKU da co."
        ))
        if stock is None:
            self.stdout.write(self.style.WARNING(
                "Chua tao SKU. Muon hien trong danh sach dang ban va goi y, "
                "chay lai voi --stock 5 de tao ton kho gia lap."
            ))
        elif stock == 0:
            self.stdout.write(self.style.WARNING(
                "Ton kho = 0; cac SKU moi se chua duoc goi y/ban hang."
            ))
        else:
            self.stdout.write(self.style.WARNING(
                "Canh bao: TON KHO LA DU LIEU GIA LAP. "
                "Gia ban dang dung gia THAM KHAO, can kiem chung truoc khi ban that."
            ))
