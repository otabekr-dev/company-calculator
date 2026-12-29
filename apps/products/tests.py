import tempfile
from datetime import timedelta
from io import BytesIO

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image
from rest_framework import status
from rest_framework.test import APITestCase

from apps.products.models import Batch, Product, SoldRecord

User = get_user_model()


class ProductTestCase(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(phone='+998901111111', password='userpassword')
        self.other = User.objects.create_user(phone='+998902222222', password='otherpassword')
        self.product = Product.objects.create(owner=self.user, name='Shampoo')
        self.url = reverse('product-detail', args=[self.product.pk])
        self.client.force_authenticate(user=self.user)

    def add_batch(self):
        return Batch.objects.create(
            product=self.product, quantity=20, cost_price=100, percent=15
        )

    def test_create_product(self):
        data = {'name': 'Soap', 'owner': self.other.pk}
        response = self.client.post(reverse('product-list'), data=data, format='json')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(Product.objects.filter(name='Soap', owner=self.user).exists())

    def test_create_duplicate_product(self):
        data = {'name': 'shampoo'}
        response = self.client.post(reverse('product-list'), data=data, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_list_only_my_products(self):
        Product.objects.create(owner=self.other, name='Meat')
        response = self.client.get(reverse('product-list'), format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertNotIn('Meat', str(response.data))

    def test_get_product(self):
        response = self.client.get(self.url, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_update_product(self):
        response = self.client.patch(self.url, data={'name': 'Soap'}, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_change_unit_after_goods(self):
        self.add_batch()
        response = self.client.patch(self.url, data={'unit': 'kg'}, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_delete_product(self):
        response = self.client.delete(self.url)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_delete_product_with_batches(self):
        self.add_batch()
        response = self.client.delete(self.url)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_other_user_cannot_get_update_delete(self):
        self.client.force_authenticate(user=self.other)
        get_response = self.client.get(self.url, format='json')
        patch_response = self.client.patch(self.url, data={'name': 'X'}, format='json')
        delete_response = self.client.delete(self.url)

        self.assertEqual(get_response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(patch_response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(delete_response.status_code, status.HTTP_404_NOT_FOUND)

    def test_without_token(self):
        self.client.force_authenticate(user=None)
        response = self.client.get(reverse('product-list'), format='json')

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_upload_image(self):
        buffer = BytesIO()
        Image.new('RGB', (10, 10)).save(buffer, 'PNG')
        photo = SimpleUploadedFile('a.png', buffer.getvalue(), 'image/png')

        with tempfile.TemporaryDirectory() as folder:
            with override_settings(MEDIA_ROOT=folder):
                response = self.client.patch(self.url, data={'image': photo}, format='multipart')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('/media/products/', response.data['image'])

    def test_upload_fake_image(self):
        fake = SimpleUploadedFile('a.png', b'not a photo', 'image/png')
        response = self.client.patch(self.url, data={'image': fake}, format='multipart')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class BatchTestCase(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(phone='+998901111111', password='userpassword')
        self.other = User.objects.create_user(phone='+998902222222', password='otherpassword')
        self.product = Product.objects.create(owner=self.user, name='Shampoo')
        self.batch = Batch.objects.create(
            product=self.product, quantity=20, cost_price=100, percent=15
        )
        self.url = reverse('batch-detail', args=[self.batch.pk])
        self.data = {
            'product': self.product.pk,
            'quantity': '10',
            'cost_price': '100',
            'percent': '15',
        }
        self.client.force_authenticate(user=self.user)

    def test_create_batch(self):
        response = self.client.post(reverse('batch-list'), data=self.data, format='json')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['sell_price'], '115.00')

    def test_create_with_half_piece(self):
        self.data['quantity'] = '2.5'
        response = self.client.post(reverse('batch-list'), data=self.data, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_with_zero_quantity(self):
        self.data['quantity'] = '0'
        response = self.client.post(reverse('batch-list'), data=self.data, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_with_negative_cost(self):
        self.data['cost_price'] = '-1'
        response = self.client.post(reverse('batch-list'), data=self.data, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_expired_batch(self):
        self.data['expiry_date'] = '2020-01-01'
        response = self.client.post(reverse('batch-list'), data=self.data, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_list_and_get_batch(self):
        list_response = self.client.get(reverse('batch-list'), format='json')
        get_response = self.client.get(self.url, format='json')

        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        self.assertEqual(get_response.status_code, status.HTTP_200_OK)

    def test_update_batch(self):
        response = self.client.patch(self.url, data={'quantity': '25'}, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_delete_batch(self):
        response = self.client.delete(self.url)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_change_cost_after_sale(self):
        SoldRecord.objects.create(batch=self.batch, quantity=5)
        response = self.client.patch(self.url, data={'cost_price': '50'}, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_change_percent_after_sale(self):
        SoldRecord.objects.create(batch=self.batch, quantity=5)
        response = self.client.patch(self.url, data={'percent': '1'}, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_quantity_below_sold(self):
        SoldRecord.objects.create(batch=self.batch, quantity=5)
        response = self.client.patch(self.url, data={'quantity': '4'}, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_delete_batch_with_sales(self):
        SoldRecord.objects.create(batch=self.batch, quantity=5)
        response = self.client.delete(self.url)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_other_user_batch(self):
        self.client.force_authenticate(user=self.other)
        get_response = self.client.get(self.url, format='json')
        post_response = self.client.post(reverse('batch-list'), data=self.data, format='json')

        self.assertEqual(get_response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(post_response.status_code, status.HTTP_400_BAD_REQUEST)


class SoldTestCase(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(phone='+998901111111', password='userpassword')
        self.other = User.objects.create_user(phone='+998902222222', password='otherpassword')
        self.product = Product.objects.create(owner=self.user, name='Shampoo')
        self.first = Batch.objects.create(
            product=self.product, quantity=8, cost_price=100, percent=15
        )
        self.second = Batch.objects.create(
            product=self.product, quantity=20, cost_price=120, percent=15
        )
        self.data = {'product': self.product.pk, 'quantity': '10'}
        self.client.force_authenticate(user=self.user)

    def test_sell_oldest_first(self):
        response = self.client.post(reverse('mark-sold'), data=self.data, format='json')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(SoldRecord.objects.filter(batch=self.first, quantity=8).exists())
        self.assertTrue(SoldRecord.objects.filter(batch=self.second, quantity=2).exists())

    def test_sell_too_many(self):
        self.data['quantity'] = '29'
        response = self.client.post(reverse('mark-sold'), data=self.data, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(SoldRecord.objects.exists())

    def test_sell_half_piece(self):
        self.data['quantity'] = '2.5'
        response = self.client.post(reverse('mark-sold'), data=self.data, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_sell_with_future_date(self):
        self.data['sold_date'] = str(timezone.localdate() + timedelta(days=1))
        response = self.client.post(reverse('mark-sold'), data=self.data, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_expired_goods(self):
        Batch.objects.update(expiry_date=timezone.localdate() - timedelta(days=1))
        sold_response = self.client.post(reverse('mark-sold'), data=self.data, format='json')
        self.data['kind'] = 'spoiled'
        spoiled_response = self.client.post(reverse('mark-sold'), data=self.data, format='json')

        self.assertEqual(sold_response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(spoiled_response.status_code, status.HTTP_201_CREATED)

    def test_undo(self):
        sold = self.client.post(reverse('mark-sold'), data=self.data, format='json')
        url = reverse('undo', args=[sold.data['action_id']])
        response = self.client.delete(url)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(SoldRecord.objects.exists())

    def test_other_user_cannot_sell_or_undo(self):
        sold = self.client.post(reverse('mark-sold'), data=self.data, format='json')
        self.client.force_authenticate(user=self.other)
        sell_response = self.client.post(reverse('mark-sold'), data=self.data, format='json')
        undo_response = self.client.delete(reverse('undo', args=[sold.data['action_id']]))

        self.assertEqual(sell_response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(undo_response.status_code, status.HTTP_404_NOT_FOUND)