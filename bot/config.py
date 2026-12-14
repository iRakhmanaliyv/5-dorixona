from decouple import config

BOT_TOKEN = config('TELEGRAM_BOT_TOKEN')
API_BASE_URL = config('API_BASE_URL', default='http://127.0.0.1:8000/api')
SERVICE_USERNAME = config('SERVICE_USERNAME')
SERVICE_PASSWORD = config('SERVICE_PASSWORD')