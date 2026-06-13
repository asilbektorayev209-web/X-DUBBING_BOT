import asyncio
import logging
from datetime import datetime, timedelta
from telegram.ext import Application
from database import get_active_subscriptions, expire_subscription
from config import PREMIUM_CHANNEL_ID

logger = logging.getLogger(__name__)

async def check_expiring_subscriptions(app: Application):
    """Har kuni ishga tushadi va muddati tugayotgan obunalarni tekshiradi."""
    while True:
        try:
            subs = get_active_subscriptions()
            now = datetime.now()

            for sub in subs:
                expires_at = datetime.fromisoformat(sub["expires_at"])
                days_left = (expires_at - now).days

                # 7, 3, 1 kun qolganida ogohlantirish
                if days_left in [7, 3, 1]:
                    try:
                        await app.bot.send_message(
                            chat_id=sub["user_id"],
                            text=(
                                f"⏰ <b>Obuna Eslatmasi!</b>\n\n"
                                f"💎 Sizning Premium obunangiz "
                                f"<b>{days_left} kun</b> ichida tugaydi.\n"
                                f"📅 Tugash sanasi: {expires_at.strftime('%d.%m.%Y')}\n\n"
                                f"Obunani uzaytirish uchun to'lov qiling va chekni yuboring!"
                            ),
                            parse_mode="HTML"
                        )
                    except Exception as e:
                        logger.warning(f"Warning yuborib bo'lmadi {sub['user_id']}: {e}")

                # Muddati tugagan
                elif days_left <= 0:
                    try:
                        # Kanaldan chiqarish (ban + unban)
                        await app.bot.ban_chat_member(
                            chat_id=PREMIUM_CHANNEL_ID,
                            user_id=sub["user_id"]
                        )
                        await asyncio.sleep(1)
                        await app.bot.unban_chat_member(
                            chat_id=PREMIUM_CHANNEL_ID,
                            user_id=sub["user_id"],
                            only_if_banned=True
                        )
                    except Exception as e:
                        logger.warning(f"Kick qilib bo'lmadi {sub['user_id']}: {e}")

                    expire_subscription(sub["id"])

                    try:
                        await app.bot.send_message(
                            chat_id=sub["user_id"],
                            text=(
                                "⚠️ <b>Obunangiz Tugadi!</b>\n\n"
                                "Premiumdan foydalanishda davom etish uchun "
                                "yana obuna oling!"
                            ),
                            parse_mode="HTML"
                        )
                    except Exception:
                        pass

        except Exception as e:
            logger.error(f"Expiry checker xatosi: {e}")

        # Har 12 soatda tekshirish
        await asyncio.sleep(12 * 3600)
