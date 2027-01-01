from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

BUTTONS = {
    "new": [("✅ Принять", "accept"), ("❌ Отклонить", "reject")],
    "accepted": [("💰 Продано", "confirm"), ("Отменить", "cancel")],
}


def order_text(order, reminder=False):
    title = "⏰ Заказ ждёт ответа" if reminder else f"Заказ: {order.get_status_display()}"
    lines = [
        f"{title} (№{order.pk})",
        f"{order.product_name}: {order.quantity.normalize():f}",
        f"Цена за единицу: {order.price} сум",
        f"Клиент: {order.customer_name}",
        f"Телефон: {order.customer_phone}",
    ]
    if order.customer_telegram:
        lines.append(f"Telegram: @{order.customer_telegram.lstrip('@')}")
    if order.customer_address:
        lines.append(f"Адрес: {order.customer_address}")
    if order.comment:
        lines.append(f"Комментарий: {order.comment}")
    return "\n".join(lines)


def order_keyboard(order):
    row = []
    for text, action in BUTTONS.get(order.status, []):
        row.append(InlineKeyboardButton(text=text, callback_data=f"{action}:{order.pk}"))
    if not row:
        return None
    return InlineKeyboardMarkup(inline_keyboard=[row])
