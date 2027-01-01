const app = document.getElementById('app');
const UNITS = {piece: 'шт', kg: 'кг', litre: 'л'};
const store = localStorage;

function esc(v) {
  return String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}
const money = v => Number(v).toLocaleString('ru-RU', {maximumFractionDigits: 2}) + ' сум';
const num = v => Number(v).toLocaleString('ru-RU', {maximumFractionDigits: 3});
const today = () => new Date().toLocaleDateString('en-CA');

function toast(text, bad) {
  const t = document.getElementById('toast');
  t.textContent = text;
  t.className = bad ? 'bad' : '';
  t.style.display = 'block';
  clearTimeout(t.timer);
  t.timer = setTimeout(() => t.style.display = 'none', 4000);
}

function errorText(data) {
  if (!data) return 'Ошибка сервера';
  if (typeof data === 'string') return data;
  const parts = [];
  for (const value of Object.values(data)) parts.push([].concat(value).join(' '));
  return parts.join(' ');
}

function logout() {
  for (const key of ['access', 'refresh', 'actions']) store.removeItem(key);
  location.hash = '#login';
}

async function api(url, method = 'GET', body, retry = true) {
  const headers = {};
  const open = url.startsWith('/api/catalog') || url === '/api/orders/' || url.endsWith('/register/') || url.includes('/token/');
  if (!open && store.access) headers.Authorization = 'Bearer ' + store.access;
  let payload = body;
  if (body && !(body instanceof FormData)) {
    headers['Content-Type'] = 'application/json';
    payload = JSON.stringify(body);
  }
  const res = await fetch(url, {method, headers, body: payload});
  if (res.status === 401 && !open) {
    if (retry && store.refresh) {
      const r = await fetch('/api/auth/token/refresh/', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({refresh: store.refresh})});
      if (r.ok) {
        const t = await r.json();
        store.access = t.access;
        if (t.refresh) store.refresh = t.refresh;
        return api(url, method, body, false);
      }
    }
    logout();
    throw new Error('Войдите заново');
  }
  const data = res.status === 204 ? null : await res.json().catch(() => null);
  if (!res.ok) throw new Error(errorText(data));
  return data;
}

async function all(url) {
  let data = await api(url);
  if (Array.isArray(data)) return data;
  const list = data.results;
  while (data.next) {
    const next = new URL(data.next);
    data = await api(next.pathname + next.search);
    list.push(...data.results);
  }
  return list;
}

function onSubmit(form, action) {
  form.onsubmit = async e => {
    e.preventDefault();
    const button = e.submitter;
    if (button) button.disabled = true;
    try { await action(new FormData(form)); }
    catch (err) { toast(err.message, true); }
    if (button) button.disabled = false;
  };
}

function field(label, name, type = 'text', value = '', extra = '') {
  return `<label>${label}<input name="${name}" type="${type}" value="${esc(value)}" ${extra}></label>`;
}

function modal(html) {
  const d = document.createElement('dialog');
  d.innerHTML = html + '<p><button type="button" class="soft">Закрыть</button></p>';
  document.body.append(d);
  d.querySelector('p:last-child button').onclick = () => d.close();
  d.onclose = () => d.remove();
  d.showModal();
  return d;
}

async function catalog() {
  app.innerHTML = `<h1>Товары поставщиков</h1><form class="row"><label>Поиск<input name="q" placeholder="Например, шампунь"></label><button>Найти</button></form><div class="grid"></div><p class="row"></p>`;
  const grid = app.querySelector('.grid'), more = app.querySelector('p');
  const found = {};
  grid.onclick = e => {
    const id = e.target.dataset.order;
    if (id) orderForm(found[id]);
  };
  async function load(page, q) {
    const data = await api(`/api/catalog/?page=${page}&search=${encodeURIComponent(q)}`);
    if (page === 1) grid.innerHTML = data.count ? '' : '<p>Ничего не найдено. Попробуйте другое слово.</p>';
    for (const p of data.results) {
      found[p.id] = p;
      const s = p.supplier, tg = s.telegram_username.replace('@', '');
      grid.insertAdjacentHTML('beforeend', `<article class="card">${p.image ? `<img src="${esc(p.image)}" alt="${esc(p.name)}">` : ''}
        <h3>${esc(p.name)}</h3><p class="muted">${esc(p.description)}</p>
        ${p.price ? `<span class="tag">${money(p.price)}</span> за ${esc(p.unit.toLowerCase())}` : ''}
        <p>${esc(p.availability)}</p>${p.price ? `<button data-order="${p.id}">Заказать</button>` : ''}<p><b>${esc(s.business_name)}</b><br><span class="muted">${esc(s.address)}</span><br>
        <a href="tel:${esc(s.contact_phone)}">Позвонить ${esc(s.contact_phone)}</a>
        ${tg ? `<br><a href="https://t.me/${encodeURIComponent(tg)}" target="_blank" rel="noopener">Написать в Telegram</a>` : ''}</p></article>`);
    }
    more.innerHTML = data.next ? '<button class="soft">Показать ещё</button>' : '';
    if (data.next) more.firstChild.onclick = () => load(page + 1, q).catch(e => toast(e.message, true));
  }
  onSubmit(app.querySelector('form'), f => load(1, f.get('q')));
  try { await load(1, ''); }
  catch (e) { grid.innerHTML = `<p>Не удалось загрузить каталог: ${esc(e.message)}</p>`; }
}

async function signIn(phone, password) {
  for (const key of ['access', 'refresh', 'actions']) store.removeItem(key);
  const t = await api('/api/auth/token/', 'POST', {phone: phone.replaceAll(' ', ''), password});
  store.access = t.access;
  store.refresh = t.refresh;
  location.hash = '#products';
}

function login() {
  app.innerHTML = `<form class="card narrow"><h1>Вход для поставщиков</h1>${field('Телефон', 'phone', 'tel', '+998', 'required')}${field('Пароль', 'password', 'password', '', 'required')}<button>Войти</button> <a href="#register">Регистрация</a></form>`;
  onSubmit(app.querySelector('form'), async f => {
    await signIn(f.get('phone'), f.get('password'));
  });
}

function register() {
  app.innerHTML = `<form class="card narrow"><h1>Регистрация поставщика</h1>${field('Ваше имя', 'first_name')}${field('Телефон для входа', 'phone', 'tel', '+998', 'required')}${field('Пароль', 'password', 'password', '', 'required')}${field('Название магазина', 'business_name', 'text', '', 'required')}${field('Телефон для клиентов', 'contact_phone', 'tel', '+998', 'required')}${field('Telegram (без @)', 'telegram_username')}${field('Адрес', 'address')}<button>Зарегистрироваться</button></form>`;
  onSubmit(app.querySelector('form'), async f => {
    await api('/api/auth/register/', 'POST', Object.fromEntries(f));
    await signIn(f.get('phone'), f.get('password'));
    toast('Аккаунт создан');
  });
}

function productForm(p) {
  const units = p ? '' : '<label>Единица<select name="unit"><option value="piece">Штука</option><option value="kg">Килограмм</option><option value="litre">Литр</option></select></label>';
  const d = modal(`<form><h3>${p ? 'Изменить товар' : 'Новый товар'}</h3>${field('Название', 'name', 'text', p?.name, 'required')}${units}<label>Описание<textarea name="description">${esc(p?.description)}</textarea></label>${field('Фото (до 5 МБ)', 'image', 'file', '', 'accept="image/*"')}<label><input type="checkbox" name="published" ${p?.is_published ? 'checked' : ''}>Показывать в каталоге</label><button>Сохранить</button></form>`);
  onSubmit(d.querySelector('form'), async f => {
    f.set('is_published', f.has('published'));
    f.delete('published');
    if (!f.get('image').size) f.delete('image');
    await api(p ? `/api/products/${p.id}/` : '/api/products/', p ? 'PATCH' : 'POST', f);
    d.close();
    toast('Товар сохранён');
    route();
  });
}

function goodsForm(p) {
  const d = modal(`<form><h3>Поступление: ${esc(p.name)}</h3>${field('Количество, ' + UNITS[p.unit], 'quantity', 'number', '', 'required step="0.001" min="0.001"')}${field('Цена закупки за единицу', 'cost_price', 'number', '', 'required step="0.01" min="0"')}${field('Ваша наценка, %', 'percent', 'number', '', 'required step="0.01" min="0"')}<p class="muted" id="price"></p>${field('Срок годности (если есть)', 'expiry_date', 'date')}<button>Добавить</button></form>`);
  const form = d.querySelector('form');
  form.oninput = () => {
    d.querySelector('#price').textContent = 'Цена продажи: ' + money(form.cost_price.value * (1 + form.percent.value / 100));
  };
  onSubmit(form, async f => {
    const body = Object.fromEntries(f);
    body.product = p.id;
    if (!body.expiry_date) delete body.expiry_date;
    await api('/api/batches/', 'POST', body);
    d.close();
    toast('Товар поступил');
    route();
  });
}

function sellForm(p) {
  const d = modal(`<form><h3>Списать: ${esc(p.name)}</h3>${field('Количество, ' + UNITS[p.unit], 'quantity', 'number', '', 'required step="0.001" min="0.001"')}<label>Что случилось<select name="kind"><option value="sold">Продано</option><option value="damaged">Повреждено</option><option value="lost">Потеряно</option><option value="spoiled">Испорчено</option></select></label>${field('Дата', 'sold_date', 'date', today(), `required max="${today()}"`)}<button>Сохранить</button></form>`);
  onSubmit(d.querySelector('form'), async f => {
    const body = Object.fromEntries(f);
    body.product = p.id;
    const res = await api('/api/sold/', 'POST', body);
    const actions = JSON.parse(store.actions || '[]');
    actions.unshift({id: res.action_id, text: `${p.name}: ${body.quantity} ${UNITS[p.unit]}, ${body.sold_date}`});
    store.actions = JSON.stringify(actions.slice(0, 10));
    d.close();
    toast('Сохранено');
    route();
  });
}

async function remove(url) {
  if (!confirm('Удалить? Это нельзя отменить.')) return false;
  try { await api(url, 'DELETE'); toast('Удалено'); route(); return true; }
  catch (e) { toast(e.message, true); return false; }
}

async function history(p) {
  const batches = (await all('/api/batches/')).filter(b => b.product === p.id);
  let rows = '';
  for (const b of batches) rows += `<p>${num(b.quantity)} ${UNITS[p.unit]}, закупка ${money(b.cost_price)}, продажа ${money(b.sell_price)} ${b.expiry_date ? ', годен до ' + b.expiry_date : ''} <button class="del" data-id="${b.id}">Удалить</button></p>`;
  const d = modal(`<h3>Поступления: ${esc(p.name)}</h3>${rows || '<p>Пока нет поступлений.</p>'}`);
  for (const button of d.querySelectorAll('[data-id]')) {
    button.onclick = async () => { if (await remove(`/api/batches/${button.dataset.id}/`)) d.close(); };
  }
}

async function products() {
  const [list, stock] = await Promise.all([all('/api/products/'), api('/api/reports/stock/')]);
  const left = {};
  for (const row of stock) left[row.id] = row;
  app.innerHTML = `<h1>Мои товары</h1><p><button id="add">Добавить товар</button></p><div class="grid"></div><h3 style="margin-top:28px">Последние списания</h3><div id="undo"></div>`;
  app.querySelector('#add').onclick = () => productForm();
  const grid = app.querySelector('.grid');
  if (!list.length) grid.innerHTML = '<p>Добавьте первый товар, затем отметьте поступление.</p>';
  for (const p of list) {
    const s = left[p.id] || {available: 0, expired: 0};
    const card = document.createElement('article');
    card.className = 'card';
    card.innerHTML = `<h3>${esc(p.name)}</h3><p>Осталось: <b>${num(s.available)} ${UNITS[p.unit]}</b>${Number(s.expired) ? `<br>Просрочено: ${num(s.expired)}` : ''}<br><span class="muted">${p.is_published ? 'Виден в каталоге' : 'Скрыт из каталога'}</span></p>
      <div class="row"><button data-a="sell">Списать</button><button class="soft" data-a="goods">Поступление</button></div><div class="row"><button class="soft" data-a="edit">Изменить</button><button class="soft" data-a="history">Партии</button><button class="del" data-a="del">Удалить</button></div>`;
    const acts = {sell: () => sellForm(p), goods: () => goodsForm(p), edit: () => productForm(p), history: () => history(p).catch(e => toast(e.message, true)), del: () => remove(`/api/products/${p.id}/`)};
    for (const b of card.querySelectorAll('button')) b.onclick = acts[b.dataset.a];
    grid.append(card);
  }
  const actions = JSON.parse(store.actions || '[]'), box = app.querySelector('#undo');
  if (!actions.length) box.textContent = 'Здесь появятся списания, сделанные на этом устройстве.';
  for (const a of actions) {
    const line = document.createElement('p');
    line.innerHTML = `${esc(a.text)} <button class="soft">Отменить</button>`;
    line.querySelector('button').onclick = async () => {
      try {
        await api(`/api/sold/${a.id}/`, 'DELETE');
        store.actions = JSON.stringify(actions.filter(x => x.id !== a.id));
        toast('Отменено');
        route();
      } catch (e) { toast(e.message, true); }
    };
    box.append(line);
  }
}

async function reports() {
  const [list, stock] = await Promise.all([all('/api/products/'), api('/api/reports/stock/')]);
  let checks = '', rows = '';
  for (const p of list) checks += `<label><input type="checkbox" name="products" value="${p.id}">${esc(p.name)}</label>`;
  for (const s of stock) rows += `<tr><td>${esc(s.name)}</td><td>${num(s.arrived)} ${UNITS[s.unit]}</td><td>${num(s.gone)}</td><td>${num(s.available)}</td><td>${num(s.expired)}</td></tr>`;
  app.innerHTML = `<h1>Отчёты</h1><form class="card"><div class="row"><label>Период<select name="period"><option value="week">Неделя</option><option value="month" selected>Месяц</option><option value="year">Год</option></select></label>${field('Любой день периода', 'date', 'date', today(), 'required')}</div><details><summary>Выбрать товары (иначе все)</summary>${checks}</details><p><button>Показать</button></p></form><div id="result"></div>
    <h1 style="margin-top:28px">Склад сейчас</h1><div class="scroll"><table><tr><th>Товар</th><th>Поступило</th><th>Ушло</th><th>Осталось</th><th>Просрочено</th></tr>${rows}</table></div>`;
  const form = app.querySelector('form');
  onSubmit(form, async f => {
    const data = await api('/api/reports/sales/?' + new URLSearchParams(f));
    const t = data.total;
    let body = '';
    for (const p of data.products) body += `<tr><td>${esc(p.name)}</td><td>${num(p.sold)} ${UNITS[p.unit]}</td><td>${money(p.revenue)}</td><td>${money(p.profit)}</td><td>${money(p.loss)}</td></tr>`;
    app.querySelector('#result').innerHTML = `<p>С ${data.start} по ${data.end}. Прибыль минус потери: <span class="tag">${money(t.profit - t.loss)}</span></p><div class="scroll"><table><tr><th>Товар</th><th>Продано</th><th>Выручка</th><th>Прибыль</th><th>Потери</th></tr>${body}<tr><th>Итого</th><th></th><th>${money(t.revenue)}</th><th>${money(t.profit)}</th><th>${money(t.loss)}</th></tr></table></div>`;
  });
  form.requestSubmit();
}

async function profile() {
  const p = await api('/api/auth/profile/');
  app.innerHTML = `<h1>Мой магазин</h1><div class="two">
    <form class="card">${field('Название магазина', 'business_name', 'text', p.business_name, 'required')}${field('Телефон для клиентов', 'contact_phone', 'tel', p.contact_phone, 'required')}${field('Telegram (без @)', 'telegram_username', 'text', p.telegram_username)}${field('Адрес', 'address', 'text', p.address)}<button>Сохранить</button></form>
    <aside><p class="muted">Так клиенты видят ваши контакты</p><div class="card preview"></div><p><button type="button" class="del">Выйти из аккаунта</button></p></aside></div>`;
  const form = app.querySelector('form');
  const preview = () => {
    const tg = form.telegram_username.value.replace('@', '');
    app.querySelector('.preview').innerHTML = `<h3>${esc(form.business_name.value || 'Название магазина')}</h3><p class="muted">${esc(form.address.value)}</p><p>Позвонить ${esc(form.contact_phone.value)}${tg ? '<br>Telegram: @' + esc(tg) : ''}</p>`;
  };
  form.oninput = preview;
  preview();
  telegramBlock().catch(e => toast(e.message, true));
  app.querySelector('.del').onclick = logout;
  onSubmit(form, async f => {
    await api('/api/auth/profile/', 'PATCH', Object.fromEntries(f));
    toast('Сохранено');
  });
}

function orderForm(p) {
  const d = modal(`<form><h3>Заказ: ${esc(p.name)}</h3><p class="muted">${money(p.price)} за ${esc(p.unit.toLowerCase())}. Поставщик свяжется с вами.</p>${field('Количество', 'quantity', 'number', '1', 'required step="0.001" min="0.001"')}${field('Ваше имя', 'customer_name', 'text', '', 'required')}${field('Ваш телефон', 'customer_phone', 'tel', '+998', 'required')}${field('Ваш Telegram (без @, если есть)', 'customer_telegram')}${field('Адрес доставки (если нужна)', 'customer_address')}${field('Комментарий', 'comment')}<button>Отправить заказ</button></form>`);
  onSubmit(d.querySelector('form'), async f => {
    const body = Object.fromEntries(f);
    body.product = p.id;
    await api('/api/orders/', 'POST', body);
    d.close();
    toast('Заказ отправлен');
  });
}

const ORDER_BUTTONS = {
  new: '<div class="row"><button data-a="accept">Принять</button><button class="del" data-a="reject">Отклонить</button></div>',
  accepted: '<div class="row"><button data-a="confirm">Продано</button><button class="del" data-a="cancel">Отменить</button></div>'
};

async function orders() {
  const list = await all('/api/orders/mine/');
  app.innerHTML = '<h1>Заказы</h1><div class="grid"></div>';
  const grid = app.querySelector('.grid');
  if (!list.length) grid.innerHTML = '<p>Заказов пока нет.</p>';
  for (const o of list) {
    const card = document.createElement('article');
    card.className = 'card';
    card.innerHTML = `<h3>№${o.id}: ${esc(o.product_name)}</h3><p>Количество: <b>${num(o.quantity)}</b><br>Цена: ${money(o.price)}<br>${esc(o.customer_name)}, <a href="tel:${esc(o.customer_phone)}">${esc(o.customer_phone)}</a>${o.customer_telegram ? '<br>Telegram: @' + esc(o.customer_telegram.replace('@', '')) : ''}<br>${esc(o.customer_address)}<br><span class="muted">${esc(o.comment)}</span></p><p><b>${esc(o.status_display)}</b></p>${ORDER_BUTTONS[o.status] || ''}`;
    for (const b of card.querySelectorAll('button')) {
      b.onclick = async () => {
        if (!confirm(b.textContent + '?')) return;
        try { await api(`/api/orders/${o.id}/${b.dataset.a}/`, 'POST'); route(); }
        catch (e) { toast(e.message, true); }
      };
    }
    grid.append(card);
  }
}

async function telegramBlock() {
  const t = await api('/api/telegram/');
  const box = document.createElement('div');
  box.className = 'card';
  box.innerHTML = t.connected
    ? '<h3>Telegram подключён</h3><button class="del">Отключить</button>'
    : `<h3>Заказы в Telegram</h3><p><a href="${esc(t.link)}" target="_blank" rel="noopener">Подключить бота</a>, нажмите Start, затем обновите эту страницу.</p>`;
  const off = box.querySelector('button');
  if (off) off.onclick = async () => {
    try { await api('/api/telegram/', 'DELETE'); route(); }
    catch (e) { toast(e.message, true); }
  };
  app.querySelector('aside').prepend(box);
}

const pages = {catalog, login, register, products, orders, reports, profile};

async function route() {
  let name = location.hash.slice(1) || 'catalog';
  if (!pages[name]) name = 'catalog';
  if (['products', 'orders', 'reports', 'profile'].includes(name) && !store.access) name = 'login';
  const links = store.access && !['login', 'register'].includes(name)
    ? [['catalog', 'Каталог'], ['products', 'Мои товары'], ['orders', 'Заказы'], ['reports', 'Отчёты'], ['profile', 'Профиль']]
    : [];
  let nav = '';
  for (const [id, text] of links) nav += `<a href="#${id}" class="${id === name ? 'on' : ''}">${text}</a>`;
  document.getElementById('nav').innerHTML = nav;
  try { await pages[name](); }
  catch (e) { toast(e.message, true); }
}

window.onhashchange = () => {
  for (const d of document.querySelectorAll('dialog')) d.remove();
  route();
};
route();
