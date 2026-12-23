import json
import time
from config import DB_GROUP_ID

class Store:
    def __init__(self, bot):
        self.bot = bot
        self.users: dict[int, dict] = {}
        self.deposits: dict[int, dict] = {}
        self.settings = {"min_deposit": 5.0}

    async def load(self):
        return

    async def save_user(self, user_id: int):
        data = json.dumps(self.users.get(user_id, {}), ensure_ascii=False)
        try:
            await self.bot.send_message(
                DB_GROUP_ID, f"<code>USER:{user_id}</code>\n{data}", parse_mode="HTML"
            )
        except Exception as e:
            print("save_user error:", e)

    def get_balance(self, user_id: int) -> float:
        return self.users.get(user_id, {}).get("balance", 0.0)

    def add_balance(self, user_id: int, amount: float):
        u = self.users.setdefault(user_id, {"balance": 0.0})
        u["balance"] = round(u["balance"] + amount, 4)

    def sub_balance(self, user_id: int, amount: float) -> bool:
        u = self.users.setdefault(user_id, {"balance": 0.0})
        if u["balance"] < amount:
            return False
        u["balance"] = round(u["balance"] - amount, 4)
        return True

    def create_deposit(self, user_id: int, amount: float, method: str) -> int:
        did = int(time.time() * 1000)
        self.deposits[did] = {
            "id": did, "user_id": user_id, "amount": amount,
            "method": method, "status": "pending", "created_at": time.time(),
        }
        return did

    def get_deposit(self, did: int):
        return self.deposits.get(did)

    def set_deposit_status(self, did: int, status: str):
        if did in self.deposits:
            self.deposits[did]["status"] = status

    def set_min_deposit(self, v: float):
        self.settings["min_deposit"] = v
