from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from database import save_user, is_admin
from config import CARD_NUMBER, CARD_HOLDER, PREMIUM_CHANNEL_INVITE, SUPPORT_USERNAME, SUPPORT_PHONE

WELCOME_TEXT = """🎬 <b>X-DUBBING PREMIUM HAQIDA MALUMOT!</b>

Bu pullik kanal bo'lib faqat pul to'lab kirishingiz mumkin 💳

<b>WERX PREMIUM NARXI:</b>
💎 1 Oylik = 25 Ming
💎 3 Oylik = 50 Ming
💎 6 Oylik = 100 Ming
💎 1 Yillik = 250 Ming

‼️ <i>Chekni Yuborgach Biroz Kuting. Odatda 5-15 Daqiqada Javob olasiz. Ammo Hayot mamot masalalari bilan bo'lib qolgan paytlar 6-12 soatgacha kutishga to'g'ri kelishi mumkin. Albatta bunaqasi kam bo'ladi</i> ‼️

Premiumga qo'shilish uchun 2 amalni bajaring!

1️⃣ Kanalga o'tishni bosing
2️⃣ Chek Tashlang! Shu ketma-ketliksiz obuna ololmaysiz

Pastdagi Havolaga bosing va Qo'shilish so'rovini yuboring! Keyin esa To'lov qilib rasm yuboring! 👇

🔗 <a href="{invite}">Kanalga O'tish</a>

💳 <b>To'lov Karta Raqami:</b>
<code>{card}</code>
Shaxs: {holder}

📸 <b>Chekni Rasm Formatida Yuboring!</b>"""

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    save_user(user.id, user.username, user.full_name)

    keyboard = [
        [InlineKeyboardButton("💎 Premium Obuna Olish", callback_data="premium_info")],
        [InlineKeyboardButton("📞 Aloqa", callback_data="contact")]
    ]

    # Show admin button if admin
    if is_admin(user.id):
        keyboard.append([InlineKeyboardButton("🛠 Admin Panel", callback_data="admin_panel")])

    text = WELCOME_TEXT.format(
        invite=PREMIUM_CHANNEL_INVITE,
        card=CARD_NUMBER,
        holder=CARD_HOLDER
    )

    await update.message.reply_text(
        text,
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(keyboard),
        disable_web_page_preview=True
    )

async def premium_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    text = WELCOME_TEXT.format(
        invite=PREMIUM_CHANNEL_INVITE,
        card=CARD_NUMBER,
        holder=CARD_HOLDER
    )
    keyboard = [[InlineKeyboardButton("🔙 Ortga", callback_data="back_start")]]
    await query.edit_message_text(text, parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(keyboard),
        disable_web_page_preview=True)

async def contact_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    text = (
        f"📞 <b>X-Dubbing Support</b>\n\n"
        f"🆔 {SUPPORT_USERNAME}\n"
        f"📱 {SUPPORT_PHONE}\n\n"
        f"<i>Iltimos Aniq maqsad bilan murojaat qiling, yordam beramiz!</i>"
    )
    keyboard = [[InlineKeyboardButton("🔙 Ortga", callback_data="back_start")]]
    await query.edit_message_text(text, parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(keyboard))
