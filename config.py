import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
DB_GROUP_ID = int(os.getenv("DB_GROUP_ID", "0"))
REPORT_GROUP_ID = int(os.getenv("REPORT_GROUP_ID", "0"))
NUMBERS_API_KEY = os.getenv("NUMBERS_API_KEY", "")
NUMBERS_API_BASE_URL = os.getenv("NUMBERS_API_BASE_URL", "")
BINANCE_ID = os.getenv("BINANCE_ID", "")
BEP20_ADDRESS = os.getenv("BEP20_ADDRESS", "")
DEFAULT_MIN_DEPOSIT = float(os.getenv("DEFAULT_MIN_DEPOSIT", "5.0"))
DP_FEE = float(os.getenv("DP_FEE", "0.20"))
MAINTENANCE_FEE = float(os.getenv("MAINTENANCE_FEE", "0.01"))
PORT = int(os.getenv("PORT", "10000"))
