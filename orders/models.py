import uuid
from django.conf import settings
from django.db import models
from catalog.models import ProductVariant


class Order(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Chờ xác nhận'
        CONFIRMED = 'confirmed', 'Đã xác nhận'
        SHIPPING = 'shipping', 'Đang giao'
        COMPLETED = 'completed', 'Hoàn tất'
        CANCELLED = 'cancelled', 'Đã hủy'

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='orders')
    request_key = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    recipient_name = models.CharField('Người nhận', max_length=150)
    phone = models.CharField('Số điện thoại', max_length=20)
    address = models.CharField('Địa chỉ nhận hàng', max_length=400)
    note = models.TextField('Ghi chú', blank=True)
    status = models.CharField('Trạng thái', max_length=12, choices=Status.choices, default=Status.PENDING)
    shipping_fee = models.DecimalField('Phí giao hàng giả lập', max_digits=12, decimal_places=0, default=0)
    total = models.DecimalField('Tổng tiền', max_digits=14, decimal_places=0, default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name_plural = 'Đơn hàng'

    def __str__(self):
        return f'Đơn #{self.pk} - {self.get_status_display()}'


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    variant = models.ForeignKey(ProductVariant, on_delete=models.PROTECT, related_name='order_items')
    product_name = models.CharField('Tên lúc đặt', max_length=220)
    sku_snapshot = models.CharField('SKU lúc đặt', max_length=60)
    size_snapshot = models.CharField('Kích cỡ lúc đặt', max_length=12, blank=True)
    unit_price = models.DecimalField('Đơn giá lúc đặt', max_digits=12, decimal_places=0)
    quantity = models.PositiveIntegerField('Số lượng')

    @property
    def subtotal(self):
        return self.unit_price * self.quantity

    def __str__(self):
        return f'{self.product_name} x {self.quantity}'
