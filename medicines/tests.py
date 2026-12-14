import datetime
from decimal import Decimal

from django.utils import timezone
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.models import User
from suppliers.models import Supplier
from .models import Medicine, Batch
from stock.models import StockIn, StockOut


class MedicineDeleteTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='admin1', password='parol123', role='admin', full_name='Admin One'
        )
        self.medicine = Medicine.objects.create(
            name='Aspirin', barcode='4780011112222',
            manufacturer='Zavod1', unit='dona'
        )
        token = RefreshToken.for_user(self.admin)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token.access_token}')

    def test_delete_medicine_without_batches_works(self):
        response = self.client.delete(f'/api/medicines/{self.medicine.id}/')
        self.assertEqual(response.status_code, 204)

    def test_delete_medicine_with_batches_returns_400(self):
        Batch.objects.create(
            dori=self.medicine, partiya_raqami='P-001',
            yaroqlilik_sanasi=timezone.localdate() + datetime.timedelta(days=50),
            kirim_narxi=1000, sotuv_narxi=1500, qabul_sanasi=timezone.localdate()
        )
        response = self.client.delete(f'/api/medicines/{self.medicine.id}/')
        self.assertEqual(response.status_code, 400)


class BatchQoldiqTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='admin2', password='parol123', role='admin', full_name='Admin Two'
        )
        self.medicine = Medicine.objects.create(
            name='Paratsetamol', barcode='4780033334444',
            manufacturer='Zavod2', unit='dona'
        )
        self.batch1 = Batch.objects.create(
            dori=self.medicine, partiya_raqami='P-001',
            yaroqlilik_sanasi=timezone.localdate() + datetime.timedelta(days=50),
            kirim_narxi=1000, sotuv_narxi=1500, qabul_sanasi=timezone.localdate()
        )
        self.batch2 = Batch.objects.create(
            dori=self.medicine, partiya_raqami='P-002',
            yaroqlilik_sanasi=timezone.localdate() + datetime.timedelta(days=80),
            kirim_narxi=1000, sotuv_narxi=1500, qabul_sanasi=timezone.localdate()
        )
        StockIn.objects.create(partiya=self.batch1, miqdor=10, sana=timezone.localdate(), kim=self.admin)
        StockIn.objects.create(partiya=self.batch2, miqdor=20, sana=timezone.localdate(), kim=self.admin)
        StockOut.objects.create(
            partiya=self.batch1, miqdor=4, sabab='sotuv', narx=1500,
            sana=timezone.localdate(), kim=self.admin
        )
        token = RefreshToken.for_user(self.admin)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token.access_token}')

    def test_umumiy_qoldiq_togri_hisoblanadi(self):
        response = self.client.get(f'/api/medicines/{self.medicine.id}/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['umumiy_qoldiq'], Decimal('26.00'))

    def test_har_bir_partiya_qoldigi_togri(self):
        response = self.client.get(f'/api/medicines/{self.medicine.id}/')
        partiyalar = {b['partiya_raqami']: b['qoldiq'] for b in response.data['partiyalar']}
        self.assertEqual(partiyalar['P-001'], Decimal('6.00'))
        self.assertEqual(partiyalar['P-002'], Decimal('20.00'))

    def test_barcode_endpoint_topadi(self):
        response = self.client.get(f'/api/medicines/barcode/{self.medicine.barcode}/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['umumiy_qoldiq'], Decimal('26.00'))

    def test_barcode_endpoint_topmasa_404(self):
        response = self.client.get('/api/medicines/barcode/000000000000/')
        self.assertEqual(response.status_code, 404)

    def test_batches_medicine_filter_ishlaydi(self):
        boshqa_dori = Medicine.objects.create(
            name='Vitamin C', barcode='4780055556666',
            manufacturer='Zavod3', unit='dona'
        )
        Batch.objects.create(
            dori=boshqa_dori, partiya_raqami='V-001',
            yaroqlilik_sanasi=timezone.localdate() + datetime.timedelta(days=50),
            kirim_narxi=1000, sotuv_narxi=1500, qabul_sanasi=timezone.localdate()
        )
        response = self.client.get(f'/api/batches/?medicine={self.medicine.id}')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['count'], 2)

    def test_batches_expiring_in_filter_ishlaydi(self):
        response = self.client.get('/api/batches/?expiring_in=60')
        self.assertEqual(response.status_code, 200)
        raqamlar = [b['partiya_raqami'] for b in response.data['results']]
        self.assertIn('P-001', raqamlar)
        self.assertNotIn('P-002', raqamlar)
