"""Premium UI cards and animated emoji IDs for the numbers bot.
<tg-emoji> works ONLY in message text, never in buttons.
"""

EMOJI_IDS = {
    "user": "5373012449597335010",
    "id": "5422683699130933153",
    "clock": "5451732530048802485",
    "chart": "5431577498364158238",
    "tick": "5427009714745517609",
    "cross": "5465665476971471368",
    "warn": "5258474669769497337",
    "card": "5258260149037965799",
    "box": "5199749070830197566",
    "plane": "5445284980978621387",
    "back": "5877536313623711363",
    "home": "5807868868886009920",
    "refresh": "5260687119092817530",
    "trash": "5258130763148172425",
    "settings": "5258420634785947640",
    "sparkles": "5472164874886846699",
    "fire": "5420315771991497307",
    "star": "5435957248314579621",
    "key": "5193070340850327783",
    "trophy": "5409008750893734809",
    "celebration": "5436040291507247633",
    "crown": "5467406098367521267",
    "energy": "5431449001532594346",
    "binance": "5454205576512818013",
    "bep20": "5832577678300943429",
}

_FALLBACK = {
    "user": "👤", "id": "🪪", "clock": "⏳", "chart": "📊",
    "tick": "✅", "cross": "❌", "warn": "⚠️", "card": "💳",
    "box": "🎁", "plane": "🚀", "back": "⬅️", "home": "🏠",
    "refresh": "🔄", "trash": "🗑️", "settings": "⚙️",
    "sparkles": "✨", "fire": "🔥", "star": "⭐️",
    "key": "🔑", "trophy": "🏆", "celebration": "🎉", "crown": "👑",
    "energy": "⚡️",
    "binance": "🟡",
    "bep20": "🟣",
}

def tg(name: str) -> str:
    eid = EMOJI_IDS[name]
    return f'<tg-emoji emoji-id="{eid}">{_FALLBACK[name]}</tg-emoji>'

EMOJI_USER = tg("user")
EMOJI_ID = tg("id")
EMOJI_CLOCK = tg("clock")
EMOJI_CHART = tg("chart")
EMOJI_TICK = tg("tick")
EMOJI_CROSS = tg("cross")
EMOJI_WARN = tg("warn")
EMOJI_CARD = tg("card")
EMOJI_BOX = tg("box")
EMOJI_KEY = tg("key")
EMOJI_PLANE = tg("plane")
EMOJI_BACK = tg("back")
EMOJI_HOME = tg("home")
EMOJI_REFRESH = tg("refresh")
EMOJI_TRASH = tg("trash")
EMOJI_SETTINGS = tg("settings")
EMOJI_SPARKLES = tg("sparkles")
EMOJI_FIRE = tg("fire")
EMOJI_STAR = tg("star")
EMOJI_TROPHY = tg("trophy")
EMOJI_CELEBRATION = tg("celebration")
EMOJI_CROWN = tg("crown")
EMOJI_ENERGY = tg("energy")
EMOJI_BINANCE = tg("binance")
EMOJI_BEP20 = tg("bep20")

WALLET = EMOJI_CARD
BINANCE = EMOJI_BINANCE
BEP20 = EMOJI_BEP20

# Backward compatibility
EMOJI_COIN = WALLET
EMOJI_DIAMOND = BINANCE

def welcome_text(name: str, balance: float) -> str:
    return (
        f"<blockquote>{EMOJI_PLANE} <b>Welcome</b></blockquote>\n"
        f"{EMOJI_USER} <b>Name:</b> <b>{name}</b>\n"
        f"{WALLET} <b>Balance:</b> <b>{balance:.2f}$</b>\n\n"
        f"{EMOJI_SPARKLES} Use the buttons below to buy numbers or add balance."
    )

def progress_bar(done: int, total: int, width: int = 10) -> str:
    if total <= 0:
        return "░" * width
    filled = int(done / total * width)
    return "█" * filled + "░" * (width - filled)

def number_text(phone: str) -> str:
    return f"{WALLET} Number : <b>{phone}</b>"

def otp_text(code: str) -> str:
    return f"{EMOJI_KEY} OTP : <b>{code}</b>"

def cancelled_text(refund: float) -> str:
    return (
        f"{EMOJI_TICK} <b>Number cancelled.</b>\n"
        f"{WALLET} Refunded: <b>{refund:.2f}$</b>"
    )

def deposit_methods_text(min_dep: float) -> str:
    return (
        f"<blockquote>{EMOJI_BINANCE} <b>Deposit</b></blockquote>\n"
        f"{WALLET} Minimum: <b>{min_dep:.2f}$</b>\n"
        f"{EMOJI_SPARKLES} Choose a payment method below:"
    )

def deposit_amount_prompt(method: str, min_dep: float) -> str:
    icon = EMOJI_BINANCE if method == "binance" else EMOJI_BEP20
    label = "Binance" if method == "binance" else "BEP-20 (USDT)"
    return (
        f"<blockquote>{icon} <b>{label} Deposit</b></blockquote>\n"
        f"Send amount in USD (minimum <b>{min_dep:.2f}$</b>):"
    )

def deposit_payment_details(method: str, pay_info: str, amount: float, total: float, fee: float) -> str:
    icon = EMOJI_BINANCE if method == "binance" else EMOJI_BEP20
    label = "Binance ID" if method == "binance" else "BEP-20 Address"
    return (
        f"<blockquote>{icon} <b>Payment Details</b></blockquote>\n"
        f"{WALLET} <b>{label}:</b>\n"
        f"<code>{pay_info}</code>\n\n"
        f"Send: <b>${total:.2f}</b>\n"
        f"<i>(Deposit ${amount:.2f} + Fee ${fee:.2f})</i>\n\n"
        f"{EMOJI_SPARKLES} Send your payment proof (screenshot / txid):"
    )

def deposit_sent_text() -> str:
    return f"{EMOJI_TICK} <b>Request sent to admin.</b>\nPlease wait for approval."

def deposit_admin_text(uid: int, method: str, amount: float, total: float, proof: str) -> str:
    icon = EMOJI_BINANCE if method == "binance" else EMOJI_BEP20
    label = "Binance" if method == "binance" else "BEP-20"
    return (
        f"<blockquote>{icon} <b>New Deposit Request</b></blockquote>\n"
        f"{EMOJI_USER} User: <code>{uid}</code>\n"
        f"{WALLET} Method: <b>{label}</b>\n"
        f"Amount: <b>${amount:.2f}</b>\n"
        f"Total: <b>${total:.2f}</b>\n"
        f"Proof: <code>{proof}</code>"
    )

# ---------------- ADMIN UI ----------------

def admin_panel_text() -> str:
    return (
        f"{EMOJI_CROWN} <b>Admin Dashboard</b>\n\n"
        f"Choose an action below or use the bottom keyboard."
    )

def admin_add_prompt() -> str:
    return "Send: <code>user_id amount</code>\nExample: <code>123456789 10</code>"

def admin_deduct_prompt() -> str:
    return "Send: <code>user_id amount</code> to deduct.\nExample: <code>123456789 5</code>"

def admin_lookup_prompt() -> str:
    return "Send the user ID to view details."

def admin_user_info(uid: int, balance: float) -> str:
    return (
        f"{EMOJI_USER} <b>User Info</b>\n"
        f"ID: <code>{uid}</code>\n"
        f"{WALLET} Balance: <b>{balance:.2f}$</b>"
    )

def admin_balance_changed(uid: int, amount: float, new_bal: float, added: bool) -> str:
    verb = "added to" if added else "deducted from"
    sign = "+" if added else "-"
    return (
        f"{EMOJI_TICK} <b>{sign}${abs(amount):.2f}</b> {verb} user <code>{uid}</code>\n"
        f"New balance: <b>${new_bal:.2f}</b>"
    )

def admin_deposit_with_photo_caption(uid: int, method: str, amount: float,
                                      total: float, proof_caption: str) -> str:
    icon = EMOJI_BINANCE if method == "binance" else EMOJI_BEP20
    label = "Binance" if method == "binance" else "BEP-20"
    return (
        f"<blockquote>{icon} <b>New Deposit Request</b></blockquote>\n"
        f"{EMOJI_USER} User: <code>{uid}</code>\n"
        f"{WALLET} Method: <b>{label}</b>\n"
        f"Amount: <b>${amount:.2f}</b>\n"
        f"Total: <b>${total:.2f}</b>\n"
        f"Proof: <code>{proof_caption}</code>"
    )
