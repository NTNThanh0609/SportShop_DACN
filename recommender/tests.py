from django.test import TestCase
from .forms import RecommendForm
from .services import recommend
from catalog.models import Category, Product, ProductFeature, ProductVariant


class RecommenderTests(TestCase):
    def setUp(self):
        cat = Category.objects.create(name='Vợt', slug='racket', sport_name='Cầu lông')
        for name, slug, price, levels, purpose in [
            ('A', 'a', 750000, ['beginner'], ['practice']),
            ('B', 'b', 600000, ['beginner'], ['attack']),
            ('C', 'c', 850000, ['beginner'], ['practice']),
            ('D', 'd', 700000, ['advanced'], ['practice']),
        ]:
            p = Product.objects.create(category=cat, name=name, slug=slug)
            ProductFeature.objects.create(product=p, racket_levels=levels, racket_purposes=purpose)
            ProductVariant.objects.create(product=p, sku='R-' + slug, price=price, stock=3)

    def test_scores_filter_budget_and_order(self):
        needs = {'kind': 'racket', 'budget': 800000, 'level': 'beginner', 'purpose': 'practice'}
        items = recommend(needs)
        self.assertEqual([item.product.slug for item in items], ['a', 'b', 'd'])
        self.assertEqual([item.score for item in items], [100, 50, 50])
        self.assertTrue(all(item.variant.price <= 800000 for item in items))

    def test_without_preferences_sorted_price_no_score(self):
        items = recommend({'kind': 'racket', 'budget': 800000, 'level': '', 'purpose': ''})
        self.assertEqual([item.product.slug for item in items], ['b', 'd', 'a'])
        self.assertTrue(all(item.score is None for item in items))

    def test_shoe_requires_size_surface(self):
        form = RecommendForm(data={'kind': 'shoes', 'budget': 800000})
        self.assertFalse(form.is_valid())
        self.assertIn('size', form.errors)
        self.assertIn('surface', form.errors)

    def test_shoes_same_sku_must_match_size_and_surface(self):
        cat = Category.objects.create(name='Giày', slug='shoes', sport_name='Bóng đá')
        p = Product.objects.create(category=cat, name='Giày TF', slug='giay-tf')
        ProductFeature.objects.create(product=p, shoe_collar='low', shoe_material='synthetic')
        ProductVariant.objects.create(product=p, sku='TF41', price=500000, stock=4, size='41', surface='TF')
        ProductVariant.objects.create(product=p, sku='TF42', price=700000, stock=0, size='42', surface='TF')
        needs = {'kind': 'shoes', 'budget': 800000, 'size': '42', 'surface': 'TF', 'collar': 'low', 'material': 'synthetic'}
        self.assertEqual(recommend(needs), [])


class NewShoeCategoriesTests(TestCase):
    def test_four_choices_appear_in_form(self):
        choices = dict(RecommendForm().fields['kind'].choices)
        self.assertEqual(choices['volleyball-shoes'], 'Giày bóng chuyền')
        self.assertEqual(choices['badminton-shoes'], 'Giày cầu lông')
        self.assertIn('racket', choices)
        self.assertIn('shoes', choices)

    def test_new_shoes_require_size_and_surface(self):
        for kind in ('volleyball-shoes', 'badminton-shoes'):
            with self.subTest(kind=kind):
                form = RecommendForm(data={'kind': kind, 'budget': 800000})
                self.assertFalse(form.is_valid())
                self.assertIn('size', form.errors)
                self.assertIn('surface', form.errors)

    def test_recommender_filters_each_new_shoe_category(self):
        for kind in ('volleyball-shoes', 'badminton-shoes'):
            category = Category.objects.create(name=kind, slug=kind, sport_name='Trong nhà')
            product = Product.objects.create(category=category, name='Demo ' + kind, slug='demo-' + kind)
            ProductFeature.objects.create(product=product)
            ProductVariant.objects.create(
                product=product, sku='DEMO-' + kind, size='42', surface='IC', price=600000, stock=3
            )
            ProductVariant.objects.create(
                product=product, sku='DEMO-41-' + kind, size='41', surface='IC', price=500000, stock=3
            )
        for kind in ('volleyball-shoes', 'badminton-shoes'):
            with self.subTest(kind=kind):
                needs = {'kind': kind, 'budget': 800000, 'size': '42', 'surface': 'IC', 'collar': '', 'material': ''}
                items = recommend(needs)
                self.assertEqual(len(items), 1)
                self.assertEqual(items[0].product.category.slug, kind)
                self.assertEqual(items[0].variant.size, '42')
                self.assertEqual(items[0].variant.surface, 'IC')
                self.assertIsNone(items[0].score)
                self.assertEqual(recommend({**needs, 'budget': 100000}), [])
                self.assertEqual(recommend({**needs, 'size': '43'}), [])
