import asyncio
from decimal import Decimal, ROUND_CEILING

from aiogram import Bot, Dispatcher, Router, F
from aiogram.client.default import DefaultBotProperties
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import Message, CallbackQuery
from aiogram.utils.chat_action import ChatActionSender

from config import (
    BOT_TOKEN, ADMIN_ID, REPORT_GROUP_ID,
    BINANCE_ID, BEP20_ADDRESS, DP_FEE, MAINTENANCE_FEE, PORT,
)
from db import Store
import numbers_api
from keyboard import (
    main_menu, quick_keyboard,
    deposit_methods, admin_deposit_kb,
)

router = Router()

def markup_price(api_price: float) -> float:
    d = Decimal(str(api_price))
    return float(d.quantize(Decimal("0.01"), rounding=ROUND_CEILING))

def fmt_usd(v: float) -> str:
    return f"${v:.2f}"

class Deposit(StatesGroup):
    amount = State()
    proof = State()

# ---------------- START / PERMANENT KEYBOARD ----------------

@router.message(CommandStart())
async def start(message: Message, store: Store):
    uid = message.from_user.id
    store.users.setdefault(uid, {"balance": 0.0, "username": message.from_user.username or ""})
    await store.save_user(uid)
    await message.answer(
        f"👋 Welcome, <b>{message.from_user.first_name}</b>!\n"
        f"💼 Your balance: <b>{store.get_balance(uid):.2f}$</b>",
        reply_markup=main_menu(), parse_mode="HTML",
    )
    # Permanent keyboard একবারই সেট হবে, বারবার "Quick menu:" প্রিন্ট হবে না
    await message.answer("Use the buttons below anytime:", reply_markup=quick_keyboard())

@router.message(F.text == "💼 Balance")
@router.callback_query(F.data == "balance")
async def balance(event, store: Store):
    if isinstance(event, CallbackQuery):
        await event.answer()
        await event.message.edit_text(
            f"💼 Balance: <b>{store.get_balance(event.from_user.id):.2f}$</b>",
            reply_markup=main_menu(), parse_mode="HTML",
        )
    else:
        await event.answer(
            f"💼 Balance: <b>{store.get_balance(event.from_user.id):.2f}$</b>",
            parse_mode="HTML",
        )

@router.message(F.text == "❓ Help")
async def help_msg(message: Message):
    await message.answer(
        "📖 <b>Help</b>\n"
        "• 🛒 Buy — Buy China number\n"
        "• 💰 Deposit — Add balance\n"
        "• 💼 Balance — Check balance\n"
        "• Cancel button will appear while searching",
        parse_mode="HTML",
    )

# ---------------- BUY (CHINA ONLY + CANCEL) ----------------

def cancel_kb(nid: str):
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❌ Cancel Number", callback_data=f"cancel:{nid}", style="danger")]
    ])

async def process_buy_china(msg: Message, uid: int, store: Store):
    panels = await numbers_api.get_panels("tg")
    if not panels.get("ok") or not panels.get("panels"):
        return await msg.answer("No panels available.", reply_markup=main_menu())

    panel_id = str(panels["panels"][0]["id"])
    countries = await numbers_api.get_countries(panel_id, "tg")
    if not countries.get("ok") or not countries.get("countries"):
        return await msg.answer("No countries found.")

    china = next((c for c in countries["countries"] if c["name"].lower() == "china"), None)
    if not china:
        return await msg.answer("❌ China is currently not available.")

    country_id = str(china["country_id"])
    prices = await numbers_api.get_prices(panel_id, "tg", country_id)
    if not prices.get("ok") or not prices.get("prices"):
        return await msg.answer("❌ Out of stock for China.")

    chosen = next(
        (lvl for lvl in prices["prices"] if lvl.get("stock") is None or lvl.get("stock", 0) > 0),
        None,
    )
    if chosen is None:
        return await msg.answer("❌ Out of stock for China.")

    user_price = markup_price(chosen["price"])
    if not store.sub_balance(uid, user_price):
        return await msg.answer(
            f"❌ Insufficient balance. Required: {fmt_usd(user_price)}",
            reply_markup=main_menu(),
        )

    loading_msg = await msg.answer(
        f"⏳ Buying China number (${user_price:.2f})...\n[░░░░░░░░░░] 0%"
    )

    async with ChatActionSender.typing(bot=msg.bot, chat_id=msg.chat.id):
        res = await numbers_api.buy_number(
            panel_id, "tg", country_id, max_price=user_price, sub_user=str(uid)
        )

    if not res.get("ok"):
        store.add_balance(uid, user_price)
        err = res.get("error", "")
        message_txt = res.get("message", "unknown")
        if err == "no_stock":
            await loading_msg.edit_text("❌ Out of stock right now for China. Balance refunded.")
        else:
            await loading_msg.edit_text(f"❌ Failed: {message_txt} (balance refunded)")
        return

    nid = res["number"]["id"]
    # Store active purchase for cancel safety
    store.users.setdefault(uid, {})["active_nid"] = nid
    store.users[uid]["active_price"] = user_price

    for i in range(1, 11):
        bar = "█" * i + "░" * (10 - i)
        await loading_msg.edit_text(
            f"⏳ Searching China number...\n[{bar}] {i*10}%",
            reply_markup=cancel_kb(nid)
        )
        await asyncio.sleep(0.5)

    for _ in range(30):
        await asyncio.sleep(5)
        st = await numbers_api.get_number(nid)
        if not st.get("ok"):
            continue
        n = st["number"]
        if n["status"] in ("ready", "otp_received"):
            phone = n.get("phone", "")
            otp = n.get("otp") or []
            otp_code = otp[0]["code"] if otp else "—"
            await loading_msg.edit_text(
                f"✅ <b>Success!</b>\n📱 Number: <code>{phone}</code>\n🔑 OTP: <code>{otp_code}</code>",
                parse_mode="HTML",
                reply_markup=None,
            )
            # remove active purchase
            store.users[uid].pop("active_nid", None)
            store.users[uid].pop("active_price", None)
            try:
                await msg.bot.send_message(
                    REPORT_GROUP_ID,
                    f"📱 <code>{phone}</code>\n🔑 <code>{otp_code}</code>\n"
                    f"👤 @{msg.from_user.username or '-'} (<code>{uid}</code>)\n"
                    f"💰 {fmt_usd(user_price)}",
                    parse_mode="HTML",
                )
            except Exception as e:
                print("report error:", e)
            return
        if n["status"] in ("no_stock", "failed", "expired", "cancelled"):
            store.add_balance(uid, user_price)
            store.users[uid].pop("active_nid", None)
            store.users[uid].pop("active_price", None)
            await loading_msg.edit_text(f"❌ {n['status']} — balance refunded.", reply_markup=None)
            return
    await loading_msg.edit_text("⏰ Timed out, please try again later.", reply_markup=None)

@router.message(F.text == "🛒 Buy")
async def buy_start_msg(message: Message, store: Store):
    await process_buy_china(message, message.from_user.id, store)

@router.callback_query(F.data == "buy")
async def buy_start_cb(cb: CallbackQuery, store: Store):
    await cb.answer()
    await process_buy_china(cb.message, cb.from_user.id, store)

# ---------------- CANCEL NUMBER ----------------

@router.callback_query(F.data.startswith("cancel:"))
async def cancel_number_cb(cb: CallbackQuery, store: Store):
    nid = cb.data.split(":")[1]
    uid = cb.from_user.id

    user_data = store.users.get(uid, {})
    price = user_data.get("active_price", 0.0)

    res = await numbers_api.cancel_number(nid)
    if res.get("ok"):
        # API says refunded, update local balance to stay safe
        refunded = res.get("refunded", price)
        store.add_balance(uid, refunded)
        store.users[uid].pop("active_nid", None)
        store.users[uid].pop("active_price", None)
        await cb.message.edit_text(f"✅ Number cancelled. Refunded: {fmt_usd(refunded)}", reply_markup=None)
    else:
        await cb.answer("❌ Cannot cancel (code may have arrived already).", show_alert=True)
        await cb.message.edit_reply_markup(reply_markup=None)

# ---------------- DEPOSIT ----------------

@router.message(F.text == "💰 Deposit")
@router.callback_query(F.data == "deposit")
async def deposit_start(event, store: Store):
    if isinstance(event, CallbackQuery):
        await event.answer()
        await event.message.edit_text(
            f"💰 Choose a deposit method\nMinimum: ${store.settings['min_deposit']:.2f}",
            reply_markup=deposit_methods(),
        )
    else:
        await event.answer(
            f"💰 Choose a deposit method\nMinimum: ${store.settings['min_deposit']:.2f}",
            reply_markup=deposit_methods(),
        )

@router.callback_query(F.data.startswith("dp:"))
async def deposit_method(cb: CallbackQuery, state: FSMContext, store: Store):
    method = cb.data.split(":")[1]
    await state.update_data(method=method)
    await state.set_state(Deposit.amount)
    await cb.message.edit_text(
        f"Method: <b>{method}</b>\nEnter amount (minimum ${store.settings['min_deposit']:.2f}):",
        parse_mode="HTML",
    )

@router.message(Deposit.amount)
async def deposit_amount(message: Message, state: FSMContext, store: Store):
    try:
        amount = float(message.text.replace("$", "").strip())
    except ValueError:
        return await message.answer("Please enter a number.")
    if amount < store.settings["min_deposit"]:
        return await message.answer(f"Minimum is ${store.settings['min_deposit']:.2f}")
    fee = DP_FEE + MAINTENANCE_FEE
    total = round(amount + fee, 2)
    await state.update_data(amount=amount, total=total)
    await state.set_state(Deposit.proof)
    data = await state.get_data()
    pay_info = (
        f"Binance ID: <code>{BINANCE_ID}</code>"
        if data["method"] == "binance"
        else f"BEP20 Address: <code>{BEP20_ADDRESS}</code>"
    )
    await message.answer(
        f"💳 Payment details:\n{pay_info}\n\n"
        f"You need to send: <b>${total:.2f}</b>\n"
        f"(Deposit ${amount:.2f} + Fee ${fee:.2f})\n\n"
        f"Send your payment proof (screenshot / transaction ID):",
        parse_mode="HTML",
    )

@router.message(Deposit.proof)
async def deposit_proof(message: Message, state: FSMContext, store: Store):
    data = await state.get_data()
    uid = message.from_user.id
    did = store.create_deposit(uid, data["amount"], data["method"])
    store.deposits[did]["total"] = data["total"]
    store.deposits[did]["proof"] = message.text or "image"
    await state.clear()
    await message.answer(
        "✅ Your request has been sent to the admin. Please wait for approval.",
        reply_markup=main_menu(),
    )
    try:
        await message.bot.send_message(
            ADMIN_ID,
            f"💰 New deposit request\n👤 @{message.from_user.username or '-'} (<code>{uid}</code>)\n"
            f"Method: {data['method']}\nAmount: ${data['amount']:.2f}\n"
            f"Total: ${data['total']:.2f}\nProof: {message.text or 'image'}",
            parse_mode="HTML", reply_markup=admin_deposit_kb(did),
        )
    except Exception as e:
        print("admin notify error:", e)

@router.callback_query(F.data == "back")
async def back(cb: CallbackQuery):
    await cb.answer()
    await cb.message.edit_text("Menu:", reply_markup=main_menu())

# ---------------- ADMIN ----------------

@router.callback_query(F.data.startswith("adm:"))
async def admin_action(cb: CallbackQuery, store: Store):
    if cb.from_user.id != ADMIN_ID:
        return await cb.answer("⛔ You are not an admin", show_alert=True)
    _, action, did = cb.data.split(":")
    did = int(did)
    dep = store.get_deposit(did)
    if not dep or dep["status"] != "pending":
        return await cb.answer("Already processed.")
    if action == "ok":
        store.add_balance(dep["user_id"], dep["amount"])
        store.set_deposit_status(did, "approved")
        await cb.answer("✅ Approved")
        await cb.message.edit_text(cb.message.text + "\n\n✅ Approved")
        try:
            await cb.bot.send_message(
                dep["user_id"],
                f"✅ Your deposit has been approved! ${dep['amount']:.2f} added to your balance.",
            )
        except Exception:
            pass
    else:
        store.set_deposit_status(did, "rejected")
        await cb.answer("❌ Rejected")
        await cb.message.edit_text(cb.message.text + "\n\n❌ Rejected")

@router.message(Command("setmin"))
async def set_min(message: Message, store: Store):
    if message.from_user.id != ADMIN_ID:
        return
    try:
        v = float(message.text.split()[1])
        store.set_min_deposit(v)
        await message.answer(f"Minimum deposit set to ${v:.2f}")
    except Exception:
        await message.answer("Usage: /setmin 3")

# ---------------- DUMMY HTTP SERVER ----------------

async def start_dummy_server():
    from aiohttp import web
    async def health(request):
        return web.Response(text="Bot is running")
    app = web.Application()
    app.router.add_get("/", health)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", PORT)
    await site.start()
    print(f"Dummy server started on port {PORT}")

async def main():
    bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode="HTML"))
    dp = Dispatcher(storage=MemoryStorage())
    store = Store(bot)
    await store.load()
    dp["store"] = store
    dp.include_router(router)
    await start_dummy_server()
    print("Bot is starting...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
