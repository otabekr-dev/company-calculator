import asyncio

from aiogram import Bot, Dispatcher
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.orders.bot import router


async def main():
    async with Bot(settings.TELEGRAM_BOT_TOKEN) as bot:
        dispatcher = Dispatcher()
        dispatcher.include_router(router)
        await dispatcher.start_polling(bot)


class Command(BaseCommand):
    help = "Runs the Telegram bot"

    def handle(self, *args, **options):
        if not settings.TELEGRAM_BOT_TOKEN:
            raise CommandError("TELEGRAM_BOT_TOKEN is empty")
        asyncio.run(main())
