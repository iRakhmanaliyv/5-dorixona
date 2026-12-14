from datetime import timedelta
from decimal import Decimal

import django_filters
from django.db.models import ProtectedError, Sum, F, Prefetch
from django.db.models.functions import Coalesce
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.filters import SearchFilter, OrderingFilter
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.permissions import IsAdmin
from .models import Medicine, Batch
from .serializers import MedicineSerializer, BatchSerializer


def annotate_batch_qoldiq(queryset):
    return queryset.annotate(
        kirim_sum=Coalesce(Sum('kirimlar__miqdor', distinct=True), Decimal('0')),
        chiqim_sum=Coalesce(Sum('chiqimlar__miqdor', distinct=True), Decimal('0')),
    ).annotate(qoldiq=F('kirim_sum') - F('chiqim_sum'))


def annotate_medicine_qoldiq(queryset):
    return queryset.annotate(
        kirim_sum=Coalesce(Sum('partiyalar__kirimlar__miqdor', distinct=True), Decimal('0')),
        chiqim_sum=Coalesce(Sum('partiyalar__chiqimlar__miqdor', distinct=True), Decimal('0')),
    ).annotate(umumiy_qoldiq=F('kirim_sum') - F('chiqim_sum'))


class BatchFilter(django_filters.FilterSet):
    medicine = django_filters.NumberFilter(field_name='dori_id')
    supplier = django_filters.NumberFilter(field_name='yetkazuvchi_id')
    expiring_in = django_filters.NumberFilter(method='filter_expiring_in')

    class Meta:
        model = Batch
        fields = ['medicine', 'supplier', 'expiring_in']

    def filter_expiring_in(self, queryset, name, value):
        today = timezone.localdate()
        chegara = today + timedelta(days=int(value))
        return queryset.filter(yaroqlilik_sanasi__gte=today, yaroqlilik_sanasi__lte=chegara)


class MedicineViewSet(viewsets.ModelViewSet):
    queryset = Medicine.objects.all()
    serializer_class = MedicineSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['name', 'barcode']
    filterset_fields = ['manufacturer', 'is_active']

    def get_queryset(self):
        partiyalar_qs = annotate_batch_qoldiq(Batch.objects.select_related('yetkazuvchi'))
        return annotate_medicine_qoldiq(
            Medicine.objects.all()
        ).prefetch_related(Prefetch('partiyalar', queryset=partiyalar_qs))

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsAdmin()]
        return [IsAuthenticated()]

    def destroy(self, request, *args, **kwargs):
        medicine = self.get_object()
        try:
            medicine.delete()
        except ProtectedError:
            return Response(
                {'detail': "Bu dorida partiyalar bor, avval ularni o'chiring yoki is_active=False qiling."},
                status=status.HTTP_400_BAD_REQUEST
            )
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=False, methods=['get'], url_path='barcode/(?P<barcode>[^/.]+)')
    def by_barcode(self, request, barcode=None):
        try:
            medicine = self.get_queryset().get(barcode=barcode)
        except Medicine.DoesNotExist:
            return Response({'detail': 'Bunday shtrix kod bazada yo\'q.'}, status=404)
        serializer = self.get_serializer(medicine)
        return Response(serializer.data)


class BatchViewSet(viewsets.ModelViewSet):
    queryset = Batch.objects.all()
    serializer_class = BatchSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_class = BatchFilter
    ordering_fields = ['yaroqlilik_sanasi']

    def get_queryset(self):
        return annotate_batch_qoldiq(Batch.objects.all().select_related('dori', 'yetkazuvchi'))

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsAdmin()]
        return [IsAuthenticated()]

    def destroy(self, request, *args, **kwargs):
        batch = self.get_object()
        try:
            batch.delete()
        except ProtectedError:
            return Response(
                {'detail': "Bu partiyada kirim/chiqim yozuvlari bor, o'chirib bo'lmaydi."},
                status=status.HTTP_400_BAD_REQUEST
            )
        return Response(status=status.HTTP_204_NO_CONTENT)
