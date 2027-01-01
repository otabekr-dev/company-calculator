from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.products.models import Batch, Product, SoldRecord
from apps.user.models import SupplierProfile

from .models import Order, TelegramLink
from .services import mark_notified, pending_notifications

User = get_user_model()


class OrderTestCase(APITestCase):

    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(phone='+998901111111', password='userpassword', is_approved=True)
        self.other = User.objects.create_user(phone='+998902222222', password='otherpassword')
        SupplierProfile.objects.create(user=self.user, business_name='Market', contact_phone='+998901111111')
        self.product = Product.objects.create(owner=self.user, name='Shampoo', is_published=True)
        Batch.objects.create(product=self.product, quantity=20, cost_price=100, percent=15)
        self.data = {
            'product': self.product.pk,
            'quantity': '2',
            'customer_name': 'Ali',
            'customer_phone': '+998903333333',
        }

    def make_order(self):
        return self.client.post(reverse('order-create'), data=self.data, format='json')

    def act(self, user, action):
        self.client.force_authenticate(user=user)
        url = reverse('order-action', args=[Order.objects.get().pk, action])
        return self.client.post(url)

    def test_create_order(self):
        response = self.make_order()

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertFalse(SoldRecord.objects.exists())

    def test_too_many(self):
        self.data['quantity'] = '21'

        self.assertEqual(self.make_order().status_code, status.HTTP_400_BAD_REQUEST)

    def test_unpublished_product(self):
        self.product.is_published = False
        self.product.save()

        self.assertEqual(self.make_order().status_code, status.HTTP_400_BAD_REQUEST)

    def test_contacts_required(self):
        del self.data['customer_phone']

        self.assertEqual(self.make_order().status_code, status.HTTP_400_BAD_REQUEST)

    def test_worker_sends_once_per_status(self):
        TelegramLink.objects.create(user=self.user, chat_id=1)
        self.make_order()
        order, chat_id = pending_notifications()[0]
        mark_notified(order.pk, order.status)

        self.assertEqual(pending_notifications(), [])
        self.act(self.user, 'accept')
        self.assertEqual(len(pending_notifications()), 1)

    def test_accept_reserves_stock(self):
        self.data['quantity'] = '15'
        self.make_order()
        self.make_order()
        first, second = Order.objects.order_by('id')
        self.client.force_authenticate(user=self.user)
        first_response = self.client.post(reverse('order-action', args=[first.pk, 'accept']))
        second_response = self.client.post(reverse('order-action', args=[second.pk, 'accept']))

        self.assertEqual(first_response.status_code, status.HTTP_200_OK)
        self.assertEqual(second_response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_confirm_marks_sold_once(self):
        self.make_order()
        self.act(self.user, 'accept')
        self.client.force_authenticate(user=self.user)

        self.assertEqual(self.act(self.user, 'confirm').status_code, status.HTTP_200_OK)
        self.assertEqual(self.act(self.user, 'confirm').status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(SoldRecord.objects.count(), 1)

    def test_other_user_cannot_confirm(self):
        self.make_order()

        self.assertEqual(self.act(self.other, 'accept').status_code, status.HTTP_404_NOT_FOUND)
