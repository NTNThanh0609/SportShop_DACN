"""Import 20 volleyball shoe products into SportShop without overwriting existing data.

Reference prices, collar descriptions and surface notes come from the user's list;
these specifications have not been independently verified.

--sizes and --stock generate DEMO stock, not real availability. Models without
an explicit PVC/wood or concrete claim are added without orderable variants.
"""

from decimal import Decimal

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils.text import slugify

from catalog.models import Category, Product, ProductFeature, ProductVariant

CATEGORY_SLUG = "volleyball-shoes"
PVC_WOOD = "PVC_WOOD"
CONCRETE = "CONCRETE"

# name, brand, price (VND), source collar, matching collar code,
# source surface description, surface codes supported by the supplied text
SHOES = [
    ("Kamito Sabeto Indoor", "Kamito", 499000, "Thấp", "low", "Thảm PVC, sàn gỗ", (PVC_WOOD,)),
    ("Mira Fly", "Mira", 599000, "Thấp", "low", "Thảm PVC, sàn gỗ", (PVC_WOOD,)),
    ("Mizuno Thunder Blade Z", "Mizuno", 1016500, "Thấp", "low", "Thảm PVC, sàn gỗ", (PVC_WOOD,)),
    ("ASICS Upcourt 6", "ASICS", 1349000, "Thấp", "low", "Thảm PVC, sàn gỗ", (PVC_WOOD,)),
    ("Mizuno Cyclone Speed 4", "Mizuno", 1450000, "Thấp", "low", "Thảm PVC, sàn gỗ", (PVC_WOOD,)),
    ("Beyono Storm – Born for Champions", "Beyono", 1340000, "Cao", "high", "Sàn thể thao bóng chuyền; cần kiểm tra loại đế", ()),
    ("Mizuno Wave Lightning Z8 Mid", "Mizuno", 1472000, "Trung/cao", "high", "Thảm PVC, sàn gỗ", (PVC_WOOD,)),
    ("Mizuno Wave Momentum Pro Mid", "Mizuno", 1680000, "Trung/cao", "high", "Thảm PVC, sàn gỗ", (PVC_WOOD,)),
    ("Mizuno Thunder Blade Z Mid", "Mizuno", 1829000, "Trung/cao", "high", "Thảm PVC, sàn gỗ", (PVC_WOOD,)),
    ("Mizuno Wave Momentum Elite Mid", "Mizuno", 1920000, "Trung/cao", "high", "Thảm PVC, sàn gỗ", (PVC_WOOD,)),
    ("VHD Infiniti Low-Cut", "VHD", 575000, "Thấp", "low", "Bê tông, xi măng", (CONCRETE,)),
    ("VHD Cabeto 501", "VHD", 725000, "Cao", "high", "Bê tông, xi măng", (CONCRETE,)),
    ("VHD Cabeto 502", "VHD", 745000, "Cao", "high", "Bê tông, xi măng", (CONCRETE,)),
    ("Beyono Sky III", "Beyono", 875000, "Thấp", "low", "Bê tông, xi măng", (CONCRETE,)),
    ("Beyono Eagle 8 Version II", "Beyono", 899000, "Thấp", "low", "Bê tông, xi măng", (CONCRETE,)),
    ("Peace Max P68-146", "Peace", 299000, "Thấp", "low", "Thảm PVC, sàn gỗ, bê tông theo thông tin bán hàng", (PVC_WOOD, CONCRETE)),
    ("Hỏa Trâu Spiking", "Hỏa Trâu", 500000, "Thấp", "low", "Bê tông, sân cứng ngoài trời", (CONCRETE,)),
    ("Mira Fly 2.6", "Mira", 700000, "Thấp", "low", "Thảm PVC, sàn gỗ, sân ngoài trời (chưa rõ có phải bê tông)", (PVC_WOOD,)),
    ("Lefus Volebo LP032", "Lefus", 750000, "Thấp", "low", "Ưu tiên sân thể thao trong nhà; chưa xác định loại mặt sàn", ()),
    ("Kamito Medago", "Kamito", 860000, "Thấp", "low", "Ưu tiên sân thể thao trong nhà; cần kiểm tra đế nếu chơi bê tông", ()),
]


def reference_description(price, source_collar, source_surface, surfaces):
    text = (
        f"Giá tham khảo theo danh sách cung cấp: {price:,} đ. "
        f"Cổ giày theo danh sách: {source_collar}. "
        f"Mặt sân được mô tả: {source_surface}. "
        "Thông tin chưa được kiểm chứng độc lập với hãng hoặc nhà bán hàng. "
        "Kích cỡ và tồn kho được tạo bằng lệnh nhập (nếu có) chỉ là dữ liệu GIẢ LẬP."
    )
    if source_collar == "Trung/cao":
        text += " Với bộ lọc cổ hiện tại, mẫu trung/cao được nhóm tạm vào 'Cổ cao'."
    if not surfaces:
        text += " CHƯA XÁC ĐỊNH mặt sân theo hai lựa chọn PVC/gỗ và bê tông; chưa tạo SKU để gợi ý hoặc đặt hàng."
    if len(surfaces) > 1:
        text += " Hai loại sân là khả năng sử dụng, KHÔNG phải hai loại hàng vật lý khác nhau."
    return text


class Command(BaseCommand):
    help = "Nhập 20 mẫu giày bóng chuyền: sản phẩm + thuộc tính; SKU thử nghiệm nếu có --sizes."

    def add_arguments(self, parser):
        parser.add_argument("--sizes", default="", help='Size GIẢ LẬP, VD "40,41,42,43"; bỏ trống để chỉ nhập sản phẩm.')
        parser.add_argument("--stock", type=int, default=0, help="Tồn kho GIẢ LẬP trên mỗi SKU mới (mặc định 0).")
        parser.add_argument("--preview", action="store_true", help="Xem trước toàn bộ dữ liệu, không ghi database.")

    def handle(self, *args, **options):
        raw_sizes = options["sizes"].strip()
        sizes = [x.strip() for x in raw_sizes.split(",")] if raw_sizes else []
        if sizes and (not all(x.isdigit() and 35 <= int(x) <= 49 for x in sizes)
                      or len(sizes) != len(set(sizes))):
            raise CommandError("--sizes phải gồm các cỡ không trùng nhau trong khoảng 35..49.")
        stock = options["stock"]
        if stock < 0:
            raise CommandError("--stock không được là số âm.")
        if stock and not sizes:
            raise CommandError("Muốn đặt --stock thì phải chọn --sizes.")

        if options["preview"]:
            self.stdout.write("XEM TRƯỚC - không ghi vào PostgreSQL:")
            for i, row in enumerate(SHOES, start=1):
                name, _, price, collar, _, surface_text, codes = row
                self.stdout.write(
                    f"{i:02d}. {name} | {price:,} VND | {collar} | "
                    f"{', '.join(codes) if codes else 'CHUA XAC MINH SAN'} | {surface_text}"
                )
            self.stdout.write(f"Tổng cộng {len(SHOES)} mẫu; 3 mẫu cần xác minh loại sân.")
            return

        new_products = old_products = new_skus = old_skus = 0
        no_surface = []
        with transaction.atomic():
            category, _ = Category.objects.get_or_create(
                slug=CATEGORY_SLUG,
                defaults={"name": "Giày bóng chuyền", "sport_name": "Bóng chuyền"},
            )

            for i, row in enumerate(SHOES, start=1):
                name, brand, price, collar_label, collar_code, surface_note, surfaces = row
                slug = slugify(name)
                product = Product.objects.filter(slug=slug).first()
                if product is None:
                    product = Product.objects.filter(category=category, name=name).first()
                if product is None:
                    product = Product.objects.create(
                        category=category,
                        name=name,
                        slug=slug,
                        brand=brand,
                        description=reference_description(price, collar_label, surface_note, surfaces),
                        is_active=True,
                    )
                    new_products += 1
                else:
                    if product.category_id != category.id:
                        raise CommandError(
                            f"Slug '{slug}' đã thuộc danh mục khác, không ghi đè: {name}."
                        )
                    old_products += 1

                evidence = (
                    f"Người dùng cung cấp: cổ {collar_label}, sân: {surface_note}. "
                    "Chưa xác minh độc lập với nguồn hãng."
                )
                if collar_label == "Trung/cao":
                    evidence += " Tạm quy đổi cổ trung/cao -> high để phù hợp biểu mẫu hiện tại."
                feature, _ = ProductFeature.objects.get_or_create(
                    product=product,
                    defaults={
                        "shoe_collar": collar_code,
                        "shoe_material": "",  # Không đoán chất liệu
                        "label_evidence": evidence,
                    },
                )
                if not feature.shoe_collar:
                    feature.shoe_collar = collar_code
                    feature.save(update_fields=["shoe_collar"])

                if not surfaces:
                    no_surface.append(name)
                for surface in surfaces:
                    for size in sizes:
                        # 2 mã sân của cùng một mẫu đang được tạo như SKU demo riêng.
                        # Tồn kho ảo này KHÔNG thể dùng cho bán hàng thực tế.
                        sku = f"VB-{i:02d}-{surface}-{size}"
                        _, created = ProductVariant.objects.get_or_create(
                            product=product,
                            size=size,
                            surface=surface,
                            option="",
                            defaults={
                                "sku": sku,
                                "price": Decimal(price),
                                "stock": stock,
                                "is_active": True,
                            },
                        )
                        if created:
                            new_skus += 1
                        else:
                            old_skus += 1
                self.stdout.write(f"[{i:02d}/20] {name}: {price:,} VND | {', '.join(surfaces) or 'CHUA RO LOAI SAN'}")

        self.stdout.write(self.style.SUCCESS(
            f"HOAN TAT: {new_products} san pham moi, {old_products} san pham da co; "
            f"{new_skus} SKU moi, {old_skus} SKU da co."
        ))
        if no_surface:
            self.stdout.write(self.style.WARNING(
                "CHUA TAO SKU CHO 3 MAU CAN XAC MINH LOAI SAN: " + "; ".join(no_surface)
            ))
        if not sizes:
            self.stdout.write(self.style.WARNING(
                "Bạn chưa truyền --sizes nên mới nhập thông tin 20 sản phẩm; "
                "chưa có SKU bán hàng và chưa thể gợi ý."
            ))
        elif stock == 0:
            self.stdout.write(self.style.WARNING(
                "Tồn kho SKU mới = 0. Hãy cập nhật dữ liệu tồn kho trước khi thử gợi ý."
            ))
        else:
            self.stdout.write(self.style.WARNING(
                "CẢNH BÁO: SIZE VÀ TỒN KHO LÀ DỮ LIỆU GIẢ LẬP. "
                "Đặc biệt mẫu Peace Max P68-146 có 2 mã sân dùng chung mẫu giày; "
                "không coi hai SKU thử nghiệm này là hai kho hàng thật."
            ))
