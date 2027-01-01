import asyncio

from aiogram import Bot
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.orders.worker import run


async def main():
    async with Bot(settings.TELEGRAM_BOT_TOKEN) as bot:
        await run(bot)


class Command(BaseCommand):
    help = "Sends order notifications"

    def handle(self, *args, **options):
        if not settings.TELEGRAM_BOT_TOKEN:
            raise CommandError("TELEGRAM_BOT_TOKEN is empty")
        asyncio.run(main())
