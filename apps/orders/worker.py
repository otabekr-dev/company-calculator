"""Worker: sends order messages and reminders. Failed sends are retried."""
import asyncio
import logging

from aiogram import Bot
from aiogram.exceptions import TelegramForbiddenError
from asgiref.sync import sync_to_async
from django.db import close_old_connections

from .messages import order_keyboard, order_text
from .models import TelegramLink
from .services import mark_notified, mark_reminded, pending_notifications, pending_reminders

logger = logging.getLogger(__name__)
PAUSE_SECONDS = 5


@sync_to_async
def load():
    close_old_connections()
    return pending_notifications(), pending_reminders()


async def deliver(bot: Bot, order, chat_id, reminder):
    try:
        await bot.send_message(chat_id, order_text(order, reminder), reply_markup=order_keyboard(order))
    except TelegramForbiddenError:
        # the supplier blocked the bot
        await sync_to_async(TelegramLink.objects.filter(chat_id=chat_id).update)(chat_id=None)
        return
    except Exception as error:
        logger.warning("Order %s not sent: %s", order.pk, type(error).__name__)
        return

    if reminder:
        await sync_to_async(mark_reminded)(order.pk)
    else:
        await sync_to_async(mark_notified)(order.pk, order.status)


async def run(bot: Bot):
    while True:
        try:
            new, reminders = await load()
            for order, chat_id in new:
                await deliver(bot, order, chat_id, reminder=False)
            for order, chat_id in reminders:
                await deliver(bot, order, chat_id, reminder=True)
        except Exception:
            logger.exception("Worker step failed")
        await asyncio.sleep(PAUSE_SECONDS)
