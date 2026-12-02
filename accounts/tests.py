from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse


class RegisterTests(TestCase):
    def test_customer_register(self):
        response = self.client.post(reverse('accounts:register'), {
            'username': 'customer', 'first_name': 'Khách A', 'email': 'a@example.test',
            'password1': 'TestPassword#Strong6281', 'password2': 'TestPassword#Strong6281',
        })
        self.assertRedirects(response, reverse('catalog:home'))
        self.assertTrue(User.objects.filter(username='customer', is_staff=False).exists())
