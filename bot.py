import logging
import asyncio
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, filters
)
from config import BOT_TOKEN
from database import init_db, is_admin
from handlers import user_handlers, admin_handlers, payment_handlers, post_handlers
from expiry_checker import check_expiring_subscriptions

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

async def back_start(update: Update, context):
    """Start sahifasiga qaytish"""
    query = update.callback_query
    await query.answer()
    user = update.effective_user
    from config import CARD_NUMBER, CARD_HOLDER, PREMIUM_CHANNEL_INVITE
    from handlers.user_handlers import WELCOME_TEXT
    keyboard = [
        [InlineKeyboardButton("💎 Premium Obuna Olish", callback_data="premium_info")],
        [InlineKeyboardButton("📞 Aloqa", callback_data="contact")]
    ]
    if is_admin(user.id):
        keyboard.append([InlineKeyboardButton("🛠 Admin Panel", callback_data="admin_panel")])
    text = WELCOME_TEXT.format(
        invite=PREMIUM_CHANNEL_INVITE,
        card=CARD_NUMBER,
        holder=CARD_HOLDER
    )
    await query.edit_message_text(
        text, parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(keyboard),
        disable_web_page_preview=True
    )

async def create_post_menu(update: Update, context):
    query = update.callback_query
    if not is_admin(query.from_user.id):
        await query.answer("❌ Ruxsat yo'q!", show_alert=True)
        return
    await query.answer()
    keyboard = [
        [InlineKeyboardButton("🖼 Rasm bilan", callback_data="post_with_photo")],
        [InlineKeyboardButton("📝 Faqat matn", callback_data="post_text_only")],
        [InlineKeyboardButton("🎥 Video", callback_data="post_video")],
        [InlineKeyboardButton("🔙 Ortga", callback_data="admin_panel")],
    ]
    # Get target from context or ask
    if not context.user_data.get("post", {}).get("target"):
        await query.edit_message_text(
            "📝 <b>Post Yaratish</b>\n\nAvval kanal tanlang:",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("📋 Kanallar", callback_data="saved_channels")],
                [InlineKeyboardButton("🔙 Ortga", callback_data="admin_panel")],
            ])
        )
        return
    await query.edit_message_text(
        "📝 <b>Post Yaratish</b>\n\nPost turini tanlang:",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def post_app_startup(app: Application):
    """Bot ishga tushganda DB init va expiry checker"""
    init_db()
    asyncio.create_task(check_expiring_subscriptions(app))

def main():
    app = Application.builder().token(BOT_TOKEN).post_init(post_app_startup).build()

    # ── User
    app.add_handler(CommandHandler("start", user_handlers.start))
    app.add_handler(CallbackQueryHandler(user_handlers.premium_info, pattern="^premium_info$"))
    app.add_handler(CallbackQueryHandler(user_handlers.contact_info, pattern="^contact$"))
    app.add_handler(CallbackQueryHandler(back_start, pattern="^back_start$"))

    # ── Payment
    app.add_handler(MessageHandler(
        filters.PHOTO & filters.ChatType.PRIVATE,
        payment_handlers.handle_payment_receipt
    ))
    app.add_handler(CallbackQueryHandler(payment_handlers.approve_payment, pattern=r"^approve_\d+_\d+$"))
    app.add_handler(CallbackQueryHandler(payment_handlers.reject_payment, pattern=r"^reject_\d+$"))

    # ── Admin panel
    app.add_handler(CommandHandler("admin", admin_handlers.admin_panel))
    app.add_handler(CallbackQueryHandler(admin_handlers.admin_panel_cb, pattern="^admin_panel$"))
    app.add_handler(CallbackQueryHandler(admin_handlers.stats, pattern="^stats$"))
    app.add_handler(CallbackQueryHandler(admin_handlers.user_list, pattern="^user_list$"))
    app.add_handler(CallbackQueryHandler(admin_handlers.admin_list, pattern="^admin_list$"))
    app.add_handler(CallbackQueryHandler(admin_handlers.add_admin_start, pattern="^add_admin$"))
    app.add_handler(CallbackQueryHandler(admin_handlers.remove_admin_start, pattern="^remove_admin$"))
    app.add_handler(CallbackQueryHandler(admin_handlers.confirm_remove_admin, pattern=r"^confirm_remove_\d+$"))

    # ── Post & Channels
    app.add_handler(post_handlers.get_post_conv_handler())
    app.add_handler(CallbackQueryHandler(post_handlers.send_message_menu, pattern="^send_message_menu$"))
    app.add_handler(CallbackQueryHandler(post_handlers.saved_channels, pattern="^saved_channels$"))
    app.add_handler(CallbackQueryHandler(post_handlers.select_saved_channel, pattern=r"^ch_\d+$"))
    app.add_handler(CallbackQueryHandler(post_handlers.add_channel_start, pattern="^add_channel$"))
    app.add_handler(CallbackQueryHandler(post_handlers.back_to_admin, pattern="^back_admin$"))
    app.add_handler(CallbackQueryHandler(create_post_menu, pattern="^create_post$"))

    # ── Text input (admin add/channel add)
    app.add_handler(MessageHandler(
        filters.TEXT & ~filters.COMMAND & filters.ChatType.PRIVATE,
        admin_handlers.handle_text_input
    ))

    logger.info("✅ Bot ishga tushdi!")
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
