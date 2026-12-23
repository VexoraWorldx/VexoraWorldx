from aiogram.types import (
    InlineKeyboardButton, InlineKeyboardMarkup,
    KeyboardButton, ReplyKeyboardMarkup,
)
from aiogram.utils.keyboard import InlineKeyboardBuilder
from ui import EMOJI_IDS

ICON = EMOJI_IDS

def _inline(text: str, icon: str, style: str = "primary", **kw):
    d = {"text": text, "icon_custom_emoji_id": ICON[icon], "style": style}
    d.update(kw)
    return d

def main_menu() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(**_inline("Buy Number", "box", "success", callback_data="buy"))
    b.button(**_inline("Deposit", "coin", "primary", callback_data="deposit"))
    b.button(**_inline("Balance", "chart", "primary", callback_data="balance"))
    b.adjust(1, 2)
    return b.as_markup()

def quick_keyboard() -> ReplyKeyboardMarkup:
    # ReplyKeyboard-এ এখন style ও icon_custom_emoji_id সাপোর্ট করে
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(
                    text="Buy Number",
                    style="success",
                    icon_custom_emoji_id=ICON["box"],
                ),
                KeyboardButton(
                    text="Deposit",
                    style="primary",
                    icon_custom_emoji_id=ICON["coin"],
                ),
            ],
            [
                KeyboardButton(
                    text="Balance",
                    style="success",
                    icon_custom_emoji_id=ICON["chart"],
                ),
                KeyboardButton(
                    text="Profile",
                    style="primary",
                    icon_custom_emoji_id=ICON["user"],
                ),
            ],
        ],
        resize_keyboard=True,
        one_time_keyboard=False,
        is_persistent=True,
    )

def quantity_kb() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for q in ("1", "2", "3", "5", "10"):
        b.button(**_inline(q, "box", "primary", callback_data=f"qty:{q}"))
    b.button(**_inline("Back", "back", "danger", callback_data="back"))
    b.adjust(3, 2, 1)
    return b.as_markup()

def number_actions_kb(phone_digits: str, nid: str) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(**_inline(phone_digits, "key", "primary", callback_data=f"copy:{phone_digits}"))
    b.button(**_inline("Refresh", "refresh", "primary", callback_data=f"refresh:{nid}"))
    b.button(**_inline("Cancel", "cross", "danger", callback_data=f"cancel:{nid}"))
    b.adjust(1, 2)
    return b.as_markup()

def otp_only_kb(otp_code: str) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(**_inline(otp_code, "key", "primary", callback_data=f"copy:{otp_code}"))
    b.adjust(1)
    return b.as_markup()

def loading_cancel_kb(nid: str) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(**_inline("Cancel", "cross", "danger", callback_data=f"cancel:{nid}"))
    b.adjust(1)
    return b.as_markup()

def deposit_methods() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(**_inline("Binance", "card", "primary", callback_data="dp:binance"))
    b.button(**_inline("BEP20 (USDT)", "card", "primary", callback_data="dp:bep20"))
    b.button(**_inline("Back", "back", "danger", callback_data="back"))
    b.adjust(2, 1)
    return b.as_markup()

def admin_deposit_kb(did: int) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(**_inline("Approve", "tick", "success", callback_data=f"adm:ok:{did}"))
    b.button(**_inline("Reject", "cross", "danger", callback_data=f"adm:no:{did}"))
    b.adjust(2)
    return b.as_markup()
