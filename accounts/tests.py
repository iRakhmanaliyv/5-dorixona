from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from .models import User


class AuthTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='admin1', password='parol123', role='admin', full_name='Admin One'
        )
        self.pharmacist = User.objects.create_user(
            username='farmatsevt1', password='parol123', role='pharmacist', full_name='Farmatsevt One'
        )

    def test_login_togri_parol_bilan(self):
        response = self.client.post('/api/auth/login/', {
            'username': 'admin1', 'password': 'parol123'
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn('access', response.data)

    def test_login_notogri_parol_bilan(self):
        response = self.client.post('/api/auth/login/', {
            'username': 'admin1', 'password': 'notogri'
        })
        self.assertEqual(response.status_code, 401)

    def test_me_endpoint_rolni_qaytaradi(self):
        token = RefreshToken.for_user(self.pharmacist)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token.access_token}')
        response = self.client.get('/api/auth/me/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['role'], 'pharmacist')

    def test_me_endpoint_tokensiz_ishlamaydi(self):
        response = self.client.get('/api/auth/me/')
        self.assertEqual(response.status_code, 401)


class BotLinkTests(APITestCase):
    def setUp(self):
        self.pharmacist = User.objects.create_user(
            username='farmatsevt2', password='parol123', role='pharmacist', full_name='Farmatsevt Two'
        )

    def test_togri_kod_bilan_boglanadi(self):
        response = self.client.post('/api/bot/link/', {
            'code': 'farmatsevt2', 'telegram_id': 111222333
        })
        self.assertEqual(response.status_code, 200)
        self.pharmacist.refresh_from_db()
        self.assertEqual(self.pharmacist.telegram_id, 111222333)

    def test_notogri_kod_bilan_boglanmaydi(self):
        response = self.client.post('/api/bot/link/', {
            'code': 'yoq_bunday_kod', 'telegram_id': 111222333
        })
        self.assertEqual(response.status_code, 400)

    def test_band_telegram_id_bilan_boglanmaydi(self):
        boshqa_user = User.objects.create_user(
            username='farmatsevt3', password='parol123', role='pharmacist', full_name='Farmatsevt Three',
            telegram_id=999888777
        )
        response = self.client.post('/api/bot/link/', {
            'code': 'farmatsevt2', 'telegram_id': 999888777
        })
        self.assertEqual(response.status_code, 400)
