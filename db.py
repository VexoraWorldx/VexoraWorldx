import os
import asyncpg

DATABASE_URL = os.getenv("DATABASE_URL")


class Store:
    def __init__(self, bot):
        self.bot = bot
        self.pool = None
        self.settings = {"min_deposit": 5.0}

    async def load(self):
        self.pool = await asyncpg.create_pool(DATABASE_URL, min_size=1, max_size=5)
        async with self.pool.acquire() as conn:
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id BIGINT PRIMARY KEY,
                    username TEXT,
                    balance DOUBLE PRECISION DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS deposits (
                    id BIGSERIAL PRIMARY KEY,
                    user_id BIGINT,
                    amount DOUBLE PRECISION,
                    method TEXT,
                    status TEXT DEFAULT 'pending',
                    proof TEXT,
                    total DOUBLE PRECISION,
                    created_at TIMESTAMP DEFAULT NOW()
                );
            """)

    async def save_user(self, user_id: int, username: str = ""):
        async with self.pool.acquire() as conn:
            await conn.execute("""
                INSERT INTO users (user_id, username, balance)
                VALUES ($1, $2, 0)
                ON CONFLICT (user_id) DO UPDATE SET username = $2
            """, user_id, username)

    async def get_balance(self, user_id: int) -> float:
        async with self.pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT balance FROM users WHERE user_id = $1", user_id
            )
            return float(row["balance"]) if row else 0.0

    async def add_balance(self, user_id: int, amount: float):
        async with self.pool.acquire() as conn:
            async with conn.transaction():
                await conn.execute("""
                    INSERT INTO users (user_id, balance) VALUES ($1, $2)
                    ON CONFLICT (user_id) DO UPDATE
                    SET balance = users.balance + $2
                """, user_id, amount)

    async def sub_balance(self, user_id: int, amount: float) -> bool:
        async with self.pool.acquire() as conn:
            async with conn.transaction():
                row = await conn.fetchrow(
                    "SELECT balance FROM users WHERE user_id = $1 FOR UPDATE", user_id
                )
                if not row or float(row["balance"]) < amount:
                    return False
                await conn.execute(
                    "UPDATE users SET balance = balance - $1 WHERE user_id = $2",
                    amount, user_id
                )
                return True

    async def create_deposit(self, user_id: int, amount: float, method: str,
                             proof: str = "", total: float = 0.0) -> int:
        async with self.pool.acquire() as conn:
            row = await conn.fetchrow("""
                INSERT INTO deposits (user_id, amount, method, proof, total, status)
                VALUES ($1, $2, $3, $4, $5, 'pending')
                RETURNING id
            """, user_id, amount, method, proof, total)
            return row["id"]

    async def get_deposit(self, did: int):
        async with self.pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT * FROM deposits WHERE id = $1", did
            )
            return dict(row) if row else None

    async def set_deposit_status(self, did: int, status: str):
        async with self.pool.acquire() as conn:
            await conn.execute(
                "UPDATE deposits SET status = $1 WHERE id = $2", status, did
            )

    def set_min_deposit(self, v: float):
        self.settings["min_deposit"] = v
