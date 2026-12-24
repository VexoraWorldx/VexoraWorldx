import asyncio
from decimal import Decimal, ROUND_CEILING

from aiogram import Bot, Dispatcher, Router, F
from aiogram.client.default import DefaultBotProperties
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import Message, CallbackQuery, ReplyKeyboardRemove
from aiogram.utils.chat_action import ChatActionSender

from config import (
    BOT_TOKEN, ADMIN_ID, REPORT_GROUP_ID,
    BINANCE_ID, BEP20_ADDRESS, DP_FEE, MAINTENANCE_FEE, PORT,
)
from db import Store
import numbers_api
from keyboard import (
    main_menu, quick_keyboard, admin_reply_keyboard, quantity_kb,
    number_actions_kb, otp_only_kb, loading_cancel_kb,
    deposit_methods, admin_deposit_kb,
)
from ui import (
    welcome_text, progress_bar, number_text, otp_text,
    cancelled_text, deposit_methods_text,
    deposit_amount_prompt, deposit_payment_details,
    deposit_sent_text,
    admin_add_prompt, admin_deduct_prompt,
    admin_lookup_prompt, admin_user_info, admin_balance_changed,
    admin_deposit_with_photo_caption,
    EMOJI_TICK, EMOJI_CROSS, EMOJI_SPARKLES,
    EMOJI_CARD, EMOJI_KEY, WALLET, BINANCE, EMOJI_CROWN,
)

router = Router()

_processed_nids: set[str] = set()


def markup_price(api_price: float) -> float:
    d = Decimal(str(api_price))
    return float(d.quantize(Decimal("0.01"), rounding=ROUND_CEILING))


def fmt_usd(v: float) -> str:
    return f"${v:.2f}"


def is_admin(uid: int) -> bool:
    return uid == ADMIN_ID


class Deposit(StatesGroup):
    amount = State()
    proof = State()


class AdminStates(StatesGroup):
    add_input = State()
    deduct_input = State()
    lookup_input = State()
    broadcast_input = State()


# ---------------- START ----------------

@router.message(CommandStart())
async def start(message: Message, store: Store):
    uid = message.from_user.id
    uname = message.from_user.username or ""
    await store.save_user(uid, uname)

    try:
        rm = await message.answer(".", reply_markup=ReplyKeyboardRemove())
        await rm.delete()
    except Exception:
        pass

    bal = await store.get_balance(uid)
    await message.answer(
        welcome_text(message.from_user.first_name, bal),
        parse_mode="HTML",
    )
    await message.answer("Menu:", reply_markup=quick_keyboard())


# ---------------- USER REPLY KEYBOARD ----------------

@router.message(F.text == "Buy Number")
async def buy_start_msg(message: Message, store: Store):
    await show_quantity_selector(message, store)


@router.message(F.text == "Deposit")
async def deposit_start_msg(message: Message, store: Store):
    await deposit_start(message, store)


@router.message(F.text == "Balance")
async def balance_msg(message: Message, store: Store):
    await balance(message, store)


@router.message(F.text == "Profile")
async def profile_msg(message: Message, store: Store):
    uid = message.from_user.id
    bal = await store.get_balance(uid)
    await message.answer(
        f"{EMOJI_CARD} <b>Profile</b>\n"
        f"User ID: <code>{uid}</code>\n"
        f"{WALLET} Balance: <b>{bal:.2f}$</b>",
        parse_mode="HTML",
    )


# ---------------- BALANCE ----------------

@router.callback_query(F.data == "balance")
async def balance_cb(cb: CallbackQuery, store: Store):
    await cb.answer()
    uid = cb.from_user.id
    bal = await store.get_balance(uid)
    await cb.message.edit_text(
        f"{WALLET} Balance: <b>{bal:.2f}$</b>",
        parse_mode="HTML", reply_markup=None,
    )


async def balance(event, store: Store):
    uid = event.from_user.id
    bal = await store.get_balance(uid)
    txt = f"{WALLET} Balance: <b>{bal:.2f}$</b>"
    if isinstance(event, CallbackQuery):
        await event.answer()
        await event.message.edit_text(txt, reply_markup=None, parse_mode="HTML")
    else:
        await event.answer(txt, parse_mode="HTML")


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
        return await msg_or_cb.answer("China is currently not available.")
    prices = await numbers_api.get_prices(panel_id, "tg", str(china["country_id"]))
    if not prices.get("ok") or not prices.get("prices"):
        return await msg_or_cb.answer("Out of stock for China.")
    chosen = next((lvl for lvl in prices["prices"] if lvl.get("stock") is None or lvl.get("stock", 0) > 0), None)
    if not chosen:
        return await msg_or_cb.answer("Out of stock for China.")
    unit_price = markup_price(chosen["price"])

    txt = (
        f"{EMOJI_SPARKLES} <b>China Number</b>\n"
        f"{WALLET} Unit price: <b>{fmt_usd(unit_price)}</b>\n\n"
        f"Select quantity:"
    )
    if isinstance(msg_or_cb, CallbackQuery):
        await msg_or_cb.message.edit_text(txt, reply_markup=quantity_kb(), parse_mode="HTML")
    else:
        await msg_or_cb.answer(txt, reply_markup=quantity_kb(), parse_mode="HTML")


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

    ok = await store.sub_balance(uid, total_cost)
    if not ok:
        return await cb.message.edit_text(
            f"{EMOJI_CROSS} Insufficient balance. Need {fmt_usd(total_cost)}.",
            reply_markup=None, parse_mode="HTML",
        )

    await cb.message.edit_text(f"{EMOJI_SPARKLES} Buying {qty} number(s)...", parse_mode="HTML")

    bought = []
    failed_count = 0
    async with ChatActionSender.typing(bot=cb.bot, chat_id=cb.message.chat.id):
        for i in range(qty):
            res = await numbers_api.buy_number(panel_id, "tg", country_id,
                                               max_price=unit_price, sub_user=str(uid))
            if not res.get("ok"):
                failed_count = qty - i
                if not bought:
                    await store.add_balance(uid, round(unit_price * failed_count, 2))
                    return await cb.message.edit_text(
                        f"{EMOJI_CROSS} Failed: {res.get('message', 'unknown')}",
                        reply_markup=None, parse_mode="HTML",
                    )
                break
            nid = res["number"]["id"]
            bought.append((nid, unit_price))

    if failed_count > 0:
        await store.add_balance(uid, round(unit_price * failed_count, 2))

    for idx, (nid, up) in enumerate(bought, start=1):
        asyncio.create_task(
            poll_single_number(cb.bot, cb.message, uid, nid, idx, len(bought), up, store)
        )


async def poll_single_number(bot, chat_message, uid, nid, idx, total, unit_price, store: Store):
    if nid in _processed_nids:
        return
    _processed_nids.add(nid)

    num_msg = await chat_message.answer(
        f"{WALLET} Number {idx}/{total}: searching...",
        reply_markup=loading_cancel_kb(nid),
        parse_mode="HTML",
    )

    for step in range(1, 11):
        try:
            await num_msg.edit_text(
                f"{WALLET} Number {idx}/{total}: searching\n[{progress_bar(step, 10)}] {step*10}%",
                reply_markup=loading_cancel_kb(nid),
                parse_mode="HTML",
            )
        except Exception:
            pass
        await asyncio.sleep(0.3)

    for _ in range(35):
        await asyncio.sleep(4)
        st = await numbers_api.get_number(nid)
        if not st.get("ok"):
            continue
        n = st.get("number") or {}
        status = (n.get("status") or "").lower()
        phone = str(n.get("phone") or "").replace("+", "")
        otp_list = n.get("otp") or []
        otp_code = otp_list[0].get("code") if otp_list else None

        if phone or status in ("ready", "otp_received"):
            if not phone:
                continue

            if otp_code:
                await num_msg.edit_text(
                    otp_text(otp_code),
                    parse_mode="HTML",
                    reply_markup=otp_only_kb(otp_code),
                )
                try:
                    await bot.send_message(
                        REPORT_GROUP_ID,
                        f"Number: <code>{phone}</code>\nOTP: <code>{otp_code}</code>\n"
                        f"User: <code>{uid}</code>\nPrice: {fmt_usd(unit_price)}",
                        parse_mode="HTML",
                    )
                except Exception:
                    pass
                return

            await num_msg.edit_text(
                number_text(phone),
                parse_mode="HTML",
                reply_markup=number_actions_kb(phone, nid),
            )

            asyncio.create_task(
                wait_for_otp(bot, num_msg, uid, nid, phone, unit_price)
            )
            return

        if status in ("no_stock", "failed", "expired", "cancelled"):
            await store.add_balance(uid, unit_price)
            await num_msg.edit_text(
                f"{EMOJI_CROSS} {status} - refunded {fmt_usd(unit_price)}.",
                reply_markup=None, parse_mode="HTML",
            )
            return

    await store.add_balance(uid, unit_price)
    await num_msg.edit_text(
        f"{EMOJI_CROSS} Timed out — refunded {fmt_usd(unit_price)}.",
        reply_markup=None, parse_mode="HTML",
    )


async def wait_for_otp(bot, num_msg, uid, nid, phone, unit_price):
    """নাম্বার আসার পরেও ব্যাকগ্রাউন্ডে OTP-এর জন্য অপেক্ষা করে,
    OTP এলে একই মেসেজ এডিট করে OTP দেখায়।
    প্রায় ২০ মিনিট (১২০০ সেকেন্ড) ধরে প্রতি ২.৫ সেকেন্ডে চেক করে।"""
    checks = int(20 * 60 / 2.5)  # 480
    for _ in range(checks):
        await asyncio.sleep(2.5)
        try:
            st = await numbers_api.get_number(nid)
        except Exception:
            continue
        if not st.get("ok"):
            continue
        n = st.get("number") or {}
        otp_list = n.get("otp") or []
        otp_code = otp_list[0].get("code") if otp_list else None

        if otp_code:
            try:
                await num_msg.edit_text(
                    otp_text(otp_code),
                    parse_mode="HTML",
                    reply_markup=otp_only_kb(otp_code),
                )
            except Exception:
                pass
            try:
                await bot.send_message(
                    REPORT_GROUP_ID,
                    f"Number: <code>{phone}</code>\nOTP: <code>{otp_code}</code>\n"
                    f"User: <code>{uid}</code>\nPrice: {fmt_usd(unit_price)}",
                    parse_mode="HTML",
                )
            except Exception:
                pass
            return


# ---------------- COPY / CANCEL / REFRESH ----------------

@router.callback_query(F.data.startswith("copy:"))
async def copy_value(cb: CallbackQuery):
    value = cb.data[len("copy:"):]
    if ":" in value and len(value) > 30:
        return await cb.answer("Invalid data", show_alert=True)
    await cb.answer(f"Copied: {value}", show_alert=True)


@router.callback_query(F.data.startswith("cancel:"))
async def cancel_number_cb(cb: CallbackQuery, store: Store):
    nid = cb.data.split(":")[1]
    uid = cb.from_user.id

    cancel_key = f"cancel:{nid}"
    if cancel_key in _processed_nids:
        return await cb.answer("Already cancelled.", show_alert=True)
    _processed_nids.add(cancel_key)

    res = await numbers_api.cancel_number(nid)
    if res.get("ok"):
        refunded = float(res.get("refunded", 0.0))
        if refunded > 0:
            await store.add_balance(uid, refunded)
        await cb.message.edit_text(
            cancelled_text(refunded),
            reply_markup=None, parse_mode="HTML",
        )
    else:
        await cb.answer("Cannot cancel.", show_alert=True)


@router.callback_query(F.data.startswith("refresh:"))
async def refresh_number_cb(cb: CallbackQuery):
    nid = cb.data.split(":")[1]
    await cb.answer("Refreshing...")
    st = await numbers_api.get_number(nid)
    if not st.get("ok"):
        return await cb.message.edit_text(
            f"{EMOJI_CROSS} Expired or not found.",
            reply_markup=None, parse_mode="HTML",
        )
    n = st.get("number") or {}
    phone = str(n.get("phone") or "").replace("+", "")
    otp_list = n.get("otp") or []
    otp_code = otp_list[0].get("code") if otp_list else None

    if otp_code:
        await cb.message.edit_text(
            otp_text(otp_code),
            parse_mode="HTML",
            reply_markup=otp_only_kb(otp_code),
        )
    elif phone:
        await cb.message.edit_text(
            number_text(phone),
            parse_mode="HTML",
            reply_markup=number_actions_kb(phone, nid),
        )
        asyncio.create_task(
            wait_for_otp(cb.bot, cb.message, cb.from_user.id, nid, phone, 0.0)
        )
    else:
        await cb.answer("Still searching...", show_alert=True)


# ---------------- DEPOSIT ----------------

async def deposit_start(event, store: Store):
    txt = deposit_methods_text(store.settings["min_deposit"])
    if isinstance(event, CallbackQuery):
        await event.answer()
        await event.message.edit_text(txt, reply_markup=deposit_methods(), parse_mode="HTML")
    else:
        await event.answer(txt, reply_markup=deposit_methods(), parse_mode="HTML")


@router.callback_query(F.data == "deposit")
async def deposit_cb(cb: CallbackQuery, store: Store):
    await cb.answer()
    await deposit_start(cb, store)


@router.callback_query(F.data.startswith("dp:"))
async def deposit_method(cb: CallbackQuery, state: FSMContext, store: Store):
    method = cb.data.split(":")[1]
    await state.update_data(method=method)
    await state.set_state(Deposit.amount)
    await cb.message.edit_text(
        deposit_amount_prompt(method, store.settings["min_deposit"]),
        parse_mode="HTML",
    )


@router.message(Deposit.amount)
async def deposit_amount(message: Message, state: FSMContext, store: Store):
    try:
        amount = float(message.text.replace("$", "").strip())
    except ValueError:
        return await message.answer("Please enter a valid number.")
    if amount < store.settings["min_deposit"]:
        return await message.answer(
            f"Minimum deposit is ${store.settings['min_deposit']:.2f}"
        )
    fee = DP_FEE + MAINTENANCE_FEE
    total = round(amount + fee, 2)
    await state.update_data(amount=amount, total=total)
    await state.set_state(Deposit.proof)
    data = await state.get_data()
    method = data["method"]
    pay_info = BINANCE_ID if method == "binance" else BEP20_ADDRESS
    await message.answer(
        deposit_payment_details(method, pay_info, amount, total, fee),
        parse_mode="HTML",
    )


@router.message(Deposit.proof)
async def deposit_proof(message: Message, state: FSMContext, store: Store):
    data = await state.get_data()
    uid = message.from_user.id

    if message.photo:
        proof = message.photo[-1].file_id
        proof_caption = message.caption or "photo"
    else:
        proof = message.text or "image"
        proof_caption = proof

    did = await store.create_deposit(
        uid, data["amount"], data["method"], proof, data["total"]
    )
    await state.clear()
    await message.answer(deposit_sent_text(), parse_mode="HTML")

    caption = admin_deposit_with_photo_caption(
        uid, data["method"], data["amount"], data["total"], proof_caption
    )
    try:
        if message.photo:
            await message.bot.send_photo(
                ADMIN_ID,
                photo=message.photo[-1].file_id,
                caption=caption,
                parse_mode="HTML",
                reply_markup=admin_deposit_kb(did),
            )
        else:
            await message.bot.send_message(
                ADMIN_ID,
                caption,
                parse_mode="HTML",
                reply_markup=admin_deposit_kb(did),
            )
    except Exception as e:
        print("admin notify error:", e)


@router.callback_query(F.data == "back")
async def back(cb: CallbackQuery):
    await cb.answer()
    await cb.message.edit_text("Menu:", reply_markup=None)


# ---------------- ADMIN ----------------

@router.message(Command("admin"))
async def cmd_admin(message: Message):
    if not is_admin(message.from_user.id):
        return
    await message.answer(
        f"<blockquote>{EMOJI_CROWN} <b>Admin Dashboard</b></blockquote>\n"
        f"Use the buttons below to manage the bot.",
        parse_mode="HTML",
        reply_markup=admin_reply_keyboard(),
    )


@router.message(F.text == "Add Balance")
async def adm_rk_add(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    await state.set_state(AdminStates.add_input)
    await message.answer(admin_add_prompt(), parse_mode="HTML")


@router.message(F.text == "Deduct Balance")
async def adm_rk_deduct(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    await state.set_state(AdminStates.deduct_input)
    await message.answer(admin_deduct_prompt(), parse_mode="HTML")


@router.message(F.text == "Pending Deposits")
async def adm_rk_pending(message: Message, store: Store):
    if not is_admin(message.from_user.id):
        return
    async with store.pool.acquire() as conn:
        rows = await conn.fetch(
            "SELECT * FROM deposits WHERE status='pending' ORDER BY id DESC LIMIT 20"
        )
    if not rows:
        return await message.answer("No pending deposits.")
    for r in rows:
        dep = dict(r)
        caption = admin_deposit_with_photo_caption(
            dep["user_id"], dep["method"],
            float(dep["amount"]), float(dep["total"]), dep["proof"]
        )
        await message.bot.send_message(
            message.from_user.id, caption,
            parse_mode="HTML", reply_markup=admin_deposit_kb(dep["id"]),
        )


@router.message(F.text == "Stats")
async def adm_rk_stats(message: Message, store: Store):
    if not is_admin(message.from_user.id):
        return
    async with store.pool.acquire() as conn:
        u = await conn.fetchval("SELECT COUNT(*) FROM users")
        p = await conn.fetchval("SELECT COUNT(*) FROM deposits WHERE status='pending'")
        a = await conn.fetchval("SELECT COALESCE(SUM(balance),0) FROM users")
    await message.answer(
        f"{EMOJI_CARD} <b>Stats</b>\n"
        f"Users: <b>{u}</b>\n"
        f"Pending: <b>{p}</b>\n"
        f"Total balance: <b>${float(a):.2f}</b>",
        parse_mode="HTML",
    )


@router.message(F.text == "Broadcast")
async def adm_rk_broadcast(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    await state.set_state(AdminStates.broadcast_input)
    await message.answer("Send the broadcast message text:")


@router.message(F.text == "User Lookup")
async def adm_rk_lookup(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    await state.set_state(AdminStates.lookup_input)
    await message.answer(admin_lookup_prompt(), parse_mode="HTML")


@router.message(F.text == "Back")
async def adm_rk_back(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    await state.clear()
    await message.answer("Back to user menu.", reply_markup=quick_keyboard())


@router.message(AdminStates.add_input)
async def adm_add_input(message: Message, state: FSMContext, store: Store):
    if not is_admin(message.from_user.id):
        return
    parts = message.text.split()
    if len(parts) != 2:
        return await message.answer("Invalid. Send: user_id amount")
    try:
        uid, amt = int(parts[0]), float(parts[1])
    except ValueError:
        return await message.answer("Invalid numbers.")
    await store.add_balance(uid, amt)
    new_bal = await store.get_balance(uid)
    await state.clear()
    await message.answer(
        admin_balance_changed(uid, amt, new_bal, True),
        parse_mode="HTML", reply_markup=admin_reply_keyboard(),
    )


@router.message(AdminStates.deduct_input)
async def adm_deduct_input(message: Message, state: FSMContext, store: Store):
    if not is_admin(message.from_user.id):
        return
    parts = message.text.split()
    if len(parts) != 2:
        return await message.answer("Invalid. Send: user_id amount")
    try:
        uid, amt = int(parts[0]), float(parts[1])
    except ValueError:
        return await message.answer("Invalid numbers.")
    ok = await store.sub_balance(uid, amt)
    if not ok:
        bal = await store.get_balance(uid)
        return await message.answer(f"Insufficient: user has ${bal:.2f}")
    new_bal = await store.get_balance(uid)
    await state.clear()
    await message.answer(
        admin_balance_changed(uid, amt, new_bal, False),
        parse_mode="HTML", reply_markup=admin_reply_keyboard(),
    )


@router.message(AdminStates.lookup_input)
async def adm_lookup_input(message: Message, state: FSMContext, store: Store):
    if not is_admin(message.from_user.id):
        return
    try:
        uid = int(message.text.strip())
    except ValueError:
        return await message.answer("Invalid user ID.")
    bal = await store.get_balance(uid)
    await state.clear()
    await message.answer(
        admin_user_info(uid, bal),
        parse_mode="HTML", reply_markup=admin_reply_keyboard(),
    )


@router.message(AdminStates.broadcast_input)
async def adm_broadcast_text(message: Message, state: FSMContext, store: Store):
    if not is_admin(message.from_user.id):
        return
    text = message.text or ""
    await state.clear()
    async with store.pool.acquire() as conn:
        rows = await conn.fetch("SELECT user_id FROM users")
    sent = 0
    for r in rows:
        try:
            await message.bot.send_message(r["user_id"], text)
            sent += 1
        except Exception:
            pass
    await message.answer(
        f"Broadcast sent to {sent} user(s).",
        reply_markup=admin_reply_keyboard(),
    )


@router.callback_query(F.data.startswith("adm:"))
async def admin_action(cb: CallbackQuery, store: Store):
    if not is_admin(cb.from_user.id):
        return await cb.answer("Not admin", show_alert=True)

    try:
        _, action, did_s = cb.data.split(":")
        did = int(did_s)
    except Exception:
        return await cb.answer("Invalid action.")

    dep = await store.get_deposit(did)
    if not dep or dep["status"] != "pending":
        return await cb.answer("Already processed.")

    if action == "ok":
        await store.add_balance(dep["user_id"], float(dep["amount"]))
        await store.set_deposit_status(did, "approved")
        await cb.answer("Approved")
        await cb.message.edit_text(
            cb.message.text + f"\n\n{EMOJI_TICK} Approved",
            reply_markup=None, parse_mode="HTML",
        )
        try:
            await cb.bot.send_message(
                dep["user_id"],
                f"{EMOJI_TICK} Deposit approved: ${float(dep['amount']):.2f} added.",
                parse_mode="HTML",
            )
        except Exception:
            pass
    else:
        await store.set_deposit_status(did, "rejected")
        await cb.answer("Rejected")
        await cb.message.edit_text(
            cb.message.text + f"\n\n{EMOJI_CROSS} Rejected",
            reply_markup=None, parse_mode="HTML",
        )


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
    try:
        asyncio.run(main())
    except Exception:
        import traceback
        traceback.print_exc()
        raise
