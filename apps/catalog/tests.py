from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.products.models import Batch, Product
from apps.user.models import SupplierProfile

User = get_user_model()


class CatalogTestCase(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            phone='+998901111111', password='userpassword', is_approved=True
        )
        SupplierProfile.objects.create(
            user=self.user, business_name='Market', contact_phone='+998901111111'
        )
        self.product = Product.objects.create(
            owner=self.user, name='Shampoo', is_published=True
        )
        self.url = reverse('catalog-detail', args=[self.product.pk])

    def add_batch(self):
        Batch.objects.create(product=self.product, quantity=20, cost_price=100, percent=15)

    def test_no_secret_fields(self):
        self.add_batch()
        response = self.client.get(self.url, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['price'], '115.00')
        self.assertNotIn('cost_price', response.data)
        self.assertNotIn('percent', response.data)

    def test_catalog_search(self):
        response = self.client.get(reverse('catalog-list'), data={'search': 'sham'})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)

    def test_out_of_stock(self):
        response = self.client.get(self.url, format='json')

        self.assertIsNone(response.data['price'])
        self.assertEqual(response.data['availability'], 'Нет в наличии')

    def test_unpublished_product_is_hidden(self):
        self.product.is_published = False
        self.product.save()
        response = self.client.get(self.url, format='json')

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_unapproved_supplier_is_hidden(self):
        self.user.is_approved = False
        self.user.save()
        response = self.client.get(self.url, format='json')

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)