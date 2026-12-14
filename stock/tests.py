import datetime
from decimal import Decimal

from django.utils import timezone
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.models import User
from suppliers.models import Supplier
from medicines.models import Medicine, Batch
from .models import StockIn, StockOut


class StockOutTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='admin1', password='parol123', role='admin', full_name='Admin One'
        )
        self.pharmacist = User.objects.create_user(
            username='farmatsevt1', password='parol123', role='pharmacist', full_name='Farmatsevt One'
        )
        self.supplier = Supplier.objects.create(name='Firma1', phone='+998900000000')
        self.medicine = Medicine.objects.create(
            name='Paratsetamol 500mg', barcode='4780012345678',
            manufacturer='Zavod1', unit='dona', min_qoldiq=10
        )
        today = timezone.localdate()
        self.batch = Batch.objects.create(
            dori=self.medicine, partiya_raqami='P-001',
            yaroqlilik_sanasi=today + datetime.timedelta(days=100),
            kirim_narxi=1000, sotuv_narxi=1500,
            yetkazuvchi=self.supplier, qabul_sanasi=today
        )
        StockIn.objects.create(
            partiya=self.batch, miqdor=20, sana=today, kim=self.admin
        )

    def auth_as(self, user):
        token = RefreshToken.for_user(user)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token.access_token}')

    def test_pharmacist_can_write_stock_out(self):
        self.auth_as(self.pharmacist)
        response = self.client.post('/api/stock-out/', {
            'partiya': self.batch.id, 'miqdor': 5, 'sabab': 'sotuv',
            'sana': timezone.localdate().isoformat(), 'izoh': ''
        })
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['narx'], '1500.00')

    def test_stock_out_more_than_qoldiq_fails(self):
        self.auth_as(self.pharmacist)
        response = self.client.post('/api/stock-out/', {
            'partiya': self.batch.id, 'miqdor': 100, 'sabab': 'sotuv',
            'sana': timezone.localdate().isoformat(), 'izoh': ''
        })
        self.assertEqual(response.status_code, 400)

    def test_expired_batch_cannot_be_sold(self):
        eski_partiya = Batch.objects.create(
            dori=self.medicine, partiya_raqami='P-002',
            yaroqlilik_sanasi=timezone.localdate() - datetime.timedelta(days=1),
            kirim_narxi=1000, sotuv_narxi=1500,
            qabul_sanasi=timezone.localdate() - datetime.timedelta(days=30)
        )
        StockIn.objects.create(
            partiya=eski_partiya, miqdor=10, sana=timezone.localdate(), kim=self.admin
        )
        self.auth_as(self.pharmacist)
        response = self.client.post('/api/stock-out/', {
            'partiya': eski_partiya.id, 'miqdor': 1, 'sabab': 'sotuv',
            'sana': timezone.localdate().isoformat(), 'izoh': ''
        })
        self.assertEqual(response.status_code, 400)

    def test_expired_batch_can_be_written_off_as_yaroqsiz(self):
        eski_partiya = Batch.objects.create(
            dori=self.medicine, partiya_raqami='P-003',
            yaroqlilik_sanasi=timezone.localdate() - datetime.timedelta(days=1),
            kirim_narxi=1000, sotuv_narxi=1500,
            qabul_sanasi=timezone.localdate() - datetime.timedelta(days=30)
        )
        StockIn.objects.create(
            partiya=eski_partiya, miqdor=10, sana=timezone.localdate(), kim=self.admin
        )
        self.auth_as(self.pharmacist)
        response = self.client.post('/api/stock-out/', {
            'partiya': eski_partiya.id, 'miqdor': 1, 'sabab': 'yaroqsiz',
            'sana': timezone.localdate().isoformat(), 'izoh': 'Muddati o\'tgan'
        })
        self.assertEqual(response.status_code, 201)

    def test_pharmacist_cannot_write_stock_in(self):
        self.auth_as(self.pharmacist)
        response = self.client.post('/api/stock-in/', {
            'partiya': self.batch.id, 'miqdor': 5, 'sana': timezone.localdate().isoformat()
        })
        self.assertEqual(response.status_code, 403)

    def test_admin_can_write_stock_in(self):
        self.auth_as(self.admin)
        response = self.client.post('/api/stock-in/', {
            'partiya': self.batch.id, 'miqdor': 5, 'sana': timezone.localdate().isoformat()
        })
        self.assertEqual(response.status_code, 201)


class StockSummaryTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='admin2', password='parol123', role='admin', full_name='Admin Two'
        )
        self.medicine = Medicine.objects.create(
            name='Aspirin', barcode='4780099999999',
            manufacturer='Zavod2', unit='dona', min_qoldiq=5
        )
        self.batch = Batch.objects.create(
            dori=self.medicine, partiya_raqami='B-001',
            yaroqlilik_sanasi=timezone.localdate() + datetime.timedelta(days=10),
            kirim_narxi=500, sotuv_narxi=700, qabul_sanasi=timezone.localdate()
        )
        StockIn.objects.create(
            partiya=self.batch, miqdor=15, sana=timezone.localdate(), kim=self.admin
        )
        StockOut.objects.create(
            partiya=self.batch, miqdor=5, sabab='sotuv', narx=700,
            sana=timezone.localdate(), kim=self.admin
        )

    def auth_as(self, user):
        token = RefreshToken.for_user(user)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token.access_token}')

    def test_stock_summary_qoldiq_hisoblanadi(self):
        self.auth_as(self.admin)
        response = self.client.get('/api/stock/')
        self.assertEqual(response.status_code, 200)
        item = response.data['results'][0]
        self.assertEqual(item['qoldiq'], Decimal('10.00'))

    def test_expiring_endpoint_ishlaydi(self):
        self.auth_as(self.admin)
        response = self.client.get('/api/stock/expiring/?days=30')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data['results']), 1)

    def test_expiring_endpoint_paginatsiya_bor(self):
        self.auth_as(self.admin)
        response = self.client.get('/api/stock/expiring/?days=30')
        self.assertIn('count', response.data)
        self.assertIn('results', response.data)
