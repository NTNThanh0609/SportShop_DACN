from django.core.validators import MinValueValidator
from django.db import models
from django.urls import reverse


class Category(models.Model):
    name = models.CharField('Tên danh mục', max_length=100)
    slug = models.SlugField(unique=True, help_text='racket hoặc shoes đối với bộ gợi ý')
    sport_name = models.CharField('Môn thể thao', max_length=80)

    class Meta:
        verbose_name_plural = 'Danh mục'
        ordering = ['name']

    def __str__(self):
        return self.name



class Product(models.Model):
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name='products'
    )
    name = models.CharField('Tên sản phẩm', max_length=220)
    slug = models.SlugField(unique=True, max_length=230)
    brand = models.CharField('Thương hiệu', max_length=120, blank=True)
    description = models.TextField('Mô tả', blank=True)

    image_url = models.CharField(
        'Ảnh chính (URL hoặc đường dẫn ảnh)',
        max_length=500,
        blank=True
    )

    source_url = models.URLField('Nguồn thông số', blank=True)
    source_accessed_on = models.DateField(
        'Ngày thu thập', null=True, blank=True
    )
    is_active = models.BooleanField('Đang kinh doanh', default=True)
    created_at = models.DateTimeField(auto_now_add=True)


    class Meta:
        ordering = ['name']
        verbose_name_plural = 'Sản phẩm'

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('catalog:detail', kwargs={'slug': self.slug})

    @property
    def emoji(self):
        return '🏸' if self.category.slug == 'racket' else '⚽'


class ProductFeature(models.Model):
    """Thông số và nhãn gợi ý. Nhãn phải được chứng minh từ nguồn hoặc quy tắc."""
    product = models.OneToOneField(Product, on_delete=models.CASCADE, related_name='features')
    racket_weight_grams = models.PositiveSmallIntegerField('Trọng lượng vợt (g)', null=True, blank=True)
    racket_flex = models.CharField('Độ cứng vợt', max_length=50, blank=True)
    racket_balance = models.CharField('Điểm cân bằng', max_length=50, blank=True)
    racket_levels = models.JSONField('Các trình độ phù hợp', default=list, blank=True)
    racket_purposes = models.JSONField('Các mục đích phù hợp', default=list, blank=True)
    shoe_collar = models.CharField('Kiểu cổ', max_length=24, blank=True)
    shoe_material = models.CharField('Chất liệu', max_length=24, blank=True)
    label_evidence = models.TextField('Căn cứ gán nhãn', blank=True)
    rules_version = models.CharField('Phiên bản quy tắc', max_length=30, default='v1')

    def __str__(self):
        return f'Thuộc tính: {self.product.name}'


class ProductImage(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='images')
    url = models.URLField()
    alt = models.CharField(max_length=200, blank=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['order', 'id']

    def __str__(self):
        return self.alt or self.product.name


class ProductVariant(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='variants')
    sku = models.CharField('Mã SKU', max_length=60, unique=True)
    size = models.CharField('Kích cỡ', max_length=12, blank=True, help_text='Giày: 39/40/41...; vợt: để trống')
    surface = models.CharField('Loại sân', max_length=12, blank=True, help_text='TF/FG/IC; vợt: để trống')
    option = models.CharField('Biến thể khác', max_length=70, blank=True, help_text='Ví dụ màu sắc hoặc loại cán vợt')
    price = models.DecimalField('Giá bán', max_digits=12, decimal_places=0, validators=[MinValueValidator(0)])
    stock = models.PositiveIntegerField('Tồn kho', default=0)
    is_active = models.BooleanField('Đang bán', default=True)

    class Meta:
        ordering = ['product', 'sku']
        verbose_name_plural = 'Biến thể (SKU)'
        constraints = [models.UniqueConstraint(fields=['product', 'size', 'surface', 'option'], name='unique_product_size_surface')]

    def __str__(self):
        extras = ' '.join(x for x in [self.size, self.surface] if x)
        return f'{self.product.name} / {self.sku}' + (f' ({extras})' if extras else '')
