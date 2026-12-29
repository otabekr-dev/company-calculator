from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.products.models import Batch, Product, SoldRecord

User = get_user_model()


class ReportTestCase(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(phone='+998901111111', password='userpassword')
        self.other = User.objects.create_user(phone='+998902222222', password='otherpassword')
        self.product = Product.objects.create(owner=self.user, name='Shampoo')
        batch = Batch.objects.create(
            product=self.product, quantity=20, cost_price=100, percent=15
        )
        SoldRecord.objects.create(batch=batch, quantity=12)
        SoldRecord.objects.create(batch=batch, quantity=1, kind='damaged')
        self.client.force_authenticate(user=self.user)

    def check_totals(self, period):
        data = {'period': period, 'products': [self.product.pk]}
        response = self.client.get(reverse('sales-report'), data=data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['total']['revenue'], 1380)
        self.assertEqual(response.data['total']['profit'], 180)
        self.assertEqual(response.data['total']['loss'], 100)

    def test_week_report(self):
        self.check_totals('week')

    def test_month_report(self):
        self.check_totals('month')

    def test_year_report(self):
        self.check_totals('year')

    def test_past_month_is_empty(self):
        data = {'period': 'month', 'date': '2020-01-15'}
        response = self.client.get(reverse('sales-report'), data=data)

        self.assertEqual(response.data['total']['revenue'], 0)

    def test_report_without_period(self):
        response = self.client.get(reverse('sales-report'))

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_stock_report(self):
        response = self.client.get(reverse('stock-report'))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data[0]['gone'], 13)
        self.assertEqual(response.data[0]['available'], 7)

    def test_other_user_report(self):
        self.client.force_authenticate(user=self.other)
        data = {'period': 'month', 'products': [self.product.pk]}
        sales_response = self.client.get(reverse('sales-report'), data=data)
        stock_response = self.client.get(reverse('stock-report'))

        self.assertEqual(sales_response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(stock_response.data, [])

    def test_reports_without_token(self):
        self.client.force_authenticate(user=None)
        sales_response = self.client.get(reverse('sales-report'))
        stock_response = self.client.get(reverse('stock-report'))

        self.assertEqual(sales_response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(stock_response.status_code, status.HTTP_401_UNAUTHORIZED)