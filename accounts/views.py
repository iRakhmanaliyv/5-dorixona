from rest_framework.generics import RetrieveAPIView
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import User
from .serializers import UserSerializer, BotLinkSerializer


class MeView(RetrieveAPIView):
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user


class BotLinkView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = BotLinkSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        code = serializer.validated_data['code']
        telegram_id = serializer.validated_data['telegram_id']

        try:
            user = User.objects.get(username=code, is_active=True)
        except User.DoesNotExist:
            return Response({'detail': "Kod noto'g'ri yoki foydalanuvchi topilmadi."}, status=400)

        if User.objects.filter(telegram_id=telegram_id).exclude(pk=user.pk).exists():
            return Response({'detail': "Bu Telegram akkaunt allaqachon boshqa xodimga bog'langan."}, status=400)

        user.telegram_id = telegram_id
        user.save()

        return Response({
            'detail': "Bot muvaffaqiyatli bog'landi.",
            'role': user.role,
            'full_name': user.full_name,
        })