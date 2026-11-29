"""Lavash — Telegram bot (aiogram 3), 3 til: uz / ru / en.

Bot o'zi bazaga tegmaydi: hamma narsa backend REST API orqali bajariladi.
Til tanlovi FSM xotirasida saqlanadi va backendga Accept-Language sifatida yuboriladi
(shuning uchun taom nomlari va xato xabarlari ham tanlangan tilda keladi).

Ishga tushirish:  python bot.py   (bot/.env faylidan o'qiydi)
"""
import asyncio
import html
import logging
import os

import httpx
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    CallbackQuery,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)
from aiogram.utils.keyboard import InlineKeyboardBuilder

load_dotenv()  # bot/.env faylidan o'qiydi

BOT_TOKEN = os.environ["BOT_TOKEN"]
API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")
BOT_SECRET = os.environ["BOT_SECRET"]

router = Router()


class Reg(StatesGroup):
    phone = State()


class Checkout(StatesGroup):
    address = State()
    payment = State()
    confirm = State()


# ---------------- Tarjimalar ----------------
TX = {
    "uz": {
        "choose_lang": "🌐 Tilni tanlang",
        "ask_phone": "Salom! 🌯 <b>Akcha Burger</b> botiga xush kelibsiz.\nBuyurtma berish uchun telefon raqamingizni yuboring:",
        "send_phone": "📱 Raqamni yuborish",
        "phone_hint": "Pastdagi «📱 Raqamni yuborish» tugmasini bosing.",
        "wrong_contact": "Iltimos, o'zingizning raqamingizni yuboring (tugma orqali).",
        "phone_ok": "Rahmat! Endi buyurtma berishingiz mumkin.",
        "welcome": "Xush kelibsiz! Nimadan boshlaymiz?",
        "need_start": "Avval /start bosing.",
        "btn_menu": "🍽 Menyu", "btn_cart": "🛒 Savat", "btn_orders": "📦 Buyurtmalarim",
        "btn_branches": "📍 Filiallar", "btn_lang": "🌐 Til",
        "choose_cat": "Kategoriyani tanlang:", "add_hint": "Qo'shish uchun taomni bosing:",
        "back": "⬅️ Orqaga", "added": "Savatga qo'shildi ✅ (jami {n} ta)",
        "cart_empty": "Savat bo'sh. «🍽 Menyu» dan taom tanlang.",
        "cart_title": "🛒 <b>Savatingiz</b>",
        "food": "Taomlar", "delivery": "Yetkazib berish", "total": "Jami",
        "checkout": "✅ Buyurtma berish", "clear": "🗑 Tozalash", "cleared": "Savat tozalandi.",
        "empty_alert": "Savat bo'sh", "min_order": "Minimal buyurtma: {a}",
        "ask_address": "Manzilni yozing (ko'cha, uy, mo'ljal) yoki lokatsiyani yuboring:",
        "send_loc": "📍 Lokatsiyani yuborish", "cancel": "❌ Bekor qilish",
        "canceled": "Bekor qilindi.", "addr_short": "Manzil juda qisqa, batafsilroq yozing.",
        "loc_prefix": "Lokatsiya", "addr_ok": "Manzil qabul qilindi.",
        "choose_pay": "To'lov turini tanlang:\n💳 Karta — faqat kuryerdagi terminal orqali yechib olinadi.", "cash": "💵 Naqd", "card": "💳 Karta (terminal orqali)",
        "review": "Buyurtma tayyor. Tekshiring:", "pay_label": "To'lov",
        "confirm": "✅ Tasdiqlash", "order_aborted": "Buyurtma bekor qilindi.",
        "main_menu": "Bosh menyu:", "down": "Xizmat vaqtincha ishlamayapti, keyinroq urinib ko'ring.",
        "order_ok": "✅ Buyurtma <b>#{id}</b> qabul qilindi!", "soon": "Tez orada operator siz bilan bog'lanadi.",
        "no_orders": "Hali buyurtmalar yo'q.", "err": "Xatolik",
        "st_new": "Yangi", "st_cooking": "Tayyorlanmoqda", "st_delivering": "Yo'lda",
        "st_done": "Yetkazildi", "st_cancelled": "Bekor qilindi",
        "help": "/start — boshlash\nMenyudan taom tanlang, savatga qo'shing va buyurtma bering.",
        "bot_comment": "Telegram bot orqali", "currency": "so'm",
    },
    "ru": {
        "choose_lang": "🌐 Выберите язык",
        "ask_phone": "Привет! 🌯 Добро пожаловать в бот <b>Акча Бургер</b>.\nДля заказа отправьте свой номер телефона:",
        "send_phone": "📱 Отправить номер",
        "phone_hint": "Нажмите кнопку «📱 Отправить номер» внизу.",
        "wrong_contact": "Пожалуйста, отправьте свой собственный номер (кнопкой).",
        "phone_ok": "Спасибо! Теперь можно оформить заказ.",
        "welcome": "Добро пожаловать! С чего начнём?",
        "need_start": "Сначала нажмите /start.",
        "btn_menu": "🍽 Меню", "btn_cart": "🛒 Корзина", "btn_orders": "📦 Мои заказы",
        "btn_branches": "📍 Филиалы", "btn_lang": "🌐 Язык",
        "choose_cat": "Выберите категорию:", "add_hint": "Нажмите на блюдо, чтобы добавить:",
        "back": "⬅️ Назад", "added": "Добавлено в корзину ✅ (всего {n} шт.)",
        "cart_empty": "Корзина пуста. Выберите блюдо в «🍽 Меню».",
        "cart_title": "🛒 <b>Ваша корзина</b>",
        "food": "Блюда", "delivery": "Доставка", "total": "Итого",
        "checkout": "✅ Оформить заказ", "clear": "🗑 Очистить", "cleared": "Корзина очищена.",
        "empty_alert": "Корзина пуста", "min_order": "Минимальный заказ: {a}",
        "ask_address": "Напишите адрес (улица, дом, ориентир) или отправьте геолокацию:",
        "send_loc": "📍 Отправить геолокацию", "cancel": "❌ Отмена",
        "canceled": "Отменено.", "addr_short": "Адрес слишком короткий, напишите подробнее.",
        "loc_prefix": "Геолокация", "addr_ok": "Адрес принят.",
        "choose_pay": "Выберите способ оплаты:\n💳 Карта — списывается только через терминал курьера.", "cash": "💵 Наличные", "card": "💳 Карта (через терминал)",
        "review": "Заказ готов. Проверьте:", "pay_label": "Оплата",
        "confirm": "✅ Подтвердить", "order_aborted": "Заказ отменён.",
        "main_menu": "Главное меню:", "down": "Сервис временно недоступен, попробуйте позже.",
        "order_ok": "✅ Заказ <b>№{id}</b> принят!", "soon": "Скоро с вами свяжется оператор.",
        "no_orders": "Заказов пока нет.", "err": "Ошибка",
        "st_new": "Новый", "st_cooking": "Готовится", "st_delivering": "В пути",
        "st_done": "Доставлен", "st_cancelled": "Отменён",
        "help": "/start — начать\nВыберите блюдо в меню, добавьте в корзину и оформите заказ.",
        "bot_comment": "Через Telegram-бот", "currency": "сум",
    },
    "en": {
        "choose_lang": "🌐 Choose your language",
        "ask_phone": "Hi! 🌯 Welcome to the <b>Akcha Burger</b> bot.\nPlease share your phone number to place an order:",
        "send_phone": "📱 Share number",
        "phone_hint": "Please press the «📱 Share number» button below.",
        "wrong_contact": "Please share your own number (using the button).",
        "phone_ok": "Thanks! You can now place an order.",
        "welcome": "Welcome! Where shall we start?",
        "need_start": "Please press /start first.",
        "btn_menu": "🍽 Menu", "btn_cart": "🛒 Cart", "btn_orders": "📦 My orders",
        "btn_branches": "📍 Branches", "btn_lang": "🌐 Language",
        "choose_cat": "Choose a category:", "add_hint": "Tap an item to add it:",
        "back": "⬅️ Back", "added": "Added to cart ✅ (total {n})",
        "cart_empty": "Your cart is empty. Pick something from «🍽 Menu».",
        "cart_title": "🛒 <b>Your cart</b>",
        "food": "Items", "delivery": "Delivery", "total": "Total",
        "checkout": "✅ Place order", "clear": "🗑 Clear", "cleared": "Cart cleared.",
        "empty_alert": "Cart is empty", "min_order": "Minimum order: {a}",
        "ask_address": "Type your address (street, building, landmark) or share your location:",
        "send_loc": "📍 Share location", "cancel": "❌ Cancel",
        "canceled": "Cancelled.", "addr_short": "Address is too short, please add details.",
        "loc_prefix": "Location", "addr_ok": "Address received.",
        "choose_pay": "Choose a payment method:\n💳 Card — charged only on the courier's terminal.", "cash": "💵 Cash", "card": "💳 Card (via terminal)",
        "review": "Your order is ready. Please check:", "pay_label": "Payment",
        "confirm": "✅ Confirm", "order_aborted": "Order cancelled.",
        "main_menu": "Main menu:", "down": "Service is temporarily unavailable, please try again later.",
        "order_ok": "✅ Order <b>#{id}</b> has been placed!", "soon": "An operator will contact you shortly.",
        "no_orders": "No orders yet.", "err": "Error",
        "st_new": "New", "st_cooking": "Cooking", "st_delivering": "On the way",
        "st_done": "Delivered", "st_cancelled": "Cancelled",
        "help": "/start — begin\nPick items from the menu, add them to your cart and place an order.",
        "bot_comment": "Via Telegram bot", "currency": "UZS",
    },
}
LANGS = tuple(TX)


def tr(lang: str, key: str, **kw) -> str:
    text = TX.get(lang, TX["uz"]).get(key) or TX["uz"][key]
    return text.format(**kw) if kw else text


def every(key: str) -> set[str]:
    """Bir kalitning barcha tillardagi matnlari (reply-tugma bosilganini aniqlash uchun)."""
    return {TX[l][key] for l in LANGS}


async def get_lang(state: FSMContext) -> str:
    return (await state.get_data()).get("lang", "uz")


# ---------------- Yordamchilar ----------------
def money(n: int, lang: str) -> str:
    return f"{n:,}".replace(",", " ") + " " + tr(lang, "currency")


def esc(s) -> str:
    return html.escape(str(s))


async def api(method: str, path: str, lang: str = "uz", token: str | None = None, **kwargs) -> httpx.Response:
    headers = kwargs.pop("headers", {})
    headers["Accept-Language"] = lang
    if token:
        headers["Authorization"] = f"Bearer {token}"
    async with httpx.AsyncClient(base_url=API_URL, timeout=10) as client:
        return await client.request(method, path, headers=headers, **kwargs)


def main_kb(lang: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=tr(lang, "btn_menu")), KeyboardButton(text=tr(lang, "btn_cart"))],
            [KeyboardButton(text=tr(lang, "btn_orders")), KeyboardButton(text=tr(lang, "btn_branches"))],
            [KeyboardButton(text=tr(lang, "btn_lang"))],
        ],
        resize_keyboard=True,
    )


def lang_kb():
    kb = InlineKeyboardBuilder()
    kb.button(text="🇺🇿 O'zbekcha", callback_data="lang:uz")
    kb.button(text="🇷🇺 Русский", callback_data="lang:ru")
    kb.button(text="🇬🇧 English", callback_data="lang:en")
    kb.adjust(1)
    return kb.as_markup()


async def get_cart(state: FSMContext) -> dict[int, int]:
    data = await state.get_data()
    return {int(k): v for k, v in data.get("cart", {}).items()}


async def load_settings() -> dict:
    """Yetkazib berish narxi va minimal summa admin paneldan o'zgartiriladi."""
    try:
        r = await api("GET", "/api/settings")
        r.raise_for_status()
        return r.json()
    except httpx.HTTPError:
        return {"delivery_fee": 10_000, "min_order": 30_000}


async def load_products(lang: str) -> dict[int, dict]:
    r = await api("GET", "/api/products", lang)
    r.raise_for_status()
    return {p["id"]: p for p in r.json()}


async def user_token(state: FSMContext) -> str | None:
    """Backenddan shu foydalanuvchi uchun token olamiz (BOT_SECRET bilan)."""
    data = await state.get_data()
    r = await api(
        "POST", "/api/bot/auth",
        headers={"X-Bot-Secret": BOT_SECRET},
        json={"phone": data["phone"], "name": data.get("name", "Telegram")},
    )
    if r.status_code != 200:
        logging.error("bot/auth xatosi: %s %s", r.status_code, r.text)
        return None
    return r.json()["access_token"]


async def ask_phone(msg: Message, state: FSMContext, lang: str):
    await state.set_state(Reg.phone)
    kb = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=tr(lang, "send_phone"), request_contact=True)]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )
    await msg.answer(tr(lang, "ask_phone"), reply_markup=kb)


# ---------------- Boshlash, til, ro'yxatdan o'tish ----------------
@router.message(CommandStart())
async def start(msg: Message, state: FSMContext):
    data = await state.get_data()
    if "lang" not in data:
        await msg.answer("🌐 Tilni tanlang / Выберите язык / Choose your language", reply_markup=lang_kb())
        return
    lang = data["lang"]
    if data.get("phone"):
        await msg.answer(tr(lang, "welcome"), reply_markup=main_kb(lang))
    else:
        await ask_phone(msg, state, lang)


@router.message(F.text.in_(every("btn_lang")))
async def change_lang(msg: Message):
    await msg.answer("🌐 Tilni tanlang / Выберите язык / Choose your language", reply_markup=lang_kb())


@router.callback_query(F.data.startswith("lang:"))
async def set_lang(cb: CallbackQuery, state: FSMContext):
    lang = cb.data.split(":")[1]
    if lang not in LANGS:
        await cb.answer()
        return
    await state.update_data(lang=lang)
    data = await state.get_data()
    await cb.message.delete()
    if data.get("phone"):
        await state.set_state(None)
        await cb.message.answer(tr(lang, "welcome"), reply_markup=main_kb(lang))
    else:
        await ask_phone(cb.message, state, lang)
    await cb.answer()


@router.message(Reg.phone, F.contact)
async def got_contact(msg: Message, state: FSMContext):
    lang = await get_lang(state)
    # Boshqa odamning kontaktini yuborib qo'yishining oldini olamiz
    if msg.contact.user_id != msg.from_user.id:
        await msg.answer(tr(lang, "wrong_contact"))
        return
    await state.update_data(phone=msg.contact.phone_number, name=msg.from_user.full_name)
    await state.set_state(None)
    await msg.answer(tr(lang, "phone_ok"), reply_markup=main_kb(lang))


@router.message(Reg.phone)
async def need_contact(msg: Message, state: FSMContext):
    await msg.answer(tr(await get_lang(state), "phone_hint"))


# ---------------- Menyu ----------------
async def categories_kb(lang: str):
    r = await api("GET", "/api/categories", lang)
    kb = InlineKeyboardBuilder()
    for c in r.json():
        kb.button(text=c["name"], callback_data=f"cat:{c['id']}")
    kb.adjust(2)
    return kb.as_markup()


@router.message(F.text.in_(every("btn_menu")))
async def show_categories(msg: Message, state: FSMContext):
    lang = await get_lang(state)
    await msg.answer(tr(lang, "choose_cat"), reply_markup=await categories_kb(lang))


@router.callback_query(F.data.startswith("cat:"))
async def show_products(cb: CallbackQuery, state: FSMContext):
    lang = await get_lang(state)
    cat_id = int(cb.data.split(":")[1])
    products = [p for p in (await load_products(lang)).values() if p["category_id"] == cat_id]
    kb = InlineKeyboardBuilder()
    for p in products:
        kb.button(text=f"{p['name']} — {money(p['price'], lang)}", callback_data=f"add:{p['id']}")
    kb.button(text=tr(lang, "back"), callback_data="back")
    kb.adjust(1)
    await cb.message.edit_text(tr(lang, "add_hint"), reply_markup=kb.as_markup())
    await cb.answer()


@router.callback_query(F.data == "back")
async def back(cb: CallbackQuery, state: FSMContext):
    lang = await get_lang(state)
    await cb.message.edit_text(tr(lang, "choose_cat"), reply_markup=await categories_kb(lang))
    await cb.answer()


@router.callback_query(F.data.startswith("add:"))
async def add_to_cart(cb: CallbackQuery, state: FSMContext):
    lang = await get_lang(state)
    pid = int(cb.data.split(":")[1])
    cart = await get_cart(state)
    cart[pid] = min(cart.get(pid, 0) + 1, 50)
    await state.update_data(cart=cart)
    await cb.answer(tr(lang, "added", n=cart[pid]))


# ---------------- Savat ----------------
async def cart_text(cart: dict[int, int], lang: str) -> tuple[str, int]:
    products = await load_products(lang)
    cfg = await load_settings()
    fee = int(cfg["delivery_fee"])
    lines, subtotal = [], 0
    for pid, qty in cart.items():
        p = products.get(pid)
        if not p:
            continue
        subtotal += p["price"] * qty
        lines.append(f"▫️ {esc(p['name'])} × {qty} = {money(p['price'] * qty, lang)}")
    text = "\n".join(lines)
    text += f"\n\n{tr(lang, 'food')}: {money(subtotal, lang)}\n{tr(lang, 'delivery')}: {money(fee, lang)}"
    text += f"\n<b>{tr(lang, 'total')}: {money(subtotal + fee, lang)}</b>"
    return text, subtotal


@router.message(F.text.in_(every("btn_cart")))
async def show_cart(msg: Message, state: FSMContext):
    lang = await get_lang(state)
    cart = await get_cart(state)
    if not cart:
        await msg.answer(tr(lang, "cart_empty"))
        return
    text, _ = await cart_text(cart, lang)
    kb = InlineKeyboardBuilder()
    kb.button(text=tr(lang, "checkout"), callback_data="checkout")
    kb.button(text=tr(lang, "clear"), callback_data="clear")
    kb.adjust(1)
    await msg.answer(f"{tr(lang, 'cart_title')}\n\n{text}", reply_markup=kb.as_markup())


@router.callback_query(F.data == "clear")
async def clear_cart(cb: CallbackQuery, state: FSMContext):
    await state.update_data(cart={})
    await cb.message.edit_text(tr(await get_lang(state), "cleared"))
    await cb.answer()


# ---------------- Buyurtma berish ----------------
@router.callback_query(F.data == "checkout")
async def checkout(cb: CallbackQuery, state: FSMContext):
    lang = await get_lang(state)
    data = await state.get_data()
    if not data.get("phone"):
        await cb.answer(tr(lang, "need_start"), show_alert=True)
        return
    cart = await get_cart(state)
    if not cart:
        await cb.answer(tr(lang, "empty_alert"), show_alert=True)
        return
    _, subtotal = await cart_text(cart, lang)
    min_order = int((await load_settings())["min_order"])
    if subtotal < min_order:
        await cb.answer(tr(lang, "min_order", a=money(min_order, lang)), show_alert=True)
        return
    await state.set_state(Checkout.address)
    kb = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=tr(lang, "send_loc"), request_location=True)],
                  [KeyboardButton(text=tr(lang, "cancel"))]],
        resize_keyboard=True,
    )
    await cb.message.answer(tr(lang, "ask_address"), reply_markup=kb)
    await cb.answer()


@router.message(Checkout.address, F.text.in_(every("cancel")))
async def cancel_checkout(msg: Message, state: FSMContext):
    lang = await get_lang(state)
    await state.set_state(None)
    await msg.answer(tr(lang, "canceled"), reply_markup=main_kb(lang))


@router.message(Checkout.address, F.location)
async def address_location(msg: Message, state: FSMContext):
    lang = await get_lang(state)
    loc = msg.location
    await ask_payment(msg, state, f"{tr(lang, 'loc_prefix')}: {loc.latitude:.5f}, {loc.longitude:.5f}")


@router.message(Checkout.address, F.text)
async def address_text(msg: Message, state: FSMContext):
    address = msg.text.strip()
    if len(address) < 5:
        await msg.answer(tr(await get_lang(state), "addr_short"))
        return
    await ask_payment(msg, state, address[:255])


async def ask_payment(msg: Message, state: FSMContext, address: str):
    lang = await get_lang(state)
    await state.update_data(address=address)
    await state.set_state(Checkout.payment)
    kb = InlineKeyboardBuilder()
    kb.button(text=tr(lang, "cash"), callback_data="pay:cash")
    kb.button(text=tr(lang, "card"), callback_data="pay:card")
    kb.button(text=tr(lang, "cancel"), callback_data="abort")
    kb.adjust(2, 1)
    await msg.answer(tr(lang, "addr_ok"), reply_markup=ReplyKeyboardRemove())
    await msg.answer(tr(lang, "choose_pay"), reply_markup=kb.as_markup())


@router.callback_query(Checkout.payment, F.data.in_({"pay:cash", "pay:card"}))
async def got_payment(cb: CallbackQuery, state: FSMContext):
    lang = await get_lang(state)
    method = cb.data.split(":")[1]
    await state.update_data(payment=method)
    await state.set_state(Checkout.confirm)
    data = await state.get_data()
    text, _ = await cart_text(await get_cart(state), lang)
    kb = InlineKeyboardBuilder()
    kb.button(text=tr(lang, "confirm"), callback_data="confirm")
    kb.button(text=tr(lang, "cancel"), callback_data="abort")
    kb.adjust(2)
    await cb.message.edit_text(
        f"{tr(lang, 'review')}\n\n{text}\n\n📍 {esc(data['address'])}\n"
        f"{tr(lang, 'pay_label')}: {tr(lang, method)}",
        reply_markup=kb.as_markup(),
    )
    await cb.answer()


@router.callback_query(F.data == "abort", Checkout.payment)
@router.callback_query(F.data == "abort", Checkout.confirm)
async def abort(cb: CallbackQuery, state: FSMContext):
    lang = await get_lang(state)
    await state.set_state(None)
    await cb.message.edit_text(tr(lang, "order_aborted"))
    await cb.message.answer(tr(lang, "main_menu"), reply_markup=main_kb(lang))
    await cb.answer()


@router.callback_query(Checkout.confirm, F.data == "confirm")
async def confirm(cb: CallbackQuery, state: FSMContext):
    lang = await get_lang(state)
    data = await state.get_data()
    cart = await get_cart(state)
    token = await user_token(state)
    if token is None:
        await cb.answer(tr(lang, "down"), show_alert=True)
        return
    r = await api(
        "POST", "/api/orders", lang, token=token,
        json={
            "items": [{"product_id": pid, "qty": qty} for pid, qty in cart.items()],
            "address": data["address"],
            "phone": data["phone"],
            "payment_method": data.get("payment", "cash"),
            "comment": tr("uz", "bot_comment"),
        },
    )
    if r.status_code != 201:
        is_json = r.headers.get("content-type", "").startswith("application/json")
        detail = r.json().get("detail", tr(lang, "err")) if is_json else tr(lang, "err")
        await cb.answer(str(detail)[:190], show_alert=True)  # backend xatoni shu tilda yuboradi
        return
    order = r.json()
    await state.update_data(cart={})
    await state.set_state(None)
    await cb.message.edit_text(
        f"{tr(lang, 'order_ok', id=order['id'])}\n"
        f"{tr(lang, 'pay_label')}: {tr(lang, order['payment_method'])}\n"
        f"{tr(lang, 'total')}: {money(order['total'], lang)}\n"
        f"{tr(lang, 'soon')}"
    )
    await cb.message.answer(tr(lang, "main_menu"), reply_markup=main_kb(lang))
    await cb.answer()


# ---------------- Buyurtmalarim va filiallar ----------------
@router.message(F.text.in_(every("btn_orders")))
async def my_orders(msg: Message, state: FSMContext):
    lang = await get_lang(state)
    if not (await state.get_data()).get("phone"):
        await msg.answer(tr(lang, "need_start"))
        return
    token = await user_token(state)
    if token is None:
        await msg.answer(tr(lang, "down"))
        return
    orders = (await api("GET", "/api/orders/my", lang, token=token)).json()[:5]
    if not orders:
        await msg.answer(tr(lang, "no_orders"))
        return
    for o in orders:
        items = ", ".join(f"{esc(i['name'])} ×{i['qty']}" for i in o["items"])
        await msg.answer(
            f"<b>#{o['id']}</b> — {tr(lang, 'st_' + o['status'])}\n{items}\n"
            f"{tr(lang, 'total')}: {money(o['total'], lang)}"
        )


@router.message(F.text.in_(every("btn_branches")))
async def branches(msg: Message, state: FSMContext):
    lang = await get_lang(state)
    for b in (await api("GET", "/api/branches", lang)).json():
        await msg.answer(
            f"📍 <b>{esc(b['name'])}</b>\n{esc(b['address'])}\n🕒 {esc(b['work_hours'])}\n📞 {esc(b['phone'])}"
        )


@router.message(Command("help"))
async def help_cmd(msg: Message, state: FSMContext):
    await msg.answer(tr(await get_lang(state), "help"))


# ---------------- Ishga tushirish ----------------
async def main():
    logging.basicConfig(level=logging.INFO)
    bot = Bot(BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()  # FSM holati xotirada (MemoryStorage): bot qayta ishga tushsa til/savat tozalanadi
    dp.include_router(router)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
