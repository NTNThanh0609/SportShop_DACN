
from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from catalog.models import Category, Product, ProductVariant
from .models import WishlistItem


class WishlistTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        User = get_user_model()

        cls.user = User.objects.create_user(
            username="customer_test",
            password="TestPassword123!",
        )

        cls.other_user = User.objects.create_user(
            username="other_customer",
            password="TestPassword123!",
        )

        cls.category = Category.objects.create(
            name="Giày bóng đá",
            slug="shoes",
            sport_name="Bóng đá",
        )

        cls.product = Product.objects.create(
            category=cls.category,
            name="Giày kiểm thử Wishlist",
            slug="wishlist-test-shoes",
            is_active=True,
        )

        ProductVariant.objects.create(
            product=cls.product,
            sku="WISH-SHOE-42",
            size="42",
            surface="TF",
            price=900000,
            stock=5,
            is_active=True,
        )

    def setUp(self):
        self.add_url = reverse(
            "wishlist:add",
            args=[self.product.pk],
        )
        self.remove_url = reverse(
            "wishlist:remove",
            args=[self.product.pk],
        )

    def test_login_required(self):
        response = self.client.get(
            reverse("wishlist:list")
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn(
            "/accounts/login/",
            response["Location"],
        )

    def test_guest_cannot_add(self):
        response = self.client.post(self.add_url)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(WishlistItem.objects.count(), 0)

    def test_add_product(self):
        self.client.force_login(self.user)

        response = self.client.post(self.add_url)

        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            WishlistItem.objects.filter(
                user=self.user,
                product=self.product,
            ).exists()
        )

    def test_duplicate_add_is_safe(self):
        self.client.force_login(self.user)

        self.client.post(self.add_url)
        self.client.post(self.add_url)

        self.assertEqual(
            WishlistItem.objects.filter(
                user=self.user,
                product=self.product,
            ).count(),
            1,
        )

    def test_remove_product(self):
        self.client.force_login(self.user)

        self.client.post(self.add_url)
        self.client.post(self.remove_url)

        self.assertFalse(
            WishlistItem.objects.filter(
                user=self.user,
                product=self.product,
            ).exists()
        )

    def test_users_are_isolated(self):
        WishlistItem.objects.create(
            user=self.user,
            product=self.product,
        )

        self.client.force_login(self.other_user)

        response = self.client.get(
            reverse("wishlist:list")
        )

        self.assertNotContains(
            response,
            self.product.name,
        )

        self.client.post(self.remove_url)

        self.assertTrue(
            WishlistItem.objects.filter(
                user=self.user,
                product=self.product,
            ).exists()
        )

    def test_get_cannot_modify_wishlist(self):
        self.client.force_login(self.user)

        response = self.client.get(self.add_url)

        self.assertEqual(response.status_code, 405)
        self.assertEqual(WishlistItem.objects.count(), 0)

    def test_inactive_product_cannot_be_added(self):
        self.client.force_login(self.user)

        self.product.is_active = False
        self.product.save(update_fields=["is_active"])

        response = self.client.post(self.add_url)

        self.assertEqual(response.status_code, 404)
        self.assertEqual(WishlistItem.objects.count(), 0)

    def test_external_redirect_is_rejected(self):
        self.client.force_login(self.user)

        response = self.client.post(
            self.add_url,
            {"next": "https://evil.example/"},
        )

        self.assertRedirects(
            response,
            reverse("wishlist:list"),
        )

    def test_wishlist_page_displays_product(self):
        self.client.force_login(self.user)

        WishlistItem.objects.create(
            user=self.user,
            product=self.product,
        )

        response = self.client.get(
            reverse("wishlist:list")
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            self.product.name,
        )
        self.assertContains(
            response,
            "Đã yêu thích",
        )

    def test_csrf_protection(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)

        response = client.post(self.add_url)

        self.assertEqual(response.status_code, 403)
        self.assertEqual(WishlistItem.objects.count(), 0)
