"""Import 15 football shoe models provided for the SportShop capstone.

Prices and pitch suitability come from the user's supplied reference list.
Shoe sizes and stock are UNKNOWN; --sizes and --stock create DEMO-only SKUs.
Safe to re-run: existing products/SKUs and their prices/stock are preserved.
"""

from decimal import Decimal

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils.text import slugify

from catalog.models import Category, Product, ProductFeature, ProductVariant


# (name, brand, reference_price_vnd, collar, surface_code, pitch_description)
SHOES = [
    ("Peace 11 Pro TF", "Peace", 200000, "low", "TF", "C\u1ecf nh\u00e2n t\u1ea1o ng\u1eafn"),
    ("Wika QH19 Neo 2 TF", "Wika", 529000, "low", "TF", "C\u1ecf nh\u00e2n t\u1ea1o"),
    ("Kamito Artista Pro TF", "Kamito", 739000, "low", "TF", "C\u1ecf nh\u00e2n t\u1ea1o"),
    ("Nike Mercurial Superfly 10 Academy TF", "Nike", 1850000, "high", "TF", "C\u1ecf nh\u00e2n t\u1ea1o"),
    ("Nike Tiempo Maestro Club TF", "Nike", 1759000, "low", "TF", "C\u1ecf nh\u00e2n t\u1ea1o"),
    ("Kelme K-Fighting 2.0.3 AG", "Kelme", 1440000, "low", "AG", "C\u1ecf nh\u00e2n t\u1ea1o s\u1ee3i d\u00e0i"),
    ("Nike Mercurial Vapor 16 Academy AG MDS", "Nike", 1500000, "low", "AG", "C\u1ecf nh\u00e2n t\u1ea1o s\u1ee3i d\u00e0i"),
    ("Adidas F50 League AG 2G/3G", "Adidas", 1770000, "low", "AG", "C\u1ecf nh\u00e2n t\u1ea1o 2G/3G theo khuy\u1ebfn ngh\u1ecb h\u00e3ng"),
    ("Nike Tiempo Legend 10 Academy MG", "Nike", 1900000, "low", "MG", "C\u1ecf t\u1ef1 nhi\u00ean ch\u1eafc, c\u1ecf nh\u00e2n t\u1ea1o ph\u00f9 h\u1ee3p \u0111\u1ebf MG"),
    ("Nike Mercurial Superfly 10 Academy MG", "Nike", 1700000, "high", "MG", "C\u1ecf t\u1ef1 nhi\u00ean ch\u1eafc, c\u1ecf nh\u00e2n t\u1ea1o ph\u00f9 h\u1ee3p \u0111\u1ebf MG"),
    ("Pan Vigor X IC", "Pan", 540000, "low", "IC", "S\u00e0n g\u1ed7, PVC, PU"),
    ("Kelme Futsal 7531ZX1010", "Kelme", 1037000, "low", "IC", "S\u00e0n Futsal trong nh\u00e0"),
    ("Joma Mundial IN 2602", "Joma", 1350000, "low", "IC", "S\u00e0n g\u1ed7, PVC, PU"),
    ("Joma Top Flex IN 2602", "Joma", 1390000, "low", "IC", "S\u00e0n g\u1ed7, PVC, PU"),
    ("Nike Tiempo Maestro Club IC", "Nike", 1759000, "low", "IC", "S\u00e0n th\u1ec3 thao trong nh\u00e0, s\u00e2n c\u1ee9ng ph\u00f9 h\u1ee3p \u0111\u1ebf IC"),
]


class Command(BaseCommand):
    help = "Nhap 15 mau giay da bong theo danh sach; tao SKU demo neu co --sizes."

    def add_arguments(self, parser):
        parser.add_argument(
            "--sizes", default="",
            help='Cac size THU NGHIEM, ngan cach dau phay, vi du: "40,41,42,43"',
        )
        parser.add_argument(
            "--stock", type=int, default=0,
            help="Ton kho GIA LAP cho moi SKU moi (mac dinh 0).",
        )

    def handle(self, *args, **options):
        raw_sizes = options["sizes"].strip()
        sizes = []
        if raw_sizes:
            sizes = [part.strip() for part in raw_sizes.split(",")]
            if (not all(s.isdigit() and 37 <= int(s) <= 46 for s in sizes)
                    or len(sizes) != len(set(sizes))):
                raise CommandError("--sizes phai la cac so duy nhat trong khoang 37..46.")

        demo_stock = options["stock"]
        if demo_stock < 0:
            raise CommandError("--stock khong duoc am.")
        if demo_stock and not sizes:
            raise CommandError("Co --stock thi phai truyen ca --sizes.")

        added_products = 0
        added_variants = 0
        reused_products = 0
        reused_variants = 0

        with transaction.atomic():
            category, _ = Category.objects.get_or_create(
                slug="shoes",
                defaults={"name": "Gi\u00e0y \u0111\u00e1 b\u00f3ng", "sport_name": "B\u00f3ng \u0111\u00e1"},
            )

            for index, (name, brand, price, collar, surface, pitch) in enumerate(SHOES, start=1):
                slug = slugify(name)
                existing = Product.objects.filter(slug=slug).first()
                if existing is None:
                    # Also reuse a product manually created with the same name.
                    existing = Product.objects.filter(category=category, name=name).first()

                if existing is None:
                    product = Product.objects.create(
                        category=category,
                        name=name,
                        slug=slug,
                        brand=brand,
                        description=(
                            f"Gi\u00e1 tham kh\u1ea3o: {price:,.0f} \u0111. "
                            f"Lo\u1ea1i \u0111\u1ebf: {surface}. "
                            f"M\u1eb7t s\u00e2n theo danh s\u00e1ch cung c\u1ea5p: {pitch}. "
                            "Th\u00f4ng tin t\u1eeb danh s\u00e1ch do ng\u01b0\u1eddi d\u00f9ng cung c\u1ea5p; "
                            "ch\u01b0a x\u00e1c minh \u0111\u1ed9c l\u1eadp. "
                            "Size v\u00e0 t\u1ed3n kho n\u1ebfu t\u1ea1o qua l\u1ec7nh l\u00e0 d\u1eef li\u1ec7u gi\u1ea3 l\u1eadp."
                        ),
                        is_active=True,
                    )
                    added_products += 1
                else:
                    product = existing
                    reused_products += 1
                    if product.category_id != category.id:
                        raise CommandError(
                            f"Trung slug voi danh muc khac: {slug}; khong ghi de san pham co san."
                        )

                feature, _ = ProductFeature.objects.get_or_create(
                    product=product,
                    defaults={
                        "shoe_collar": collar,
                        "shoe_material": "",  # Not specified by user: do not guess.
                        "label_evidence": (
                            "Ki\u1ec3u c\u1ed5 v\u00e0 m\u1eb7t s\u00e2n theo danh s\u00e1ch ng\u01b0\u1eddi d\u00f9ng cung c\u1ea5p; "
                            "ch\u01b0a x\u00e1c minh th\u00f4ng s\u1ed1 t\u1eeb h\u00e3ng."
                        ),
                    },
                )
                if not feature.shoe_collar:
                    feature.shoe_collar = collar
                    feature.save(update_fields=["shoe_collar"])

                for size in sizes:
                    _, created = ProductVariant.objects.get_or_create(
                        product=product, size=size, surface=surface, option="",
                        defaults={
                            "sku": f"FB-{index:02d}-{surface}-{size}",
                            "price": Decimal(price),
                            "stock": demo_stock,
                            "is_active": True,
                        },
                    )
                    if created:
                        added_variants += 1
                    else:
                        reused_variants += 1

                self.stdout.write(f"[{index:02d}/15] {name} | {surface} | {price:,} VND")

        self.stdout.write(self.style.SUCCESS(
            f"Hoan tat: {added_products} san pham moi; {reused_products} san pham da co; "
            f"{added_variants} SKU moi; {reused_variants} SKU da co."
        ))
        if not sizes:
            self.stdout.write(self.style.WARNING(
                "Chua tao SKU. De hien tren trang ban hang, hay them SKU gia/size/stock "
                "trong Admin, hoac chay lai voi --sizes va --stock (chi thu nghiem)."
            ))
        elif demo_stock == 0:
            self.stdout.write(self.style.WARNING(
                "SKU dang co ton kho 0, san pham se chua hien trong danh sach dang ban."
            ))
        else:
            self.stdout.write(self.style.WARNING(
                "CHU Y: size va stock moi tao la GIA LAP; can xac minh truoc khi su dung thuc te."
            ))
