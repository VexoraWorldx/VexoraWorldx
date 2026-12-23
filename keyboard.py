from aiogram.types import (
    InlineKeyboardButton, InlineKeyboardMarkup,
    KeyboardButton, ReplyKeyboardMarkup,
)
from aiogram.utils.keyboard import InlineKeyboardBuilder
from ui import EMOJI_IDS

ICON = EMOJI_IDS


def _btn_dict(text: str, icon: str | None = None, style: str | None = None, **kw) -> dict:
    d = {"text": text}
    d.update(kw)
    if icon:
        d["icon_custom_emoji_id"] = ICON.get(icon)
    if style:
        d["style"] = style
    return d


def main_menu() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(**_btn_dict("Buy Number", "box", "success", callback_data="buy"))
    b.button(**_btn_dict("Deposit", "card", "primary", callback_data="deposit"))
    b.button(**_btn_dict("Balance", "chart", "primary", callback_data="balance"))
    b.adjust(1, 2)
    return b.as_markup()


def quick_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Buy Number"), KeyboardButton(text="Deposit")],
            [KeyboardButton(text="Balance"), KeyboardButton(text="Profile")],
        ],
        resize_keyboard=True,
        one_time_keyboard=False,
        is_persistent=True,
    )


def admin_reply_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Add Balance"), KeyboardButton(text="Deduct Balance")],
            [KeyboardButton(text="Pending Deposits"), KeyboardButton(text="Stats")],
            [KeyboardButton(text="Broadcast"), KeyboardButton(text="User Lookup")],
            [KeyboardButton(text="Back")],
        ],
        resize_keyboard=True,
        one_time_keyboard=False,
        is_persistent=True,
    )


def quantity_kb() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for q in ("1", "2", "3", "5", "10"):
        b.button(**_btn_dict(q, "box", "primary", callback_data=f"qty:{q}"))
    b.button(**_btn_dict("Back", "back", "danger", callback_data="back"))
    b.adjust(3, 2, 1)
    return b.as_markup()


def number_actions_kb(phone_digits: str, nid: str) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    try:
        b.button(
            text=phone_digits,
            copy_text={"text": phone_digits},
            style="success",
            icon_custom_emoji_id=ICON.get("key"),
        )
    except Exception:
        try:
            b.button(
                text=phone_digits,
                callback_data=f"copy:{phone_digits}",
                style="success",
                icon_custom_emoji_id=ICON.get("key"),
            )
        except Exception:
            b.button(text=phone_digits, callback_data=f"copy:{phone_digits}")

    b.button(**_btn_dict("Refresh", "refresh", "primary", callback_data=f"refresh:{nid}"))
    b.button(**_btn_dict("Cancel", "cross", "danger", callback_data=f"cancel:{nid}"))
    b.adjust(1, 2)
    return b.as_markup()


def otp_only_kb(otp_code: str) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    try:
        b.button(
            text=otp_code,
            copy_text={"text": otp_code},
            style="success",
            icon_custom_emoji_id=ICON.get("key"),
        )
    except Exception:
        try:
            b.button(
                text=otp_code,
                callback_data=f"copy:{otp_code}",
                style="success",
                icon_custom_emoji_id=ICON.get("key"),
            )
        except Exception:
            b.button(text=otp_code, callback_data=f"copy:{otp_code}")
    b.adjust(1)
    return b.as_markup()


def loading_cancel_kb(nid: str) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(**_btn_dict("Cancel", "cross", "danger", callback_data=f"cancel:{nid}"))
    b.adjust(1)
    return b.as_markup()


def deposit_methods() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(**_btn_dict("Binance", "binance", "success", callback_data="dp:binance"))
    b.button(**_btn_dict("BEP-20 (USDT)", "bep20", "primary", callback_data="dp:bep20"))
    b.button(**_btn_dict("Back", "back", "danger", callback_data="back"))
    b.adjust(2, 1)
    return b.as_markup()


def admin_deposit_kb(did: int) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(**_btn_dict("Approve", "tick", "success", callback_data=f"adm:ok:{did}"))
    b.button(**_btn_dict("Reject", "cross", "danger", callback_data=f"adm:no:{did}"))
    b.adjust(2)
    return b.as_markup()
