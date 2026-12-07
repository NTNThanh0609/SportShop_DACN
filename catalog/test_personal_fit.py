
from django.test import TestCase
from django.urls import reverse

from .models import (
    Category,
    Product,
    ProductFeature,
    ProductVariant,
)


class SmartFitTests(TestCase):

    def setUp(self):
        category = Category.objects.create(
            name="Vợt cầu lông",
            slug="racket",
            sport_name="Cầu lông",
        )

        self.product = Product.objects.create(
            category=category,
            name="Vợt Smart Fit Test",
            slug="vot-smart-fit-test",
        )

        ProductFeature.objects.create(
            product=self.product,
            racket_levels=["beginner"],
            racket_purposes=["practice"],
        )

        ProductVariant.objects.create(
            product=self.product,
            sku="SMART-FIT-001",
            price=500000,
            stock=5,
        )

        self.detail_url = reverse(
            "catalog:detail",
            kwargs={"slug":self.product.slug},
        )

        self.needs = {
            "kind": "racket",
            "budget": 1000000,
            "level": "beginner",
            "purpose": "practice",
        }

    def test_no_profile_hides_smart_fit(self):
        response = self.client.get(self.detail_url)

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(
            response,
            "ss-smart-fit__score",
        )

    def test_recommendation_saves_preferences(self):
        response = self.client.post(
            reverse("recommender:results"),
            self.needs,
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            self.client.session[
                "sportshop_recommend_needs"
            ]["kind"],
            "racket",
        )

    def test_product_matches_preferences(self):
        self.client.post(
            reverse("recommender:results"),
            self.needs,
        )

        response = self.client.get(self.detail_url)

        self.assertContains(response, "100/100")
        self.assertContains(response, "2/2")
        self.assertContains(response, "500.000 đ")
        self.assertContains(response, "SMART-FIT-001")

    def test_product_outside_budget(self):
        needs = {
            **self.needs,
            "budget": 100000,
        }

        self.client.post(
            reverse("recommender:results"),
            needs,
        )

        response = self.client.get(self.detail_url)

        self.assertContains(
            response,
            "ss-smart-fit__unavailable",
        )
