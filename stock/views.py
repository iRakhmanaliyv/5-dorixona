from datetime import timedelta
from decimal import Decimal

from django.db.models import Sum, F
from django.db.models.functions import Coalesce
from django.utils import timezone
from rest_framework import viewsets
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAdmin
from medicines.models import Batch, Medicine
from .models import StockIn, StockOut
from .serializers import StockInSerializer, StockOutSerializer


def annotate_batch_qoldiq(queryset):
    return queryset.annotate(
        kirim_sum=Coalesce(Sum('kirimlar__miqdor', distinct=True), Decimal('0')),
        chiqim_sum=Coalesce(Sum('chiqimlar__miqdor', distinct=True), Decimal('0')),
    ).annotate(qoldiq=F('kirim_sum') - F('chiqim_sum'))


def annotate_medicine_qoldiq(queryset):
    return queryset.annotate(
        kirim_sum=Coalesce(Sum('partiyalar__kirimlar__miqdor', distinct=True), Decimal('0')),
        chiqim_sum=Coalesce(Sum('partiyalar__chiqimlar__miqdor', distinct=True), Decimal('0')),
    ).annotate(qoldiq=F('kirim_sum') - F('chiqim_sum'))


def paginate_list(request, data):
    paginator = PageNumberPagination()
    paginator.page_size = 20
    page = paginator.paginate_queryset(data, request)
    return paginator.get_paginated_response(page)


class StockInViewSet(viewsets.ModelViewSet):
    serializer_class = StockInSerializer
    permission_classes = [IsAdmin]
    http_method_names = ['get', 'post']

    def get_queryset(self):
        qs = StockIn.objects.all().select_related('partiya', 'partiya__dori', 'kim')
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        medicine = self.request.query_params.get('medicine')
        if date_from:
            qs = qs.filter(sana__gte=date_from)
        if date_to:
            qs = qs.filter(sana__lte=date_to)
        if medicine:
            qs = qs.filter(partiya__dori_id=medicine)
        return qs

    def get_serializer_context(self):
        return {'request': self.request}


class StockOutViewSet(viewsets.ModelViewSet):
    serializer_class = StockOutSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'post']

    def get_queryset(self):
        qs = StockOut.objects.all().select_related('partiya', 'partiya__dori', 'kim')
        reason = self.request.query_params.get('reason')
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        user = self.request.query_params.get('user')
        if reason:
            qs = qs.filter(sabab=reason)
        if date_from:
            qs = qs.filter(sana__gte=date_from)
        if date_to:
            qs = qs.filter(sana__lte=date_to)
        if user:
            qs = qs.filter(kim_id=user)
        return qs

    def get_serializer_context(self):
        return {'request': self.request}


class StockSummaryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        medicines = annotate_medicine_qoldiq(Medicine.objects.all())
        data = [
            {'id': m.id, 'name': m.name, 'barcode': m.barcode, 'unit': m.unit, 'qoldiq': m.qoldiq}
            for m in medicines
        ]
        return paginate_list(request, data)


class StockBatchesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = annotate_batch_qoldiq(Batch.objects.all().select_related('dori', 'yetkazuvchi'))
        if request.query_params.get('only_positive') == 'true':
            qs = qs.filter(qoldiq__gt=0)
        data = [
            {
                'id': b.id, 'dori': b.dori.name, 'partiya_raqami': b.partiya_raqami,
                'yaroqlilik_sanasi': b.yaroqlilik_sanasi, 'sotuv_narxi': b.sotuv_narxi, 'qoldiq': b.qoldiq,
            }
            for b in qs
        ]
        return paginate_list(request, data)


class ExpiringBatchesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        days = int(request.query_params.get('days', 30))
        today = timezone.localdate()
        chegara = today + timedelta(days=days)

        qs = annotate_batch_qoldiq(
            Batch.objects.filter(yaroqlilik_sanasi__gte=today, yaroqlilik_sanasi__lte=chegara).select_related('dori')
        ).filter(qoldiq__gt=0).order_by('yaroqlilik_sanasi')

        data = [
            {
                'id': b.id, 'dori': b.dori.name, 'partiya_raqami': b.partiya_raqami,
                'yaroqlilik_sanasi': b.yaroqlilik_sanasi, 'qoldiq': b.qoldiq,
                'qolgan_kun': (b.yaroqlilik_sanasi - today).days,
            }
            for b in qs
        ]
        return paginate_list(request, data)


class ExpiredBatchesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        today = timezone.localdate()
        qs = annotate_batch_qoldiq(
            Batch.objects.filter(yaroqlilik_sanasi__lt=today).select_related('dori')
        ).filter(qoldiq__gt=0).order_by('yaroqlilik_sanasi')

        data = [
            {'id': b.id, 'dori': b.dori.name, 'partiya_raqami': b.partiya_raqami,
             'yaroqlilik_sanasi': b.yaroqlilik_sanasi, 'qoldiq': b.qoldiq}
            for b in qs
        ]
        return paginate_list(request, data)


class LowStockView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        medicines = annotate_medicine_qoldiq(
            Medicine.objects.all()
        ).filter(qoldiq__lt=F('min_qoldiq'))

        data = [
            {'id': m.id, 'name': m.name, 'min_qoldiq': m.min_qoldiq, 'qoldiq': m.qoldiq}
            for m in medicines
        ]
        return paginate_list(request, data)


class MovementsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        kirimlar = StockIn.objects.select_related('partiya__dori', 'kim')
        chiqimlar = StockOut.objects.select_related('partiya__dori', 'kim')

        medicine = request.query_params.get('medicine')
        if medicine:
            kirimlar = kirimlar.filter(partiya__dori_id=medicine)
            chiqimlar = chiqimlar.filter(partiya__dori_id=medicine)

        kirimlar = kirimlar.values(
            'sana', 'miqdor', 'partiya__partiya_raqami', 'partiya__dori__name', 'kim__username'
        )
        chiqimlar = chiqimlar.values(
            'sana', 'miqdor', 'partiya__partiya_raqami', 'partiya__dori__name', 'kim__username', 'sabab'
        )

        movements = []
        for k in kirimlar:
            movements.append({
                'turi': 'kirim', 'sana': k['sana'], 'dori': k['partiya__dori__name'],
                'partiya_raqami': k['partiya__partiya_raqami'], 'miqdor': k['miqdor'], 'kim': k['kim__username'],
            })
        for c in chiqimlar:
            movements.append({
                'turi': 'chiqim', 'sana': c['sana'], 'dori': c['partiya__dori__name'],
                'partiya_raqami': c['partiya__partiya_raqami'], 'miqdor': c['miqdor'],
                'kim': c['kim__username'], 'sabab': c['sabab'],
            })

        movements.sort(key=lambda x: str(x['sana']), reverse=True)
        return paginate_list(request, movements)


class ReportsSummaryView(APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        today = timezone.localdate()
        chegara = today + timedelta(days=30)

        dorilar_soni = Medicine.objects.filter(is_active=True).count()
        batches = annotate_batch_qoldiq(Batch.objects.all())
        ombor_qiymati = sum((b.qoldiq * b.sotuv_narxi) for b in batches if b.qoldiq > 0)
        muddat_yaqinlar_soni = batches.filter(
            yaroqlilik_sanasi__gte=today, yaroqlilik_sanasi__lte=chegara, qoldiq__gt=0
        ).count()

        return Response({
            'dorilar_soni': dorilar_soni,
            'ombor_qiymati': ombor_qiymati,
            'muddat_yaqinlar_soni': muddat_yaqinlar_soni,
        })
