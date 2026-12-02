"""Import the user's 20 indoor/badminton-shoe listings into SportShop.

This command deliberately targets category ``badminton-shoes`` (NOT football).
Five models are already present in ``volleyball-shoes``; they will remain
untouched. If importing them here, separate category-specific product rows
and DEMO SKUs are made because the starter schema has a single FK category.
This does not imply separate real-world stock.

Names, prices, collar labels and floor notes are user-supplied reference data,
not independently verified for sales. --sizes/--stock create DEMO inventory.
"""

from decimal import Decimal

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils.text import slugify

from catalog.models import Category, Product, ProductFeature, ProductVariant

CATEGORY_SLUG = 'badminton-shoes'
PVC_WOOD = 'PVC_WOOD'
CONCRETE = 'CONCRETE'

# Tuples: name, brand, price_VND, collar_label, collar_code,
#         surface_description, verified_from_user_surface_codes, starred_price, shared_with_volleyball.
# "verified_from_user" means supported by the supplied listing, NOT verified with manufacturers.
SHOES = [
    # Five products already imported for volleyball; optionally also show in badminton.
    ('Kamito Sabeto Indoor', 'Kamito', 499000, 'Thấp', 'low', 'Thảm PVC, sàn gỗ', (PVC_WOOD,), False, True),
    ('Mira Fly', 'Mira', 599000, 'Thấp', 'low', 'Thảm PVC, sàn gỗ', (PVC_WOOD,), False, True),
    ('Mizuno Thunder Blade Z', 'Mizuno', 1016500, 'Thấp', 'low', 'Thảm PVC, sàn gỗ', (PVC_WOOD,), False, True),
    ('ASICS Upcourt 6', 'ASICS', 1349000, 'Thấp', 'low', 'Thảm PVC, sàn gỗ', (PVC_WOOD,), False, True),
    ('Mizuno Cyclone Speed 4', 'Mizuno', 1450000, 'Thấp', 'low', 'Thảm PVC, sàn gỗ', (PVC_WOOD,), False, True),
    # Fifteen additional models supplied for the badminton / indoor-court section.
    ('Kawasaki K3326', 'Kawasaki', 495000, 'Thấp', 'low', 'Thảm PVC, sàn gỗ', (PVC_WOOD,), True, False),
    ('Taro TR024-1', 'Taro', 499000, 'Thấp', 'low', 'Thảm PVC, sàn gỗ', (PVC_WOOD,), False, False),
    ('Taro TR024-2', 'Taro', 499000, 'Thấp', 'low', 'Thảm PVC, sàn gỗ', (PVC_WOOD,), False, False),
    ('Kumpoo KH D02', 'Kumpoo', 850000, 'Thấp', 'low', 'Thảm PVC, sàn gỗ', (PVC_WOOD,), False, False),
    ('Yonex Bubble Out (AL/SS)', 'Yonex', 899000, 'Thấp', 'low', 'Thảm PVC, sàn gỗ', (PVC_WOOD,), False, False),
    ('Victor A970NTD', 'Victor', 1550000, 'Thấp', 'low', 'Thảm PVC, sàn gỗ', (PVC_WOOD,), True, False),
    ('Victor P9200 NTD', 'Victor', 1700000, 'Thấp', 'low', 'Thảm PVC, sàn gỗ', (PVC_WOOD,), False, False),
    ('ASICS GEL-ROCKET 12 Men', 'ASICS', 1709000, 'Thấp', 'low', 'Thảm PVC, sàn gỗ', (PVC_WOOD,), False, False),
    ('Mizuno Dynablitz Mid', 'Mizuno', 1750000, 'Trung (Mid)', 'high', 'Thảm PVC, sàn gỗ', (PVC_WOOD,), False, False),
    ('Felet Flying Pro V2', 'Felet', 1979000, 'Thấp', 'low', 'Thảm PVC, sàn gỗ', (PVC_WOOD,), False, False),
    ('Promax PR-22068', 'Promax', 445000, 'Thấp', 'low', 'Sân bê tông, xi măng', (CONCRETE,), False, False),
    ('Lefus L05', 'Lefus', 480000, 'Thấp', 'low', 'Bê tông khô; cũng dùng cho sân thảm (chưa xác định có phải PVC hoặc sàn gỗ)', (CONCRETE,), False, False),
    ('Promax PR-07122', 'Promax', 520000, 'Thấp', 'low', 'Sân bê tông, xi măng', (CONCRETE,), False, False),
    ('Promax Muran', 'Promax', 610000, 'Thấp', 'low', 'Sân bê tông, sân thể thao trong nhà (chưa xác định có phải PVC/sàn gỗ)', (CONCRETE,), False, False),
    ('Lefus L018', 'Lefus', 640000, 'Thấp', 'low', 'Sân bê tông, sân gạch, sân thảm (chưa xác định có phải PVC/sàn gỗ)', (CONCRETE,), False, False),
]


def make_description(row):
    name, brand, price, collar, collar_code, surface_note, codes, starred, shared = row
    note = (
        f'Giá tham khảo theo danh sách người dùng: {price:,} đ' + ('*' if starred else '') + '. '
        f'Kiểu cổ theo danh sách: {collar}. '
        f'Mặt sân theo danh sách: {surface_note}. '
        'Thông số và giá chưa được kiểm chứng độc lập với hãng hoặc nhà bán hàng. '
        'Size và tồn kho do lệnh nhập tạo là DỮ LIỆU GIẢ LẬP, không phải hàng có sẵn.'
    )
    if starred:
        note += ' Dấu * đi theo giá tham khảo gốc; chưa có chú thích về dấu *.'
    if collar == 'Trung (Mid)':
        note += ' Nhóm tạm thành cổ cao cho bộ lọc low/high; cần thêm lựa chọn Mid khi hoàn thiện hệ thống.'
    if shared:
        note += (
            ' Mẫu này cũng đã xuất hiện trong danh mục giày bóng chuyền. '
            'Hai bản ghi theo danh mục không đại diện cho hai kho hàng độc lập.'
        )
    return note


class Command(BaseCommand):
    help = 'Nhập 20 mẫu giày theo danh sách vào Giày cầu lông; chỉ tạo SKU DEMO khi truyền --sizes.'

    def add_arguments(self, parser):
        parser.add_argument('--preview', action='store_true', help='Xem trước; không ghi dữ liệu.')
        parser.add_argument('--sizes', default='', help='Các size GIẢ LẬP, ví dụ "40,41,42,43".')
        parser.add_argument('--stock', type=int, default=0, help='Tồn kho GIẢ LẬP cho SKU mới, mặc định 0.')
        parser.add_argument(
            '--skip-shared', action='store_true',
            help='Chỉ nhập 15 mẫu mới, bỏ qua 5 mẫu đã có trong danh mục bóng chuyền.',
        )

    def handle(self, *args, **options):
        raw_sizes = options['sizes'].strip()
        sizes = [v.strip() for v in raw_sizes.split(',')] if raw_sizes else []
        if sizes and (
            not all(v.isdigit() and 35 <= int(v) <= 49 for v in sizes)
            or len(sizes) != len(set(sizes))
        ):
            raise CommandError('--sizes phải gồm các cỡ không trùng nhau từ 35 đến 49.')
        stock = options['stock']
        if stock < 0:
            raise CommandError('--stock không được âm.')
        if stock > 0 and not sizes:
            raise CommandError('Có --stock thì phải truyền --sizes.')

        chosen = [
            (index, row) for index, row in enumerate(SHOES, start=1)
            if not (options['skip_shared'] and row[8])
        ]
        if options['preview']:
            self.stdout.write('XEM TRƯỚC — KHÔNG GHI VÀO POSTGRESQL')
            for index, row in chosen:
                name, _, price, collar, _, note, codes, starred, shared = row
                shared_tag = ' [đã có ở Giày bóng chuyền]' if shared else ''
                self.stdout.write(
                    f'{index:02d}. {name} | {price:,}đ' + ('*' if starred else '') +
                    f' | Cổ: {collar} | Sân: {", ".join(codes)} | {note}{shared_tag}'
                )
            self.stdout.write(f'Tổng cộng {len(chosen)} sản phẩm sẽ nhập vào Giày cầu lông.')
            return

        created_products = reused_products = created_skus = reused_skus = 0
        with transaction.atomic():
            category, _ = Category.objects.get_or_create(
                slug=CATEGORY_SLUG,
                defaults={'name': 'Giày cầu lông', 'sport_name': 'Cầu lông'},
            )
            for index, row in chosen:
                name, brand, price, collar_label, collar_code, note, surfaces, starred, shared = row
                product = Product.objects.filter(category=category, name=name).first()
                if product is None:
                    # Category-specific slug avoids stealing existing volleyball products.
                    desired_slug = f'{slugify(name)}-badminton-shoes'
                    collision = Product.objects.filter(slug=desired_slug).first()
                    if collision is not None:
                        if collision.category_id != category.id or collision.name != name:
                            raise CommandError(
                                f'Slug {desired_slug} đã dùng cho sản phẩm khác, không ghi đè dữ liệu.'
                            )
                        product = collision
                    else:
                        product = Product.objects.create(
                            category=category,
                            name=name,
                            slug=desired_slug,
                            brand=brand,
                            description=make_description(row),
                            is_active=True,
                        )
                        created_products += 1
                # Existing product data (brand, images and descriptions) stays unchanged.
                feat, _ = ProductFeature.objects.get_or_create(
                    product=product,
                    defaults={
                        'shoe_collar': collar_code,
                        'shoe_material': '',  # Unknown: do not guess.
                        'label_evidence': (
                            f'Dữ liệu người dùng: cổ {collar_label}, sân {note}. '
                            'Chưa xác minh độc lập với nhà sản xuất.'
                        ),
                    },
                )
                if not feat.shoe_collar:
                    feat.shoe_collar = collar_code
                    feat.save(update_fields=['shoe_collar'])

                for surface in surfaces:
                    for size in sizes:
                        sku = f'BD-{index:02d}-{surface}-{size}'
                        _, made = ProductVariant.objects.get_or_create(
                            product=product,
                            size=size,
                            surface=surface,
                            option='',
                            defaults={
                                'sku': sku,
                                'price': Decimal(price),
                                'stock': stock,
                                'is_active': True,
                            },
                        )
                        if made:
                            created_skus += 1
                        else:
                            reused_skus += 1
                self.stdout.write(
                    f'[{index:02d}/{len(SHOES)}] {name} — {price:,}đ — {", ".join(surfaces)}'
                )

        # Each selected row represents an existing or new product.
        reused_products = len(chosen) - created_products
        self.stdout.write(self.style.SUCCESS(
            f'HOÀN TẤT: {created_products} sản phẩm mới, {reused_products} đã có; '
            f'{created_skus} SKU mới, {reused_skus} SKU đã có.'
        ))
        if any(row[8] for _, row in chosen):
            self.stdout.write(self.style.WARNING(
                'Có 5 mẫu đã nằm trong Giày bóng chuyền. Bản ghi và SKU demo tạo cho '
                'Giày cầu lông KHÔNG phải tồn kho vật lý độc lập. Khi bán thật cần thiết kế tồn kho dùng chung.'
            ))
        if not sizes:
            self.stdout.write(self.style.WARNING(
                'Chưa tạo SKU. Hãy thêm size, giá và tồn kho thật qua Admin hoặc '
                'chạy lại với --sizes và --stock để thử nghiệm.'
            ))
        elif stock == 0:
            self.stdout.write(self.style.WARNING(
                'SKU mới có stock=0 nên chưa đủ điều kiện hiển thị/bán/gợi ý.'
            ))
        else:
            self.stdout.write(self.style.WARNING(
                'CHÚ Ý: Size và tồn kho mới tạo là GIẢ LẬP. Giá/mặt sân/chất liệu '
                'cần xác minh trước khi sử dụng kinh doanh hoặc đánh giá đồ án.'
            ))
