from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from catalog.models import Category, Product

from .models import Review


class ReviewsTestCase(TestCase):
    def setUp(self):
        category = Category.objects.create(
            name="Giày bóng đá", slug="shoes", sport_name="Bóng đá"
        )
        self.product = Product.objects.create(
            category=category, name="Giày thử nghiệm", slug="giay-thu-nghiem"
        )
        user_model = get_user_model()
        self.user = user_model.objects.create_user(username="review_user", password="testpass123")
        self.other = user_model.objects.create_user(username="other_review", password="testpass123")
        self.detail_url = reverse("catalog:detail", args=[self.product.slug])
        self.save_url = reverse("reviews:save", args=[self.product.slug])
        self.delete_url = reverse("reviews:delete", args=[self.product.slug])

    def test_guest_can_read_but_cannot_write(self):
        response = self.client.get(self.detail_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Đánh giá sản phẩm")
        response = self.client.post(self.save_url, {"rating": 5, "comment": "Sản phẩm dùng rất tốt"})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Review.objects.count(), 0)

    def test_authenticated_user_can_create_review(self):
        self.client.force_login(self.user)
        response = self.client.post(self.save_url, {"rating": 5, "comment": "Sản phẩm dùng rất tốt"})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Review.objects.count(), 1)
        self.assertEqual(Review.objects.get().rating, 5)

    def test_second_review_updates_instead_of_duplicating(self):
        self.client.force_login(self.user)
        self.client.post(self.save_url, {"rating": 5, "comment": "Sản phẩm dùng rất tốt"})
        self.client.post(self.save_url, {"rating": 3, "comment": "Chất lượng tạm ổn"})
        self.assertEqual(Review.objects.count(), 1)
        self.assertEqual(Review.objects.get().rating, 3)

    def test_invalid_rating_or_comment_does_not_create_review(self):
        self.client.force_login(self.user)
        self.client.post(self.save_url, {"rating": 6, "comment": "Sản phẩm dùng rất tốt"})
        self.client.post(self.save_url, {"rating": 4, "comment": "Quá ngắn"})
        self.assertEqual(Review.objects.count(), 0)

    def test_review_is_visible_on_product_detail(self):
        Review.objects.create(
            user=self.user, product=self.product, rating=4,
            comment="Nhận xét mẫu cho sản phẩm",
        )
        response = self.client.get(self.detail_url)
        self.assertContains(response, "Nhận xét mẫu cho sản phẩm")
        self.assertEqual(response.context["review_summary"]["average"], 4)

    def test_admin_can_hide_review(self):
        Review.objects.create(
            user=self.user, product=self.product, rating=1,
            comment="Nhận xét cần ẩn khỏi trang", is_visible=False,
        )
        response = self.client.get(self.detail_url)
        self.assertNotContains(response, "Nhận xét cần ẩn khỏi trang")

    def test_user_cannot_delete_someone_elses_review(self):
        Review.objects.create(
            user=self.user, product=self.product, rating=5,
            comment="Người khác không được xóa",
        )
        self.client.force_login(self.other)
        self.client.post(self.delete_url)
        self.assertEqual(Review.objects.count(), 1)

    def test_user_can_delete_own_review(self):
        Review.objects.create(
            user=self.user, product=self.product, rating=5,
            comment="Đánh giá có thể xóa",
        )
        self.client.force_login(self.user)
        self.client.post(self.delete_url)
        self.assertEqual(Review.objects.count(), 0)

    def test_get_requests_do_not_mutate_reviews(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(self.save_url).status_code, 405)
        self.assertEqual(self.client.get(self.delete_url).status_code, 405)

    def test_csrf_protection(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        response = client.post(self.save_url, {"rating": 5, "comment": "Dữ liệu hợp lệ thử CSRF"})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(Review.objects.count(), 0)

    def test_ajax_save_renders_updated_review_without_redirect(self):
        self.client.force_login(self.user)
        response = self.client.post(
            self.save_url,
            {"rating": 5, "comment": "Giày sử dụng rất ổn định"},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/json")
        body = response.json()
        self.assertTrue(body["ok"])
        self.assertIn("Giày sử dụng rất ổn định", body["html"])
        self.assertIn("Cập nhật đánh giá", body["html"])
        self.assertEqual(Review.objects.count(), 1)

    def test_ajax_invalid_review_shows_inline_error(self):
        self.client.force_login(self.user)
        response = self.client.post(
            self.save_url,
            {"rating": 4, "comment": "ngắn"},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(response.status_code, 400)
        body = response.json()
        self.assertFalse(body["ok"])
        self.assertIn("review-feedback--error", body["html"])
        self.assertIn("ngắn", body["html"])
        self.assertEqual(Review.objects.count(), 0)

    def test_ajax_delete_refreshes_review_section(self):
        Review.objects.create(
            user=self.user, product=self.product, rating=5,
            comment="Nhận xét dùng để thử xóa",
        )
        self.client.force_login(self.user)
        response = self.client.post(
            self.delete_url, HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertTrue(body["ok"])
        self.assertIn("Đã xóa đánh giá", body["html"])
        self.assertEqual(Review.objects.count(), 0)

    def test_ajax_hidden_review_does_not_become_public(self):
        Review.objects.create(
            user=self.user, product=self.product, rating=1,
            comment="Nhận xét đã được ẩn", is_visible=False,
        )
        self.client.force_login(self.user)
        response = self.client.post(
            self.save_url,
            {"rating": 4, "comment": "Tôi cập nhật nhận xét này"},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertTrue(body["ok"])
        review = Review.objects.get()
        self.assertFalse(review.is_visible)
        self.assertIn("đang được", body["html"])
        self.assertIn("ẩn", body["html"])
