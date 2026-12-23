from aiogram.types import (
    InlineKeyboardButton, InlineKeyboardMarkup,
    KeyboardButton, ReplyKeyboardMarkup,
)

try:
    from telegram_premium_emojis import CommonIcons
    EMOJI_BUY = CommonIcons.UPLOAD
    EMOJI_DP = CommonIcons.WALLET
    EMOJI_BOX = CommonIcons.PACKAGE
except Exception:
    EMOJI_BUY = None
    EMOJI_DP = None
    EMOJI_BOX = None

def main_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🛒 Buy Number", callback_data="buy",
                              style="success", icon_custom_emoji_id=EMOJI_BUY)],
        [InlineKeyboardButton(text="💰 Deposit", callback_data="deposit",
                              style="primary", icon_custom_emoji_id=EMOJI_DP)],
        [InlineKeyboardButton(text="💼 Balance", callback_data="balance", style="primary")],
    ])

def quick_keyboard():
    # ReplyKeyboard তে style কাজ করে না, তাই ইমোজি দিয়ে কালারফুল করা হয়েছে
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🛒 Buy"), KeyboardButton(text="💰 Deposit")],
            [KeyboardButton(text="💼 Balance"), KeyboardButton(text="❓ Help")],
        ],
        resize_keyboard=True,
        one_time_keyboard=False,
        is_persistent=True,
    )

def quantity_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="1", callback_data="qty:1", style="primary"),
         InlineKeyboardButton(text="2", callback_data="qty:2", style="primary"),
         InlineKeyboardButton(text="3", callback_data="qty:3", style="primary")],
        [InlineKeyboardButton(text="5", callback_data="qty:5", style="primary"),
         InlineKeyboardButton(text="10", callback_data="qty:10", style="primary")],
        [InlineKeyboardButton(text="⬅️ Back", callback_data="back", style="danger")],
    ])

def number_actions_kb(phone_digits: str, nid: str):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"📱 {phone_digits} — Tap to copy",
                              callback_data=f"copy:{phone_digits}", style="primary")],
        [InlineKeyboardButton(text="🔄 Refresh", callback_data=f"refresh:{nid}", style="primary"),
         InlineKeyboardButton(text="❌ Cancel", callback_data=f"cancel:{nid}", style="danger")],
    ])

def otp_only_kb(otp_code: str):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"🔑 {otp_code} — Tap to copy",
                              callback_data=f"copy:{otp_code}", style="primary")],
    ])

def loading_cancel_kb(nid: str):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❌ Cancel", callback_data=f"cancel:{nid}", style="danger")],
    ])

def deposit_methods():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Binance", callback_data="dp:binance", style="primary")],
        [InlineKeyboardButton(text="BEP20 (USDT)", callback_data="dp:bep20", style="primary")],
        [InlineKeyboardButton(text="⬅️ Back", callback_data="back", style="danger")],
    ])

def admin_deposit_kb(did: int):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Approve", callback_data=f"adm:ok:{did}", style="success"),
         InlineKeyboardButton(text="❌ Reject", callback_data=f"adm:no:{did}", style="danger")],
    ])
