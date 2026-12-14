import httpx

from .config import API_BASE_URL, SERVICE_USERNAME, SERVICE_PASSWORD

_service_token = {'access': None}


async def get_service_token() -> str:
    if _service_token['access']:
        return _service_token['access']
    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.post(
            f'{API_BASE_URL}/auth/login/',
            json={'username': SERVICE_USERNAME, 'password': SERVICE_PASSWORD}
        )
        response.raise_for_status()
        token = response.json()['access']
        _service_token['access'] = token
        return token

def _headers(token: str | None = None) -> dict:
    return {'Authorization': f'Bearer {token}'} if token else {}


async def link_account(code: str, telegram_id: int):
    async with httpx.AsyncClient(timeout=10) as client:
        return await client.post(
            f'{API_BASE_URL}/bot/link/',
            json={'code': code, 'telegram_id': telegram_id}
        )


async def get_medicine_by_barcode(barcode: str, token: str):
    async with httpx.AsyncClient(timeout=10) as client:
        return await client.get(
            f'{API_BASE_URL}/medicines/barcode/{barcode}/',
            headers=_headers(token)
        )


async def search_medicines(query: str, token: str):
    async with httpx.AsyncClient(timeout=10) as client:
        return await client.get(
            f'{API_BASE_URL}/medicines/',
            params={'search': query},
            
            headers=_headers(token)
        )


async def get_batches(medicine_id: int, token: str):
    async with httpx.AsyncClient(timeout=10) as client:
        return await client.get(
            f'{API_BASE_URL}/batches/',
            params={'medicine': medicine_id, 'ordering': 'yaroqlilik_sanasi'},
            headers=_headers(token)
        )


async def get_movements(medicine_id: int, token: str):
    async with httpx.AsyncClient(timeout=10) as client:
        return await client.get(
            f'{API_BASE_URL}/stock/movements/',
            params={'medicine': medicine_id},
            headers=_headers(token)
        )


async def get_expiring(days: int, token: str):
    async with httpx.AsyncClient(timeout=10) as client:
        return await client.get(
            f'{API_BASE_URL}/stock/expiring/',
            params={'days': days},
            headers=_headers(token)
        )


async def create_stock_out(data: dict, token: str):
    async with httpx.AsyncClient(timeout=10) as client:
        return await client.post(
            f'{API_BASE_URL}/stock-out/',
            json=data,
            headers=_headers(token)
        )

async def get_batch_detail(batch_id: int, token: str):
    async with httpx.AsyncClient(timeout=10) as client:
        return await client.get(f'{API_BASE_URL}/batches/{batch_id}/', headers=_headers(token))

