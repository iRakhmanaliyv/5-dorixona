from decimal import Decimal

from django.db.models import Sum
from django.db.models.functions import Coalesce
from rest_framework import serializers

from .models import Medicine, Batch


class BatchSerializer(serializers.ModelSerializer):
    qoldiq = serializers.SerializerMethodField()

    class Meta:
        model = Batch
        fields = ('id', 'dori', 'partiya_raqami', 'yaroqlilik_sanasi', 'kirim_narxi',
                   'sotuv_narxi', 'yetkazuvchi', 'qabul_sanasi', 'created_at', 'qoldiq')

    def get_qoldiq(self, obj):
        if hasattr(obj, 'qoldiq'):
            return obj.qoldiq
        result = Batch.objects.filter(pk=obj.pk).aggregate(
            kirim=Coalesce(Sum('kirimlar__miqdor', distinct=True), Decimal('0')),
            chiqim=Coalesce(Sum('chiqimlar__miqdor', distinct=True), Decimal('0')),
        )
        return result['kirim'] - result['chiqim']

    def validate(self, data):
        yaroqlilik = data.get('yaroqlilik_sanasi')
        qabul = data.get('qabul_sanasi')
        if yaroqlilik and qabul and yaroqlilik <= qabul:
            raise serializers.ValidationError(
                {'detail': 'Yaroqlilik sanasi qabul sanasidan katta bo\'lishi shart.'}
            )
        sotuv_narxi = data.get('sotuv_narxi')
        kirim_narxi = data.get('kirim_narxi')
        if sotuv_narxi and kirim_narxi and sotuv_narxi < kirim_narxi:
            raise serializers.ValidationError(
                {'detail': 'Sotuv narxi kirim narxidan kichik bo\'lishi mumkin emas.'}
            )
        return data


class MedicineSerializer(serializers.ModelSerializer):
    partiyalar = BatchSerializer(many=True, read_only=True)
    umumiy_qoldiq = serializers.SerializerMethodField()

    class Meta:
        model = Medicine
        fields = ('id', 'name', 'barcode', 'manufacturer', 'unit', 'min_qoldiq',
                   'retsept_kerak', 'is_active', 'created_at', 'partiyalar', 'umumiy_qoldiq')

    def get_umumiy_qoldiq(self, obj):
        if hasattr(obj, 'umumiy_qoldiq'):
            return obj.umumiy_qoldiq
        result = Medicine.objects.filter(pk=obj.pk).aggregate(
            kirim=Coalesce(Sum('partiyalar__kirimlar__miqdor', distinct=True), Decimal('0')),
            chiqim=Coalesce(Sum('partiyalar__chiqimlar__miqdor', distinct=True), Decimal('0')),
        )
        return result['kirim'] - result['chiqim']
