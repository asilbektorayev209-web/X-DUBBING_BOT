import uuid
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from database import (
    create_payment, get_payment, update_payment_status,
    save_admin_msg_ids, get_admins, add_subscription, log_rejection,
    is_admin
)
from config import OWNER_ID, PREMIUM_CHANNEL_ID, PRICES

async def handle_payment_receipt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if is_admin(user.id):
        return  # Adminlar uchun boshqa handler ishlaydi

    photo = update.message.photo[-1]
    txn_id = uuid.uuid4().hex

    payment_id = create_payment(user.id, user.username, user.full_name, photo.file_id)

    # Foydalanuvchiga xabar
    await update.message.reply_text(
        "✅ <b>Chekingiz qabul qilindi!</b>\n\n"
        "⏳ Adminlar ko'rib chiqadi, tez orada javob olasiz.\n"
        f"🆔 Tranzaksiya: <code>{txn_id}</code>",
        parse_mode="HTML"
    )

    # Adminlarga yuborish
    caption = (
        f"🧾 <b>YANGI TO'LOV CHEKI</b>\n\n"
        f"🆔 Tranzaksiya: <code>{txn_id}</code>\n"
        f"👤 Foydalanuvchi: {user.full_name}\n"
        f"🌐 Username: @{user.username or '—'}\n"
        f"🆔 ID: <code>{user.id}</code>\n"
        f"🕐 Vaqt: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    )

    keyboard = [
        [
            InlineKeyboardButton("✅ 1 Oylik", callback_data=f"approve_{payment_id}_1"),
            InlineKeyboardButton("✅ 3 Oylik", callback_data=f"approve_{payment_id}_3"),
        ],
        [
            InlineKeyboardButton("✅ 6 Oylik", callback_data=f"approve_{payment_id}_6"),
            InlineKeyboardButton("✅ 1 Yillik", callback_data=f"approve_{payment_id}_12"),
        ],
        [InlineKeyboardButton("❌ Rad Qilish", callback_data=f"reject_{payment_id}")],
    ]
    markup = InlineKeyboardMarkup(keyboard)

    # Owner + all admins
    admin_ids = [OWNER_ID] + [a["user_id"] for a in get_admins()]
    msg_ids = []
    for admin_id in set(admin_ids):
        try:
            msg = await context.bot.send_photo(
                chat_id=admin_id,
                photo=photo.file_id,
                caption=caption,
                parse_mode="HTML",
                reply_markup=markup
            )
            msg_ids.append(f"{admin_id}:{msg.message_id}")
        except Exception:
            pass

    save_admin_msg_ids(payment_id, ",".join(msg_ids))

async def approve_payment(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    admin = update.effective_user
    if not is_admin(admin.id):
        await query.answer("❌ Ruxsat yo'q!", show_alert=True)
        return

    _, payment_id_str, months_str = query.data.split("_")
    payment_id = int(payment_id_str)
    months = int(months_str)

    payment = get_payment(payment_id)
    if not payment:
        await query.answer("To'lov topilmadi!", show_alert=True)
        return

    if payment["status"] != "pending":
        await query.answer("Bu to'lov allaqachon ko'rib chiqilgan!", show_alert=True)
        return

    # DB ga qo'shish
    expires = add_subscription(payment["user_id"], months, admin.id)
    update_payment_status(payment_id, "approved")

    # Foydalanuvchini kanalga qo'shish
    try:
        await context.bot.approve_chat_join_request(
            chat_id=PREMIUM_CHANNEL_ID,
            user_id=payment["user_id"]
        )
    except Exception as e:
        pass  # Already member yoki request yo'q

    months_name = {1: "1 Oylik", 3: "3 Oylik", 6: "6 Oylik", 12: "1 Yillik"}
    # Foydalanuvchiga xabar
    try:
        await context.bot.send_message(
            chat_id=payment["user_id"],
            text=(
                f"✅ <b>Muvaffaqiyatli!</b>\n\n"
                f"💎 Sizga {months_name.get(months, f'{months} oylik')} obuna berildi!\n"
                f"📅 Tugash sanasi: {expires.strftime('%d.%m.%Y')}\n\n"
                f"Kanalga kirish uchun quyidagi havolani bosing 👇\n"
                f"<a href='https://t.me/+bUQj_WkfOAphNzMy'>Premium Kanalga O'tish</a>"
            ),
            parse_mode="HTML"
        )
    except Exception:
        pass

    await query.answer("✅ Tasdiqlandi!", show_alert=True)
    await query.edit_message_caption(
        caption=query.message.caption + f"\n\n✅ <b>TASDIQLANDI</b> ({months_name.get(months)}) — {admin.full_name}",
        parse_mode="HTML"
    )

async def reject_payment(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    admin = update.effective_user
    if not is_admin(admin.id):
        await query.answer("❌ Ruxsat yo'q!", show_alert=True)
        return

    payment_id = int(query.data.split("_")[1])
    payment = get_payment(payment_id)
    if not payment:
        await query.answer("To'lov topilmadi!", show_alert=True)
        return

    if payment["status"] != "pending":
        await query.answer("Bu to'lov allaqachon ko'rib chiqilgan!", show_alert=True)
        return

    update_payment_status(payment_id, "rejected", "Soxta chek")
    log_rejection(payment["user_id"], admin.id, "Soxta chek")

    # Foydalanuvchiga rad xabari
    try:
        await context.bot.send_message(
            chat_id=payment["user_id"],
            text=(
                "❌ <b>Amal Bekor Qilindi!</b>\n\n"
                "⚠️ Iltimos chekni qayta tekshiring va To'g'ri chekni Yuboring.\n\n"
                "Agar to'g'ri chek yuborgan bo'lsangiz, support bilan bog'laning."
            ),
            parse_mode="HTML"
        )
    except Exception:
        pass

    await query.answer("❌ Rad qilindi!", show_alert=True)
    await query.edit_message_caption(
        caption=query.message.caption + f"\n\n❌ <b>RAD QILINDI</b> — {admin.full_name}",
        parse_mode="HTML"
    )

async def select_duration(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # This is handled inside approve_payment via pattern
    pass
