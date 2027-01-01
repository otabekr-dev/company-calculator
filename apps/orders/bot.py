import uuid

from aiogram import F, Router
from aiogram.filters import CommandObject, CommandStart
from aiogram.types import CallbackQuery, Message
from asgiref.sync import sync_to_async
from django.db import close_old_connections
from rest_framework.exceptions import APIException

from .models import TelegramLink
from .services import change_order

router = Router()


@sync_to_async
def connect_account(code, chat_id):
    close_old_connections()
    try:
        code = uuid.UUID(code or "")
    except ValueError:
        return "Откройте бота по ссылке из профиля на сайте."

    link = TelegramLink.objects.filter(code=code).first()
    if link is None:
        return "Ссылка устарела. Возьмите новую в профиле."

    link.chat_id = chat_id
    link.code = uuid.uuid4()
    link.save()
    return "Готово! Новые заказы будут приходить сюда."


@sync_to_async
def handle_action(chat_id, data):
    close_old_connections()
    action, order_id = data.split(":")

    for link in TelegramLink.objects.filter(chat_id=chat_id, user__is_active=True).select_related("user"):
        try:
            order = change_order(link.user, int(order_id), action)
            return f"Заказ №{order.pk}: {order.get_status_display()}"
        except APIException as error:
            detail = error.detail
            if isinstance(detail, dict):
                detail = list(detail.values())[0]
            if isinstance(detail, list):
                detail = detail[0]
            # this chat may hold several accounts: try the next one
            if error.status_code != 404:
                return str(detail)

    return "Заказ не найден"


@router.message(CommandStart(), F.chat.type == "private")
async def start(message: Message, command: CommandObject):
    await message.answer(await connect_account(command.args, message.chat.id))


@router.callback_query()
async def pressed(query: CallbackQuery):
    answer = await handle_action(query.from_user.id, query.data)
    # a popup; the worker sends the new status with the next buttons
    await query.answer(answer, show_alert=True)
    if query.message:
        try:
            await query.message.edit_reply_markup(reply_markup=None)
        except Exception:
            pass
