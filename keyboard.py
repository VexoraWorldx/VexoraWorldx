from aiogram.types import (
    InlineKeyboardButton, InlineKeyboardMarkup,
    KeyboardButton, ReplyKeyboardMarkup,
)

try:
    from telegram_premium_emojis import CommonIcons
    EMOJI_BUY = CommonIcons.UPLOAD
    EMOJI_DP = CommonIcons.WALLET
except Exception:
    EMOJI_BUY = None
    EMOJI_DP = None

def main_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🛒 Buy Number", callback_data="buy",
                              style="success", icon_custom_emoji_id=EMOJI_BUY)],
        [InlineKeyboardButton(text="💰 Deposit", callback_data="deposit",
                              style="primary", icon_custom_emoji_id=EMOJI_DP)],
        [InlineKeyboardButton(text="💼 Balance", callback_data="balance")],
    ])

def quick_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🛒 Buy"), KeyboardButton(text="💰 Deposit")],
            [KeyboardButton(text="💼 Balance"), KeyboardButton(text="❓ Help")],
        ],
        resize_keyboard=True,
        one_time_keyboard=False,
    )

def deposit_methods():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Binance", callback_data="dp:binance", style="primary")],
        [InlineKeyboardButton(text="BEP20 (USDT)", callback_data="dp:bep20", style="primary")],
        [InlineKeyboardButton(text="⬅️ Back", callback_data="back")],
    ])

def admin_deposit_kb(did: int):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Approve", callback_data=f"adm:ok:{did}", style="success"),
         InlineKeyboardButton(text="❌ Reject", callback_data=f"adm:no:{did}", style="danger")],
    ])
