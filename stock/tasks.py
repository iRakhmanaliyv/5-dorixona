from datetime import timedelta
from decimal import Decimal

import requests
from celery import shared_task
from decouple import config
from django.db.models import Sum, F
from django.db.models.functions import Coalesce
from django.utils import timezone

from accounts.models import User
from medicines.models import Batch, Medicine
from .models import ReminderLog


def send_telegram_message(chat_id, text, reply_markup=None):
    token = config('TELEGRAM_BOT_TOKEN', default='')
    url = f'https://api.telegram.org/bot{token}/sendMessage'
    payload = {'chat_id': chat_id, 'text': text}
    if reply_markup:
        payload['reply_markup'] = reply_markup
    response = requests.post(url, json=payload, timeout=10)
    response.raise_for_status()
    return response


def get_expiring_batches():
    today = timezone.localdate()
    chegara = today + timedelta(days=30)
    return Batch.objects.filter(
        yaroqlilik_sanasi__range=(today, chegara)
    ).annotate(
        kirim_sum=Coalesce(Sum('kirimlar__miqdor', distinct=True), Decimal('0')),
        chiqim_sum=Coalesce(Sum('chiqimlar__miqdor', distinct=True), Decimal('0')),
    ).annotate(qoldiq=F('kirim_sum') - F('chiqim_sum')).filter(qoldiq__gt=0).select_related('dori')


def get_low_stock_medicines():
    return Medicine.objects.filter(is_active=True).annotate(
        kirim_sum=Coalesce(Sum('partiyalar__kirimlar__miqdor', distinct=True), Decimal('0')),
        chiqim_sum=Coalesce(Sum('partiyalar__chiqimlar__miqdor', distinct=True), Decimal('0')),
    ).annotate(qoldiq=F('kirim_sum') - F('chiqim_sum')).filter(qoldiq__lt=F('min_qoldiq'))


@shared_task(bind=True, max_retries=3, default_retry_delay=300,
             autoretry_for=(requests.RequestException,), retry_backoff=True)
def ertalabki_hisobot(self):
    today = timezone.localdate()
    batches = list(get_expiring_batches())
    medicines = list(get_low_stock_medicines())

    if not batches and not medicines:
        return

    adminlar = User.objects.filter(role='admin', telegram_id__isnull=False, notify_enabled=True)

    for admin_user in adminlar:
        yangi_batches = []
        for batch in batches:
            already_sent = ReminderLog.objects.filter(
                partiya=batch, turi='muddat', sana=today,
                chat_id=admin_user.telegram_id, holat='yuborildi'
            ).exists()
            if not already_sent:
                yangi_batches.append(batch)

        yangi_medicines = []
        for medicine in medicines:
            birinchi_partiya = medicine.partiyalar.order_by('yaroqlilik_sanasi').first()
            if not birinchi_partiya:
                continue
            already_sent = ReminderLog.objects.filter(
                partiya=birinchi_partiya, turi='min_qoldiq', sana=today,
                chat_id=admin_user.telegram_id, holat='yuborildi'
            ).exists()
            if not already_sent:
                yangi_medicines.append((medicine, birinchi_partiya))

        if not yangi_batches and not yangi_medicines:
            continue

        text = f"Ertalabki hisobot — {today.strftime('%d.%m.%Y')}\n\n"

        if yangi_batches:
            text += "Muddati tugayotgan partiyalar:\n"
            for batch in yangi_batches:
                qolgan_kun = (batch.yaroqlilik_sanasi - today).days
                text += (
                    f"{batch.dori.name} | {batch.partiya_raqami} | "
                    f"qoldiq: {batch.qoldiq} | {qolgan_kun} kun qoldi\n"
                )
            text += "\n"

        if yangi_medicines:
            text += "Minimal qoldiqdan past dorilar:\n"
            for medicine, _ in yangi_medicines:
                text += f"{medicine.name} | qoldiq: {medicine.qoldiq} | chegara: {medicine.min_qoldiq}\n"

        reply_markup = {
            'inline_keyboard': [
                [{'text': "Batafsil ro'yxat", 'callback_data': 'ertalabki_batafsil'}],
                [{'text': 'Hisobdan chiqarish', 'callback_data': 'ertalabki_hisobdan_chiqarish'}],
            ]
        }

        try:
            send_telegram_message(admin_user.telegram_id, text, reply_markup)
        except requests.RequestException as exc:
            for batch in yangi_batches:
                ReminderLog.objects.update_or_create(
                    partiya=batch, turi='muddat', sana=today, chat_id=admin_user.telegram_id,
                    defaults={'qolgan_kun': (batch.yaroqlilik_sanasi - today).days, 'qoldiq': batch.qoldiq,
                              'holat': 'xato', 'xato_matni': str(exc)}
                )
            for medicine, birinchi_partiya in yangi_medicines:
                ReminderLog.objects.update_or_create(
                    partiya=birinchi_partiya, turi='min_qoldiq', sana=today, chat_id=admin_user.telegram_id,
                    defaults={'qolgan_kun': 0, 'qoldiq': medicine.qoldiq,
                              'holat': 'xato', 'xato_matni': str(exc)}
                )
            raise

        for batch in yangi_batches:
            ReminderLog.objects.update_or_create(
                partiya=batch, turi='muddat', sana=today, chat_id=admin_user.telegram_id,
                defaults={'qolgan_kun': (batch.yaroqlilik_sanasi - today).days, 'qoldiq': batch.qoldiq,
                          'holat': 'yuborildi', 'xato_matni': ''}
            )
        for medicine, birinchi_partiya in yangi_medicines:
            ReminderLog.objects.update_or_create(
                partiya=birinchi_partiya, turi='min_qoldiq', sana=today, chat_id=admin_user.telegram_id,
                defaults={'qolgan_kun': 0, 'qoldiq': medicine.qoldiq,
                          'holat': 'yuborildi', 'xato_matni': ''}
            )
