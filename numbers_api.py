import uuid
import aiohttp
from config import NUMBERS_API_KEY, NUMBERS_API_BASE_URL

HEADERS = {"Authorization": f"Bearer {NUMBERS_API_KEY}"}

async def _get(path: str, params: dict | None = None):
    async with aiohttp.ClientSession() as s:
        async with s.get(f"{NUMBERS_API_BASE_URL}{path}", headers=HEADERS, params=params) as r:
            return await r.json()

async def _post(path: str, json_body: dict, idem: str | None = None):
    h = dict(HEADERS)
    if idem:
        h["Idempotency-Key"] = idem
    async with aiohttp.ClientSession() as s:
        async with s.post(f"{NUMBERS_API_BASE_URL}{path}", headers=h, json=json_body) as r:
            return await r.json()

async def get_balance():
    return await _get("/balance")

async def get_panels(service: str):
    return await _get("/panels", {"service": service})

async def get_countries(panel: str, service: str):
    return await _get("/countries", {"panel": panel, "service": service})

async def get_prices(panel: str, service: str, country: str):
    return await _get("/prices", {"panel": panel, "service": service, "country": country})

async def buy_number(panel: str, service: str, country: str, max_price: float, sub_user: str = ""):
    # Stock bug fix: API-র আসল দামের চেয়ে সামান্য বেশি দিন যাতে no_stock না আসে
    safe_max = round(max_price + 0.01, 4)
    body = {"panel": panel, "service": service, "country": country, "max_price": safe_max}
    if sub_user:
        body["sub_user"] = sub_user
    return await _post("/numbers", body, idem=str(uuid.uuid4()))

async def get_number(nid: str):
    return await _get(f"/numbers/{nid}")

async def cancel_number(nid: str):
    return await _post(f"/numbers/{nid}/cancel", {})
