from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.models import User
from .models import Supplier


class SupplierTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='admin1', password='parol123', role='admin', full_name='Admin One'
        )
        self.pharmacist = User.objects.create_user(
            username='farmatsevt1', password='parol123', role='pharmacist', full_name='Farmatsevt One'
        )
        Supplier.objects.create(name='Firma1', phone='+998900000000')

    def auth_as(self, user):
        token = RefreshToken.for_user(user)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token.access_token}')

    def test_hammasi_royxatni_korishi_mumkin(self):
        self.auth_as(self.pharmacist)
        response = self.client.get('/api/suppliers/')
        self.assertEqual(response.status_code, 200)

    def test_faqat_admin_qosha_oladi(self):
        self.auth_as(self.pharmacist)
        response = self.client.post('/api/suppliers/', {'name': 'Firma2', 'phone': '+998901111111'})
        self.assertEqual(response.status_code, 403)

    def test_admin_qosha_oladi(self):
        self.auth_as(self.admin)
        response = self.client.post('/api/suppliers/', {'name': 'Firma2', 'phone': '+998901111111'})
        self.assertEqual(response.status_code, 201)
