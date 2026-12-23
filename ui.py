"""UI helpers and animated premium emoji IDs for the numbers bot.
<tg-emoji> works ONLY in message text, never in buttons.
"""

EMOJI_IDS = {
    "user": "5373012449597335010",      # 👤
    "id": "5422683699130933153",        # 🪪
    "clock": "5451732530048802485",     # ⏳
    "chart": "5431577498364158238",     # 📊
    "tick": "5427009714745517609",      # ✅
    "cross": "5465665476971471368",     # ❌
    "warn": "5258474669769497337",      # ⚠️
    "card": "5258260149037965799",      # 💳
    "box": "5199749070830197566",       # 🎁
    "plane": "5445284980978621387",     # 🚀
    "back": "5877536313623711363",      # ⬅️
    "home": "5807868868886009920",      # 🏠
    "diamond": "5471952986970267163",   # 💎 (ব্যবহার কম)
    "refresh": "5260687119092817530",   # 🔄
    "trash": "5258130763148172425",     # 🗑️
    "settings": "5258420634785947640",  # ⚙️
    "sparkles": "5472164874886846699",  # ✨
    "coin": "5379600444098093058",      # 🪙 (ব্যবহার কম)
    "fire": "5420315771991497307",      # 🔥
    "star": "5435957248314579621",      # ⭐️
    "key": "5193070340850327783",       # 🔑
    "trophy": "5409008750893734809",    # 🏆
    "celebration": "5436040291507247633",  # 🎉
    "crown": "5467406098367521267",     # 👑
    "energy": "5431449001532594346",    # ⚡️
}

_FALLBACK = {
    "user": "👤", "id": "🪪", "clock": "⏳", "chart": "📊",
    "tick": "✅", "cross": "❌", "warn": "⚠️", "card": "💳",
    "box": "🎁", "plane": "🚀", "back": "⬅️", "home": "🏠",
    "diamond": "💎", "refresh": "🔄", "trash": "🗑️", "settings": "⚙️",
    "sparkles": "✨", "coin": "🪙", "fire": "🔥", "star": "⭐️",
    "key": "🔑", "trophy": "🏆", "celebration": "🎉", "crown": "👑",
    "energy": "⚡️",
}

def tg(name: str) -> str:
    eid = EMOJI_IDS[name]
    return f'<tg-emoji emoji-id="{eid}">{_FALLBACK[name]}</tg-emoji>'

# পছন্দের প্রো অ্যানিমেটেড ইমোজি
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

# প্রো কম্বো (coin/diamond বাদ দিয়ে)
WALLET = f"{EMOJI_CARD}"
MONEY = f"{EMOJI_FIRE}{EMOJI_STAR}"
BINANCE = f"{EMOJI_CARD}{EMOJI_ENERGY}"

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
    return f"{EMOJI_CARD} Number : <b>{phone}</b>"

def otp_text(code: str) -> str:
    return f"{EMOJI_KEY} OTP : <b>{code}</b>"

def cancelled_text(refund: float) -> str:
    return (
        f"{EMOJI_TICK} <b>Number cancelled.</b>\n"
        f"{WALLET} Refunded: <b>{refund:.2f}$</b>"
    )

def deposit_methods_text(min_dep: float) -> str:
    return (
        f"<blockquote>{BINANCE} <b>Deposit</b></blockquote>\n"
        f"{WALLET} Minimum: <b>{min_dep:.2f}$</b>\n"
        f"{EMOJI_SPARKLES} Choose a payment method below:"
    )
