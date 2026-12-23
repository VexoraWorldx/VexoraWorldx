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
    b.button(**_inline("Deposit", "card", "primary", callback_data="deposit"))
    b.button(**_inline("Balance", "chart", "primary", callback_data="balance"))
    b.adjust(1, 2)
    return b.as_markup()

def quick_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="Buy Number", style="success",
                               icon_custom_emoji_id=ICON["box"]),
                KeyboardButton(text="Deposit", style="primary",
                               icon_custom_emoji_id=ICON["card"]),
            ],
            [
                KeyboardButton(text="Balance", style="success",
                               icon_custom_emoji_id=ICON["chart"]),
                KeyboardButton(text="Profile", style="primary",
                               icon_custom_emoji_id=ICON["user"]),
            ],
        ],
        resize_keyboard=True,
        one_time_keyboard=False,
        is_persistent=True,
    )

def admin_reply_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="Add Balance", style="success",
                               icon_custom_emoji_id=ICON["tick"]),
                KeyboardButton(text="Deduct Balance", style="danger",
                               icon_custom_emoji_id=ICON["cross"]),
            ],
            [
                KeyboardButton(text="Pending Deposits", style="primary",
                               icon_custom_emoji_id=ICON["card"]),
                KeyboardButton(text="Stats", style="primary",
                               icon_custom_emoji_id=ICON["chart"]),
            ],
            [
                KeyboardButton(text="Broadcast", style="primary",
                               icon_custom_emoji_id=ICON["plane"]),
                KeyboardButton(text="User Lookup", style="primary",
                               icon_custom_emoji_id=ICON["user"]),
            ],
            [
                KeyboardButton(text="Back", style="danger",
                               icon_custom_emoji_id=ICON["back"]),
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
    b.button(**_inline(phone_digits, "key", "success", callback_data=f"copy:{phone_digits}"))
    b.button(**_inline("Refresh", "refresh", "primary", callback_data=f"refresh:{nid}"))
    b.button(**_inline("Cancel", "cross", "danger", callback_data=f"cancel:{nid}"))
    b.adjust(1, 2)
    return b.as_markup()

def otp_only_kb(otp_code: str) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(**_inline(otp_code, "key", "success", callback_data=f"copy:{otp_code}"))
    b.adjust(1)
    return b.as_markup()

def loading_cancel_kb(nid: str) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(**_inline("Cancel", "cross", "danger", callback_data=f"cancel:{nid}"))
    b.adjust(1)
    return b.as_markup()

def deposit_methods() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(**_inline("Binance", "binance", "success", callback_data="dp:binance"))
    b.button(**_inline("BEP-20 (USDT)", "bep20", "primary", callback_data="dp:bep20"))
    b.button(**_inline("Back", "back", "danger", callback_data="back"))
    b.adjust(2, 1)
    return b.as_markup()

def admin_deposit_kb(did: int) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(**_inline("Approve", "tick", "success", callback_data=f"adm:ok:{did}"))
    b.button(**_inline("Reject", "cross", "danger", callback_data=f"adm:no:{did}"))
    b.adjust(2)
    return b.as_markup()

def admin_panel_kb() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(**_inline("Add Balance", "tick", "success", callback_data="adm:add"))
    b.button(**_inline("Deduct Balance", "cross", "danger", callback_data="adm:deduct"))
    b.button(**_inline("Pending Deposits", "card", "primary", callback_data="adm:pending"))
    b.button(**_inline("User Lookup", "user", "primary", callback_data="adm:lookup"))
    b.button(**_inline("Broadcast", "plane", "primary", callback_data="adm:broadcast"))
    b.button(**_inline("Stats", "chart", "primary", callback_data="adm:stats"))
    b.adjust(2, 2, 2)
    return b.as_markup()

def admin_back_kb() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(**_inline("Back to Admin Panel", "back", "danger", callback_data="adm:panel"))
    b.adjust(1)
    return b.as_markup()
