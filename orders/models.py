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

    # PAYMENT_METHODS_V1 - options are saved per order.
    class PaymentMethod(models.TextChoices):
        COD = "cod", "COD - Thanh to\u00e1n khi nh\u1eadn h\u00e0ng"
        BANK = "bank", "Chuy\u1ec3n kho\u1ea3n ng\u00e2n h\u00e0ng"
        MOMO = "momo", "V\u00ed MoMo"

    class PaymentStatus(models.TextChoices):
        UNPAID = "unpaid", "Ch\u01b0a thanh to\u00e1n"
        PENDING = "pending", "Ch\u1edd thanh to\u00e1n / x\u00e1c nh\u1eadn"
        PAID = "paid", "\u0110\u00e3 thanh to\u00e1n"
        REFUND_DUE = "refund_due", "C\u1ea7n ho\u00e0n ti\u1ec1n"

    payment_method = models.CharField(
        "Ph\u01b0\u01a1ng th\u1ee9c thanh to\u00e1n",
        max_length=10, choices=PaymentMethod.choices,
        default="cod",
    )
    payment_status = models.CharField(
        "Tr\u1ea1ng th\u00e1i thanh to\u00e1n",
        max_length=16, choices=PaymentStatus.choices,
        default="unpaid",
    )
    estimated_delivery_from = models.DateField(
        "Giao d\u1ef1 ki\u1ebfn t\u1eeb ng\u00e0y", null=True, blank=True
    )
    estimated_delivery_to = models.DateField(
        "Giao d\u1ef1 ki\u1ebfn \u0111\u1ebfn ng\u00e0y", null=True, blank=True
    )
    payment_confirmed_at = models.DateTimeField(
        "Xác nhận thanh toán lúc", null=True, blank=True
    )

    # Ma giao dich ngan hang do SePay cung cap.
    # UNIQUE ngan mot giao dich duoc gan cho nhieu don hang.
    bank_transaction_id = models.CharField(
        "Mã giao dịch ngân hàng",
        max_length=80,
        unique=True,
        null=True,
        blank=True,
    )

    # Khach tu bao da chuyen tien - khong phai bang chung thanh toan.
    payment_reported_at = models.DateTimeField(
        "Khách báo đã chuyển tiền lúc",
        null=True,
        blank=True,
    )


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

# SPORTSHOP - ORDER STATUS HISTORY
class OrderStatusHistory(models.Model):

    class Source(models.TextChoices):
        STAFF = "staff", "Cửa hàng"
        CUSTOMER = "customer", "Khách hàng"

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="status_history",
        verbose_name="Đơn hàng",
    )

    from_status = models.CharField(
        "Trạng thái trước",
        max_length=12,
        choices=Order.Status.choices,
    )

    to_status = models.CharField(
        "Trạng thái sau",
        max_length=12,
        choices=Order.Status.choices,
    )

    source = models.CharField(
        "Người thực hiện",
        max_length=10,
        choices=Source.choices,
    )

    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="order_status_history_entries",
        verbose_name="Tài khoản thực hiện",
    )

    changed_at = models.DateTimeField(
        "Thời điểm thay đổi",
        auto_now_add=True,
        db_index=True,
    )

    class Meta:
        ordering = ["changed_at", "id"]
        verbose_name = "Lịch sử trạng thái đơn hàng"
        verbose_name_plural = "Lịch sử trạng thái đơn hàng"

    def __str__(self):
        return (
            f"Đơn #{self.order_id}: "
            f"{self.get_from_status_display()} → "
            f"{self.get_to_status_display()}"
        )
