from django.conf import settings
from django.core.validators import MaxValueValidator, MinLengthValidator, MinValueValidator
from django.db import models


class Review(models.Model):
    STAR_CHOICES = [
        (5, "5 sao - Rất tốt"),
        (4, "4 sao - Tốt"),
        (3, "3 sao - Bình thường"),
        (2, "2 sao - Chưa tốt"),
        (1, "1 sao - Không hài lòng"),
    ]

    product = models.ForeignKey(
        "catalog.Product",
        on_delete=models.CASCADE,
        related_name="reviews",
        verbose_name="Sản phẩm",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="product_reviews",
        verbose_name="Người đánh giá",
    )
    rating = models.PositiveSmallIntegerField(
        "Số sao",
        choices=STAR_CHOICES,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )
    comment = models.TextField(
        "Nhận xét",
        max_length=1000,
        validators=[MinLengthValidator(10)],
    )
    is_visible = models.BooleanField("Hiển thị công khai", default=True)
    created_at = models.DateTimeField("Ngày đánh giá", auto_now_add=True)
    updated_at = models.DateTimeField("Cập nhật lúc", auto_now=True)

    class Meta:
        verbose_name = "Đánh giá sản phẩm"
        verbose_name_plural = "Đánh giá sản phẩm"
        ordering = ["-updated_at", "-pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "product"],
                name="unique_review_user_product",
            ),
        ]

    def __str__(self):
        return f"{self.user} - {self.product} - {self.rating}/5"
