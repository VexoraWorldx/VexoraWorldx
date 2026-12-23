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
    main_menu, quick_keyboard, quantity_kb,
    number_actions_kb, otp_only_kb, loading_cancel_kb,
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

# ---------------- START / PERSISTENT KEYBOARD ----------------

@router.message(CommandStart())
async def start(message: Message, store: Store):
    uid = message.from_user.id
    store.users.setdefault(uid, {"balance": 0.0, "username": message.from_user.username or ""})
    await store.save_user(uid)
    await message.answer(
        f"👋 Welcome, <b>{message.from_user.first_name}</b>!\n"
        f"<tg-emoji emoji-id=\"5368324170671202286\">✨</tg-emoji> "
        f"Your balance: <b>{store.get_balance(uid):.2f}$</b>",
        reply_markup=main_menu(), parse_mode="HTML",
    )
    await message.answer("Quick menu is always available below:", reply_markup=quick_keyboard())

@router.message(F.text == "💼 Balance")
@router.callback_query(F.data == "balance")
async def balance(event, store: Store):
    uid = event.from_user.id
    txt = f"💼 Balance: <b>{store.get_balance(uid):.2f}$</b>"
    if isinstance(event, CallbackQuery):
        await event.answer()
        await event.message.edit_text(txt, reply_markup=main_menu(), parse_mode="HTML")
    else:
        await event.answer(txt, parse_mode="HTML")

@router.message(F.text == "❓ Help")
async def help_msg(message: Message):
    await message.answer(
        "📖 <b>Help</b>\n"
        "• 🛒 Buy — Buy China numbers (choose quantity)\n"
        "• 💰 Deposit — Add balance\n"
        "• 💼 Balance — Check balance\n"
        "• Tap the number/OTP button to copy.",
        parse_mode="HTML",
    )

# ---------------- BUY FLOW ----------------

async def show_quantity_selector(msg_or_cb, store: Store):
    panels = await numbers_api.get_panels("tg")
    if not panels.get("ok") or not panels.get("panels"):
        return await msg_or_cb.answer("No panels available.")
    panel_id = str(panels["panels"][0]["id"])
    countries = await numbers_api.get_countries(panel_id, "tg")
    if not countries.get("ok") or not countries.get("countries"):
        return await msg_or_cb.answer("No countries found.")
    china = next((c for c in countries["countries"] if c["name"].lower() == "china"), None)
    if not china:
        return await msg_or_cb.answer("❌ China is currently not available.")
    prices = await numbers_api.get_prices(panel_id, "tg", str(china["country_id"]))
    if not prices.get("ok") or not prices.get("prices"):
        return await msg_or_cb.answer("❌ Out of stock for China.")
    chosen = next((lvl for lvl in prices["prices"] if lvl.get("stock") is None or lvl.get("stock", 0) > 0), None)
    if not chosen:
        return await msg_or_cb.answer("❌ Out of stock for China.")
    unit_price = markup_price(chosen["price"])

    txt = (
        f"🇨🇳 <b>China Number</b>\n"
        f"Unit price: <b>{fmt_usd(unit_price)}</b>\n"
        f"How many numbers do you want to buy?"
    )
    if isinstance(msg_or_cb, CallbackQuery):
        await msg_or_cb.message.edit_text(txt, reply_markup=quantity_kb(), parse_mode="HTML")
    else:
        await msg_or_cb.answer(txt, reply_markup=quantity_kb(), parse_mode="HTML")

@router.message(F.text == "🛒 Buy")
async def buy_start_msg(message: Message, store: Store):
    await show_quantity_selector(message, store)

@router.callback_query(F.data == "buy")
async def buy_start_cb(cb: CallbackQuery, store: Store):
    await cb.answer()
    await show_quantity_selector(cb, store)

@router.callback_query(F.data.startswith("qty:"))
async def qty_selected(cb: CallbackQuery, store: Store):
    await cb.answer()
    qty = int(cb.data.split(":")[1])
    uid = cb.from_user.id

    panels = await numbers_api.get_panels("tg")
    panel_id = str(panels["panels"][0]["id"])
    countries = await numbers_api.get_countries(panel_id, "tg")
    china = next((c for c in countries["countries"] if c["name"].lower() == "china"), None)
    country_id = str(china["country_id"])
    prices = await numbers_api.get_prices(panel_id, "tg", country_id)
    chosen = next((lvl for lvl in prices["prices"] if lvl.get("stock") is None or lvl.get("stock", 0) > 0), None)
    unit_price = markup_price(chosen["price"])
    total_cost = round(unit_price * qty, 2)

    if not store.sub_balance(uid, total_cost):
        return await cb.message.edit_text(
            f"❌ Insufficient balance. Need {fmt_usd(total_cost)} for {qty} number(s).",
            reply_markup=main_menu(),
        )

    loading_msg = await cb.message.edit_text(
        f"⏳ Buying {qty} China number(s)...\n[░░░░░░░░░░] 0%"
    )

    bought_ids = []
    async with ChatActionSender.typing(bot=cb.bot, chat_id=cb.message.chat.id):
        for i in range(qty):
            res = await numbers_api.buy_number(panel_id, "tg", country_id, max_price=unit_price, sub_user=str(uid))
            if not res.get("ok"):
                store.add_balance(uid, round(unit_price * (qty - i), 2))
                if not bought_ids:
                    return await loading_msg.edit_text(f"❌ Failed: {res.get('message', 'unknown')}")
                break
            nid = res["number"]["id"]
            bought_ids.append(nid)
            # Store per-number price for cancel refund
            store.users.setdefault(uid, {})[f"price_{nid}"] = unit_price

    for step in range(1, 11):
        bar = "█" * step + "░" * (10 - step)
        await loading_msg.edit_text(f"⏳ Searching {len(bought_ids)} number(s)...\n[{bar}] {step*10}%")
        await asyncio.sleep(0.35)

    # Spawn per-number handler tasks so they run independently and send separate messages
    for idx, nid in enumerate(bought_ids, start=1):
        asyncio.create_task(poll_single_number(cb.bot, cb.message, uid, nid, idx, len(bought_ids), unit_price, store))

    await loading_msg.edit_text(
        f"✅ Request sent for {len(bought_ids)} number(s). Each will appear in a separate message.",
        reply_markup=main_menu(),
    )

async def poll_single_number(bot, chat_message, uid, nid, idx, total, unit_price, store: Store):
    num_msg = await chat_message.answer(
        f"⏳ Number {idx}/{total}: Searching...\n[░░░░░░░░░░] 0%",
        reply_markup=loading_cancel_kb(nid),
    )
    # animated bar before first poll
    for step in range(1, 11):
        bar = "█" * step + "░" * (10 - step)
        try:
            await num_msg.edit_text(
                f"⏳ Number {idx}/{total}: Searching...\n[{bar}] {step*10}%",
                reply_markup=loading_cancel_kb(nid),
            )
        except Exception:
            pass
        await asyncio.sleep(0.3)

    for _ in range(35):
        await asyncio.sleep(4)
        st = await numbers_api.get_number(nid)
        if not st.get("ok"):
            continue
        n = st["number"]
        status = n["status"]

        if status in ("ready", "otp_received"):
            phone = str(n.get("phone", "")).replace("+", "")
            otp_list = n.get("otp") or []
            otp_code = otp_list[0]["code"] if otp_list else None

            if otp_code:
                await num_msg.edit_text(
                    f"✅ <b>Success!</b>\n"
                    f"Number : <b>{phone}</b>\n"
                    f"OTP : <b>{otp_code}</b>",
                    parse_mode="HTML",
                    reply_markup=otp_only_kb(otp_code),
                )
                try:
                    await bot.send_message(
                        REPORT_GROUP_ID,
                        f"📱 <code>{phone}</code>\n🔑 <code>{otp_code}</code>\n"
                        f"👤 <code>{uid}</code>\n💰 {fmt_usd(unit_price)}",
                        parse_mode="HTML",
                    )
                except Exception:
                    pass
                return
            else:
                await num_msg.edit_text(
                    f"✅ <b>Success!</b>\n"
                    f"Number : <b>{phone}</b>",
                    parse_mode="HTML",
                    reply_markup=number_actions_kb(phone, nid),
                )
                return
        elif status in ("no_stock", "failed", "expired", "cancelled"):
            price = store.users.get(uid, {}).get(f"price_{nid}", unit_price)
            store.add_balance(uid, price)
            await num_msg.edit_text(
                f"❌ {status} — refunded {fmt_usd(price)}.",
                reply_markup=main_menu(),
            )
            return

    await num_msg.edit_text("⏰ Timed out for this number.", reply_markup=main_menu())

# ---------------- COPY / CANCEL / REFRESH ----------------

@router.callback_query(F.data.startswith("copy:"))
async def copy_value(cb: CallbackQuery):
    value = cb.data.split(":", 1)[1]
    await cb.answer(f"📋 Copied: {value}", show_alert=True)

@router.callback_query(F.data.startswith("cancel:"))
async def cancel_number_cb(cb: CallbackQuery, store: Store):
    nid = cb.data.split(":")[1]
    uid = cb.from_user.id
    price = store.users.get(uid, {}).get(f"price_{nid}", 0.0)

    res = await numbers_api.cancel_number(nid)
    if res.get("ok"):
        refunded = res.get("refunded", price)
        if refunded:
            store.add_balance(uid, refunded)
        await cb.message.edit_text(
            f"✅ Number cancelled.\nRefunded: <b>{fmt_usd(refunded)}</b>",
            parse_mode="HTML",
            reply_markup=main_menu(),
        )
    else:
        await cb.answer("❌ Cannot cancel (code may already have arrived).", show_alert=True)

@router.callback_query(F.data.startswith("refresh:"))
async def refresh_number_cb(cb: CallbackQuery):
    nid = cb.data.split(":")[1]
    await cb.answer("🔄 Refreshing...")
    st = await numbers_api.get_number(nid)
    if not st.get("ok"):
        return await cb.message.edit_text("❌ Number expired or not found.", reply_markup=main_menu())
    n = st["number"]
    phone = str(n.get("phone", "")).replace("+", "")
    otp_list = n.get("otp") or []
    otp_code = otp_list[0]["code"] if otp_list else None

    if otp_code:
        await cb.message.edit_text(
            f"✅ <b>Success!</b>\nNumber : <b>{phone}</b>\nOTP : <b>{otp_code}</b>",
            parse_mode="HTML",
            reply_markup=otp_only_kb(otp_code),
        )
    elif phone:
        await cb.message.edit_text(
            f"✅ <b>Success!</b>\nNumber : <b>{phone}</b>",
            parse_mode="HTML",
            reply_markup=number_actions_kb(phone, nid),
        )
    else:
        await cb.answer("⏳ Still searching...", show_alert=True)

# ---------------- DEPOSIT ----------------

@router.message(F.text == "💰 Deposit")
@router.callback_query(F.data == "deposit")
async def deposit_start(event, store: Store):
    txt = f"💰 Choose a deposit method\nMinimum: ${store.settings['min_deposit']:.2f}"
    if isinstance(event, CallbackQuery):
        await event.answer()
        await event.message.edit_text(txt, reply_markup=deposit_methods())
    else:
        await event.answer(txt, reply_markup=deposit_methods())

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
        await store.save_user(dep["user_id"])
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
