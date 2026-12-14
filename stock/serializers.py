from decimal import Decimal

from django.db import transaction
from django.db.models import Sum
from django.db.models.functions import Coalesce
from django.utils import timezone
from rest_framework import serializers

from medicines.models import Batch
from .models import StockIn, StockOut


class StockInSerializer(serializers.ModelSerializer):
    class Meta:
        model = StockIn
        fields = ('id', 'partiya', 'miqdor', 'sana', 'hujjat_raqami', 'izoh', 'kim', 'created_at')
        read_only_fields = ('kim',)

    def create(self, validated_data):
        validated_data['kim'] = self.context['request'].user
        return super().create(validated_data)


class StockOutSerializer(serializers.ModelSerializer):
    class Meta:
        model = StockOut
        fields = ('id', 'partiya', 'miqdor', 'sabab', 'narx', 'sana', 'izoh', 'kim', 'manba', 'created_at')
        read_only_fields = ('narx', 'kim', 'manba')

    def validate(self, data):
        sabab = data.get('sabab')
        izoh = data.get('izoh', '')
        partiya = data.get('partiya')

        if sabab == 'yaroqsiz' and not izoh:
            raise serializers.ValidationError({'detail': "Sabab yaroqsiz bo'lsa izoh majburiy."})

        today = timezone.localdate()
        if sabab == 'sotuv' and partiya.yaroqlilik_sanasi < today:
            raise serializers.ValidationError(
                {'detail': "Yaroqlilik muddati o'tgan partiyadan sotuv qilib bo'lmaydi."}
            )
        return data

    def create(self, validated_data):
        request = self.context['request']
        partiya_id = validated_data['partiya'].id
        miqdor = validated_data['miqdor']

        with transaction.atomic():
            locked_batch = Batch.objects.select_for_update().get(pk=partiya_id)
            kirim = locked_batch.kirimlar.aggregate(total=Coalesce(Sum('miqdor'), Decimal('0')))['total']
            chiqim = locked_batch.chiqimlar.aggregate(total=Coalesce(Sum('miqdor'), Decimal('0')))['total']
            qoldiq = kirim - chiqim

            if miqdor > qoldiq:
                raise serializers.ValidationError({'detail': f"Partiyada atigi {qoldiq} dona qoldi"})

            validated_data['partiya'] = locked_batch
            validated_data['narx'] = locked_batch.sotuv_narxi
            validated_data['kim'] = request.user
            validated_data.setdefault('manba', 'api')

            instance = StockOut.objects.create(**validated_data)
        return instance