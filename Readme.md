# Прилавок (company-calculator)

[O‘zbekcha](#ozbekcha) | [English](#english) | [Русский](#russian)

**Stack:** Python 3.13, Django, Django REST Framework, SimpleJWT, PostgreSQL 16, Redis 7, Docker, HTML / CSS / JavaScript

---

<a id="ozbekcha"></a>
## O‘zbekcha

### Loyiha haqida
Yetkazib beruvchilar uchun ombor va foyda hisobi, xaridorlar uchun esa mahsulotlar katalogi. Excel formulalarini bilmaydigan odam hisobni tugmalar orqali yuritadi. Interfeys rus tilida.

### Imkoniyatlar
- **Yetkazib beruvchi:** telefon raqami bilan ro‘yxatdan o‘tadi, mahsulot va kelgan partiyalarni qo‘shadi, sotilgan, buzilgan yoki yo‘qolgan tovarni belgilaydi, xatoni bekor qiladi.
- **Hisobotlar:** qoldiq; hafta, oy va yil bo‘yicha tushum, foyda va zarar; barcha yoki tanlangan mahsulotlar.
- **Xaridor:** akkauntsiz katalogni ko‘radi, qidiradi va sotuvchi bilan bog‘lanadi. Tannarx va foyda unga ko‘rinmaydi.

### Qoidalar
- Sotuv narxi = tannarx + foiz. Masalan, 100 + 15% = 115.
- Tovar avval muddati yaqin partiyadan, keyin eskisidan olinadi.
- Katalogda ko‘rinishi uchun: admin foydalanuvchini tasdiqlagan, aloqa telefoni kiritilgan va mahsulot e’lon qilingan bo‘lishi kerak.

---

<a id="english"></a>
## English

### About
Stock and profit tracking for suppliers, plus a public product catalog for customers. It replaces spreadsheets with a few buttons. The interface is in Russian.

### Features
- **Suppliers:** register with a phone number, add products and deliveries, write off sold, damaged, lost or spoiled goods, and undo mistakes.
- **Reports:** current stock; weekly, monthly and yearly revenue, profit and loss for all or chosen products.
- **Customers:** browse and search the catalog without an account and contact the supplier. They never see cost or profit.

### Rules
- Selling price = cost + markup percent. Example: 100 + 15% = 115.
- Stock is taken from the batch that expires first, then from the oldest.
- A product appears in the catalog only if the admin approved the supplier, the profile has a contact phone, and the product is published.

---

<a id="russian"></a>
## Русский

### О проекте
Учёт товара и прибыли для поставщиков и открытый каталог для покупателей. Вместо формул в Excel достаточно нажимать кнопки.

### Возможности
- **Поставщик:** регистрируется по номеру телефона, добавляет товары и поступления, списывает проданное, повреждённое, потерянное и испорченное, отменяет ошибки.
- **Отчёты:** остатки; выручка, прибыль и потери за неделю, месяц и год по всем или выбранным товарам.
- **Покупатель:** без регистрации смотрит каталог, ищет товары и связывается с поставщиком. Закупочную цену и прибыль он не видит.

### Правила
- Цена продажи = закупка + наценка. Например, 100 + 15% = 115.
- Сначала списывается партия с ближайшим сроком годности, затем самая старая.
- Товар виден в каталоге, только если администратор одобрил поставщика, в профиле указан телефон и товар опубликован.

---

## Run / Ishga tushirish / Запуск

Create `.env` next to `manage.py`: `db_name`, `db_user`, `db_password` and your Django secret key.

```bash
docker compose up --build
docker compose exec web python manage.py createsuperuser
docker compose exec web python manage.py test
```

| Page | Address |
|---|---|
| Catalog | http://localhost:8000/ |
| Supplier login | http://localhost:8000/#login |
| Registration | http://localhost:8000/#register |
| Admin | http://localhost:8000/admin/ |

## API

| Path | Methods |
|---|---|
| `/api/auth/register/`, `/api/auth/token/`, `/api/auth/token/refresh/` | POST |
| `/api/auth/profile/` | GET, PATCH |
| `/api/products/`, `/api/batches/` | GET, POST |
| `/api/products/{id}/`, `/api/batches/{id}/` | GET, PATCH, DELETE |
| `/api/sold/` | POST |
| `/api/sold/{action_id}/` | DELETE |
| `/api/reports/stock/`, `/api/reports/sales/?period=week\|month\|year` | GET |
| `/api/catalog/`, `/api/catalog/{id}/` | GET |

## Status

Development setup. Not yet production ready: it still uses the Django development server.