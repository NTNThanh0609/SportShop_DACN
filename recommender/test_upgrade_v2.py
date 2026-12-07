
from django.test import TestCase
from django.urls import reverse

from catalog.models import (
    Category,
    Product,
    ProductFeature,
    ProductVariant,
)

from .forms import RecommendForm
from .services import recommend


class RecommendationV2Tests(TestCase):

    def setUp(self):
        category = Category.objects.create(
            name="Vợt cầu lông",
            slug="racket",
            sport_name="Cầu lông",
        )

        for index in range(1, 6):
            product = Product.objects.create(
                category=category,
                name=f"Vợt thử nghiệm {index}",
                slug=f"vot-thu-nghiem-{index}",
            )

            ProductFeature.objects.create(
                product=product,
                racket_levels=[
                    "beginner" if index <= 3 else "advanced"
                ],
                racket_purposes=["practice"],
            )

            ProductVariant.objects.create(
                product=product,
                sku=f"TEST-RACKET-{index}",
                price=400000 + index * 100000,
                stock=5,
            )

        self.needs = {
            "kind": "racket",
            "budget": 1000000,
            "level": "beginner",
            "purpose": "practice",
        }

    def test_returns_only_three_products(self):
        items = recommend(self.needs)

        self.assertEqual(len(items), 3)

        self.assertEqual(
            [item.product.slug for item in items],
            [
                "vot-thu-nghiem-1",
                "vot-thu-nghiem-2",
                "vot-thu-nghiem-3",
            ],
        )

    def test_score_explains_matching_preferences(self):
        items = recommend(self.needs)

        first = items[0]

        self.assertEqual(first.score, 100)
        self.assertEqual(first.matched_preferences, 2)
        self.assertEqual(first.total_preferences, 2)

    def test_reason_uses_vietnamese_currency(self):
        items = recommend(self.needs)

        self.assertTrue(
            any(
                "500.000 đ" in reason
                for reason in items[0].reasons
            )
        )

    def test_no_preferences_means_no_score(self):
        needs = {
            **self.needs,
            "level": "",
            "purpose": "",
        }

        items = recommend(needs)

        self.assertEqual(len(items), 3)

        self.assertTrue(
            all(item.score is None for item in items)
        )

    def test_indoor_shoes_accept_ic(self):
        form = RecommendForm(
            data={
                "kind": "badminton-shoes",
                "budget": 2000000,
                "size": "42",
                "surface": "IC",
            }
        )

        self.assertTrue(form.is_valid(), form.errors)

    def test_result_page_shows_explanation(self):
        response = self.client.post(
            reverse("recommender:results"),
            data=self.needs,
        )

        self.assertEqual(response.status_code, 200)

        self.assertContains(
            response,
            "ss-match-summary",
        )

        self.assertContains(
            response,
            "500.000 đ",
        )

        self.assertEqual(
            len(response.context["items"]),
            3,
        )
