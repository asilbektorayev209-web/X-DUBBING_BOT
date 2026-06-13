from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from database import (
    is_admin, get_admins, add_admin, remove_admin,
    get_user_count, get_all_users, get_active_subscriptions
)
from config import OWNER_ID

# States for text input
WAITING_ADD_ADMIN = "waiting_add_admin"
WAITING_ADD_CHANNEL = "waiting_add_channel"

def admin_keyboard():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("📊 Statistika", callback_data="stats"),
            InlineKeyboardButton("👥 Foydalanuvchilar", callback_data="user_list"),
        ],
        [
            InlineKeyboardButton("📢 Xabar Yuborish", callback_data="send_message_menu"),
            InlineKeyboardButton("📝 Post Yaratish", callback_data="create_post"),
        ],
        [
            InlineKeyboardButton("➕ Admin Qo'shish", callback_data="add_admin"),
            InlineKeyboardButton("➖ Admin O'chirish", callback_data="remove_admin"),
        ],
        [InlineKeyboardButton("📋 Adminlar Ro'yxati", callback_data="admin_list")],
    ])

async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if not is_admin(user.id):
        await update.message.reply_text("❌ Ruxsat yo'q!")
        return
    await update.message.reply_text(
        "🛠 <b>Admin Panel</b>\n\nQuyidagi bo'limlardan birini tanlang:",
        parse_mode="HTML",
        reply_markup=admin_keyboard()
    )

async def admin_panel_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user = update.effective_user
    if not is_admin(user.id):
        await query.answer("❌ Ruxsat yo'q!", show_alert=True)
        return
    await query.answer()
    await query.edit_message_text(
        "🛠 <b>Admin Panel</b>\n\nQuyidagi bo'limlardan birini tanlang:",
        parse_mode="HTML",
        reply_markup=admin_keyboard()
    )

async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if not is_admin(query.from_user.id):
        await query.answer("❌ Ruxsat yo'q!", show_alert=True)
        return
    await query.answer()

    user_count = get_user_count()
    subs = get_active_subscriptions()
    admin_count = len(get_admins()) + 1  # +1 owner

    text = (
        f"📊 <b>Statistika</b>\n\n"
        f"👤 Jami foydalanuvchilar: <b>{user_count}</b>\n"
        f"💎 Faol obunalar: <b>{len(subs)}</b>\n"
        f"🛠 Adminlar soni: <b>{admin_count}</b>\n"
    )
    keyboard = [[InlineKeyboardButton("🔙 Ortga", callback_data="admin_panel")]]
    await query.edit_message_text(text, parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(keyboard))

async def user_list(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if not is_admin(query.from_user.id):
        await query.answer("❌ Ruxsat yo'q!", show_alert=True)
        return
    await query.answer()

    users = get_all_users()
    if not users:
        text = "👥 <b>Foydalanuvchilar</b>\n\nHali foydalanuvchi yo'q."
    else:
        lines = [f"👥 <b>Foydalanuvchilar ({len(users)} ta)</b>\n"]
        for u in users[:30]:  # Max 30
            uname = f"@{u['username']}" if u['username'] else "—"
            lines.append(f"• {u['full_name']} | {uname} | <code>{u['user_id']}</code>")
        if len(users) > 30:
            lines.append(f"\n...va yana {len(users)-30} ta")
        text = "\n".join(lines)

    keyboard = [[InlineKeyboardButton("🔙 Ortga", callback_data="admin_panel")]]
    await query.edit_message_text(text, parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(keyboard))

async def admin_list(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if not is_admin(query.from_user.id):
        await query.answer("❌ Ruxsat yo'q!", show_alert=True)
        return
    await query.answer()

    admins = get_admins()
    lines = [f"📋 <b>Adminlar Ro'yxati</b>\n"]
    lines.append(f"👑 Owner: <code>{OWNER_ID}</code>")
    for a in admins:
        uname = f"@{a['username']}" if a['username'] else "—"
        lines.append(f"🛠 {a['full_name']} | {uname} | <code>{a['user_id']}</code>")

    keyboard = [[InlineKeyboardButton("🔙 Ortga", callback_data="admin_panel")]]
    await query.edit_message_text("\n".join(lines), parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(keyboard))

async def add_admin_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if not is_admin(query.from_user.id):
        await query.answer("❌ Ruxsat yo'q!", show_alert=True)
        return
    await query.answer()

    context.user_data["state"] = WAITING_ADD_ADMIN
    keyboard = [[InlineKeyboardButton("🔙 Bekor qilish", callback_data="admin_panel")]]
    await query.edit_message_text(
        "➕ <b>Admin Qo'shish</b>\n\nAdmin qilmoqchi bo'lgan foydalanuvchining ID sini yuboring:",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def remove_admin_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if not is_admin(query.from_user.id):
        await query.answer("❌ Ruxsat yo'q!", show_alert=True)
        return
    await query.answer()

    admins = get_admins()
    if not admins:
        keyboard = [[InlineKeyboardButton("🔙 Ortga", callback_data="admin_panel")]]
        await query.edit_message_text("❌ Admin yo'q!", reply_markup=InlineKeyboardMarkup(keyboard))
        return

    buttons = []
    for a in admins:
        uname = f"@{a['username']}" if a['username'] else a['full_name']
        buttons.append([InlineKeyboardButton(
            f"❌ {uname}", callback_data=f"confirm_remove_{a['user_id']}"
        )])
    buttons.append([InlineKeyboardButton("🔙 Ortga", callback_data="admin_panel")])

    await query.edit_message_text(
        "➖ <b>Admin O'chirish</b>\n\nO'chirmoqchi bo'lgan adminni tanlang:",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(buttons)
    )

async def confirm_remove_admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if not is_admin(query.from_user.id):
        await query.answer("❌ Ruxsat yo'q!", show_alert=True)
        return
    await query.answer()

    target_id = int(query.data.split("_")[2])
    remove_admin(target_id)

    keyboard = [[InlineKeyboardButton("🔙 Ortga", callback_data="admin_panel")]]
    await query.edit_message_text(
        f"✅ Admin (<code>{target_id}</code>) o'chirildi!",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def handle_text_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    state = context.user_data.get("state")

    if state == WAITING_ADD_ADMIN:
        if not is_admin(user.id):
            return
        try:
            new_admin_id = int(update.message.text.strip())
        except ValueError:
            await update.message.reply_text("❌ Noto'g'ri ID! Raqam kiriting.")
            return

        # Try to get user info
        try:
            chat = await context.bot.get_chat(new_admin_id)
            add_admin(new_admin_id, chat.username, chat.full_name)
            await update.message.reply_text(
                f"✅ <b>{chat.full_name}</b> admin qilindi!",
                parse_mode="HTML",
                reply_markup=InlineKeyboardMarkup([[
                    InlineKeyboardButton("🔙 Admin Panel", callback_data="admin_panel")
                ]])
            )
        except Exception:
            add_admin(new_admin_id, "", f"User_{new_admin_id}")
            await update.message.reply_text(
                f"✅ ID <code>{new_admin_id}</code> admin qilindi!",
                parse_mode="HTML"
            )
        context.user_data.pop("state", None)

    elif state == WAITING_ADD_CHANNEL:
        if not is_admin(user.id):
            return
        from handlers.post_handlers import handle_channel_input
        await handle_channel_input(update, context)
