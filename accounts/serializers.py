from rest_framework import serializers

from .models import User


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'username', 'full_name', 'role', 'phone', 'telegram_id', 'notify_enabled', 'is_active')


class BotLinkSerializer(serializers.Serializer):
    code = serializers.CharField()
    telegram_id = serializers.IntegerField()