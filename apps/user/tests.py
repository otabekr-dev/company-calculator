from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.user.models import SupplierProfile

User = get_user_model()


class AuthenticationTestCase(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            phone='+998901111111', password='Market-Test-2026'
        )

        self.register_data = {
            'phone': '+998931112233',
            'password': 'Market-Test-2026',
            'business_name': 'Rey Market',
            'contact_phone': '+998901234567',
        }

        self.login_data = {'phone': '+998901111111', 'password': 'Market-Test-2026'}

    def test_register(self):
        response = self.client.post(reverse('register'), data=self.register_data, format='json')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertNotIn('password', response.data)
        self.assertTrue(SupplierProfile.objects.filter(business_name='Rey Market').exists())

    def test_cannot_approve_yourself(self):
        self.register_data['is_approved'] = True
        self.client.post(reverse('register'), data=self.register_data, format='json')

        self.assertTrue(
            User.objects.filter(phone='+998931112233', is_approved=False).exists()
        )

    def test_register_with_wrong_phone(self):
        self.register_data['phone'] = '123'
        response = self.client.post(reverse('register'), data=self.register_data, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_register_with_weak_password(self):
        self.register_data['password'] = '123'
        response = self.client.post(reverse('register'), data=self.register_data, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_register_without_business_name(self):
        self.register_data['business_name'] = ''
        response = self.client.post(reverse('register'), data=self.register_data, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_register_with_used_phone(self):
        self.register_data['phone'] = '+998901111111'
        response = self.client.post(reverse('register'), data=self.register_data, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_login_with_correct_credentials(self):
        response = self.client.post(reverse('token'), data=self.login_data, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)

    def test_login_with_wrong_credentials(self):
        self.login_data['password'] = '2132135654'
        response = self.client.post(reverse('token'), data=self.login_data, format='json')

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertNotIn('access', response.data)

    def test_refresh_token(self):
        tokens = self.client.post(reverse('token'), data=self.login_data, format='json')
        data = {'refresh': tokens.data['refresh']}
        response = self.client.post(reverse('token-refresh'), data=data, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)

    def test_wrong_refresh_token(self):
        data = {'refresh': 'bad'}
        response = self.client.post(reverse('token-refresh'), data=data, format='json')

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_profile_without_token(self):
        response = self.client.get(reverse('profile'), format='json')

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_get_profile_with_token(self):
        tokens = self.client.post(reverse('token'), data=self.login_data, format='json')
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens.data['access']}")
        response = self.client.get(reverse('profile'), format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(SupplierProfile.objects.filter(user=self.user).exists())

    def test_update_profile(self):
        self.client.force_authenticate(user=self.user)
        data = {'address': 'Yunusobod'}
        response = self.client.patch(reverse('profile'), data=data, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(SupplierProfile.objects.filter(address='Yunusobod').exists())