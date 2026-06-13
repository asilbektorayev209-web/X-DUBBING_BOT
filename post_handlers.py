from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ContextTypes, ConversationHandler, MessageHandler,
    CallbackQueryHandler, filters
)
from database import is_admin, get_channels, add_channel, get_channel
from config import OWNER_ID

# Conv states
(
    POST_CHOOSE_DEST,
    POST_CHOOSE_CHANNEL,
    POST_CONTENT,
    POST_CAPTION,
    POST_BUTTONS,
    POST_CONFIRM,
    ADD_CHANNEL_NAME,
    ADD_CHANNEL_ID,
) = range(8)

# ─── SEND MESSAGE MENU ──────────────────────────────────
async def send_message_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if not is_admin(query.from_user.id):
        await query.answer("❌ Ruxsat yo'q!", show_alert=True)
        return
    await query.answer()

    keyboard = [
        [InlineKeyboardButton("📢 Saqlangan Kanallar", callback_data="saved_channels")],
        [InlineKeyboardButton("➕ Yangi Kanal Qo'shish", callback_data="add_channel")],
        [InlineKeyboardButton("🔙 Ortga", callback_data="admin_panel")],
    ]
    await query.edit_message_text(
        "📢 <b>Xabar Yuborish</b>\n\nQayerga yubormoqchisiz?",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def saved_channels(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if not is_admin(query.from_user.id):
        await query.answer("❌ Ruxsat yo'q!", show_alert=True)
        return
    await query.answer()

    channels = get_channels()
    if not channels:
        keyboard = [
            [InlineKeyboardButton("➕ Kanal Qo'shish", callback_data="add_channel")],
            [InlineKeyboardButton("🔙 Ortga", callback_data="send_message_menu")],
        ]
        await query.edit_message_text(
            "📋 Hali kanal qo'shilmagan.",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return

    buttons = []
    for ch in channels:
        buttons.append([InlineKeyboardButton(
            f"📡 {ch['name']}", callback_data=f"ch_{ch['id']}"
        )])
    buttons.append([InlineKeyboardButton("🔙 Ortga", callback_data="send_message_menu")])

    await query.edit_message_text(
        "📋 <b>Saqlangan Kanallar</b>\n\nQaysi kanalga yubormoqchisiz?",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(buttons)
    )

async def select_saved_channel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if not is_admin(query.from_user.id):
        await query.answer("❌ Ruxsat yo'q!", show_alert=True)
        return
    await query.answer()

    ch_id = int(query.data.split("_")[1])
    channel = get_channel(ch_id)
    if not channel:
        await query.answer("Kanal topilmadi!", show_alert=True)
        return

    context.user_data["target_channel"] = dict(channel)
    await start_post_creation(query, context)

async def start_post_creation(query, context: ContextTypes.DEFAULT_TYPE):
    ch = context.user_data["target_channel"]
    context.user_data["post"] = {"buttons": [], "target": ch["chat_id"]}

    keyboard = [
        [InlineKeyboardButton("🖼 Rasm bilan", callback_data="post_with_photo")],
        [InlineKeyboardButton("📝 Faqat matn", callback_data="post_text_only")],
        [InlineKeyboardButton("🎥 Video", callback_data="post_video")],
        [InlineKeyboardButton("🔙 Ortga", callback_data="saved_channels")],
    ]
    await query.edit_message_text(
        f"📝 <b>Post Yaratish</b>\n\nKanal: <b>{ch['name']}</b>\n\nPost turini tanlang:",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

# ─── POST CREATION CONV ────────────────────────────────
async def post_type_chosen(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if not is_admin(query.from_user.id):
        await query.answer("❌ Ruxsat yo'q!", show_alert=True)
        return
    await query.answer()

    post_type = query.data.replace("post_", "")
    context.user_data.setdefault("post", {})["type"] = post_type

    if post_type == "with_photo":
        await query.edit_message_text("🖼 Rasm yuboring:")
        return POST_CONTENT
    elif post_type == "text_only":
        await query.edit_message_text(
            "✍️ Matn yuboring:\n\n<i>HTML formatting ishlatishingiz mumkin</i>",
            parse_mode="HTML"
        )
        return POST_CONTENT
    elif post_type == "video":
        await query.edit_message_text("🎥 Video yuboring:")
        return POST_CONTENT
    return ConversationHandler.END

async def receive_content(update: Update, context: ContextTypes.DEFAULT_TYPE):
    post = context.user_data.setdefault("post", {})
    post_type = post.get("type", "text_only")

    if update.message.photo and post_type == "with_photo":
        post["photo"] = update.message.photo[-1].file_id
        post["caption"] = update.message.caption or ""
    elif update.message.video and post_type == "video":
        post["video"] = update.message.video.file_id
        post["caption"] = update.message.caption or ""
    elif update.message.text:
        post["text"] = update.message.text

    await update.message.reply_text(
        "🔗 Inline tugma qo'shmoqchimisiz?",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("➕ Tugma Qo'shish", callback_data="add_btn")],
            [InlineKeyboardButton("▶️ Yuborish", callback_data="send_post")],
        ])
    )
    return POST_BUTTONS

async def add_button_prompt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.edit_message_text(
        "Tugma nomini va havolasini yuboring:\nFormat: <code>Tugma nomi | https://link.com</code>",
        parse_mode="HTML"
    )
    return POST_BUTTONS

async def receive_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    if "|" not in text:
        await update.message.reply_text("❌ Format: <code>Nom | Link</code>", parse_mode="HTML")
        return POST_BUTTONS

    parts = text.split("|", 1)
    btn_text = parts[0].strip()
    btn_url = parts[1].strip()

    post = context.user_data.setdefault("post", {})
    post.setdefault("buttons", []).append({"text": btn_text, "url": btn_url})

    await update.message.reply_text(
        f"✅ Tugma qo'shildi: <b>{btn_text}</b>\n\nDavom etish:",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("➕ Yana Tugma", callback_data="add_btn")],
            [InlineKeyboardButton("▶️ Yuborish", callback_data="send_post")],
        ])
    )
    return POST_BUTTONS

async def send_post(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if not is_admin(query.from_user.id):
        await query.answer("❌ Ruxsat yo'q!", show_alert=True)
        return
    await query.answer()

    post = context.user_data.get("post", {})
    target = post.get("target")
    buttons = post.get("buttons", [])

    markup = None
    if buttons:
        markup = InlineKeyboardMarkup([
            [InlineKeyboardButton(b["text"], url=b["url"])] for b in buttons
        ])

    try:
        if "photo" in post:
            await context.bot.send_photo(
                chat_id=target,
                photo=post["photo"],
                caption=post.get("caption", ""),
                parse_mode="HTML",
                reply_markup=markup
            )
        elif "video" in post:
            await context.bot.send_video(
                chat_id=target,
                video=post["video"],
                caption=post.get("caption", ""),
                parse_mode="HTML",
                reply_markup=markup
            )
        else:
            await context.bot.send_message(
                chat_id=target,
                text=post.get("text", ""),
                parse_mode="HTML",
                reply_markup=markup
            )

        await query.edit_message_text(
            "✅ <b>Post muvaffaqiyatli yuborildi!</b>",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("🔙 Admin Panel", callback_data="admin_panel")
            ]])
        )
    except Exception as e:
        await query.edit_message_text(
            f"❌ Xatolik: {e}",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("🔙 Admin Panel", callback_data="admin_panel")
            ]])
        )

    context.user_data.pop("post", None)
    return ConversationHandler.END

# ─── ADD CHANNEL ────────────────────────────────────────
async def add_channel_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if not is_admin(query.from_user.id):
        await query.answer("❌ Ruxsat yo'q!", show_alert=True)
        return
    await query.answer()

    context.user_data["state"] = "WAITING_ADD_CHANNEL"
    context.user_data["adding_channel"] = {}

    keyboard = [[InlineKeyboardButton("🔙 Bekor qilish", callback_data="send_message_menu")]]
    await query.edit_message_text(
        "➕ <b>Yangi Kanal Qo'shish</b>\n\nKanal nomini kiriting:",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def handle_channel_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    adding = context.user_data.setdefault("adding_channel", {})

    if "name" not in adding:
        adding["name"] = update.message.text.strip()
        await update.message.reply_text(
            "📡 Kanal ID yoki username yuboring:\n<i>Misol: @mychannelname yoki -100123456789</i>",
            parse_mode="HTML"
        )
    elif "chat_id" not in adding:
        adding["chat_id"] = update.message.text.strip()
        add_channel(adding["name"], adding["chat_id"])
        context.user_data.pop("state", None)
        context.user_data.pop("adding_channel", None)

        await update.message.reply_text(
            f"✅ <b>{adding['name']}</b> kanali saqlandi!",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("🔙 Admin Panel", callback_data="admin_panel")
            ]])
        )

async def back_to_admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    from handlers.admin_handlers import admin_keyboard
    await query.edit_message_text(
        "🛠 <b>Admin Panel</b>\n\nQuyidagi bo'limlardan birini tanlang:",
        parse_mode="HTML",
        reply_markup=admin_keyboard()
    )

# ─── CONVERSATION HANDLER ───────────────────────────────
def get_post_conv_handler():
    return ConversationHandler(
        entry_points=[
            CallbackQueryHandler(post_type_chosen, pattern="^post_(with_photo|text_only|video)$")
        ],
        states={
            POST_CONTENT: [
                MessageHandler(filters.PHOTO | filters.VIDEO | filters.TEXT & ~filters.COMMAND, receive_content)
            ],
            POST_BUTTONS: [
                CallbackQueryHandler(add_button_prompt, pattern="^add_btn$"),
                CallbackQueryHandler(send_post, pattern="^send_post$"),
                MessageHandler(filters.TEXT & ~filters.COMMAND, receive_button),
            ],
        },
        fallbacks=[
            CallbackQueryHandler(back_to_admin, pattern="^back_admin$"),
        ],
        per_message=False,
    )
