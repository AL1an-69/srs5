const app = document.querySelector('#invoice-app');
const form = document.querySelector('#invoice-filters');
const results = document.querySelector('#invoice-results');
const notice = document.querySelector('#invoice-notice');
const csrf = app.querySelector('[name=csrfmiddlewaretoken]').value;
const listUrl = app.dataset.listUrl;
const savedOnly = app.dataset.savedOnly === 'true';
const storageKey = 'retail-invoice-filters-v1';
let listRequest;
let detailRequest;

function feedback(message, error = false) {
  notice.textContent = message;
  notice.className = error ? 'alert alert-danger' : 'visually-hidden';
}

function storeFilters(month, market) {
  try {
    localStorage.setItem(storageKey, JSON.stringify({ month, market }));
  } catch {
    // The form still works if browser storage is disabled.
  }
}

function restoredFilters() {
  try {
    return JSON.parse(localStorage.getItem(storageKey)) || {};
  } catch {
    return {};
  }
}

function listParams(page = '1', fields = new URLSearchParams(location.search)) {
  const params = new URLSearchParams();
  if (!savedOnly) {
    params.set('month', fields.get('month') || '');
    params.set('market', fields.get('market') || '');
  }
  if (page !== '1') params.set('page', page);
  return params;
}

async function refreshList(params, persist = false) {
  listRequest?.abort();
  const controller = new AbortController();
  listRequest = controller;
  const fragment = new URLSearchParams(params);
  fragment.set('fragment', '1');
  results.setAttribute('aria-busy', 'true');
  try {
    const response = await fetch(`${listUrl}?${fragment}`, { signal: controller.signal });
    if (!response.ok) throw new Error('Не удалось обновить список.');
    const html = await response.text();
    if (controller.signal.aborted) return;
    results.innerHTML = html;
    const search = params.toString();
    history.replaceState(null, '', search ? `${listUrl}?${search}` : listUrl);
    if (persist) storeFilters(params.get('month'), params.get('market'));
    feedback(`Список обновлён. Заказов: ${results.querySelector('[data-count]').dataset.count}.`);
  } catch (error) {
    if (error.name !== 'AbortError') feedback('Не удалось обновить список. Повторите попытку.', true);
  } finally {
    if (listRequest === controller) results.removeAttribute('aria-busy');
  }
}

if (form) {
  form.addEventListener('submit', event => {
    event.preventDefault();
    refreshList(listParams('1', new FormData(form)), true);
  });

  document.querySelector('#clear-filters').addEventListener('click', event => {
    event.preventDefault();
    form.elements.month.value = '';
    form.elements.market.value = '';
    refreshList(listParams('1', new FormData(form)), true);
  });

  const params = new URLSearchParams(location.search);
  if (!params.has('month') && !params.has('market')) {
    const saved = restoredFilters();
    for (const field of ['month', 'market']) {
      const control = form.elements[field];
      if ([...control.options].some(option => option.value === saved[field])) {
        control.value = saved[field];
      }
    }
    if (form.elements.month.value || form.elements.market.value) {
      refreshList(listParams('1', new FormData(form)));
    }
  } else {
    storeFilters(form.elements.month.value, form.elements.market.value);
  }
}

results.addEventListener('click', async event => {
  const pageLink = event.target.closest('[data-page]');
  if (pageLink && !event.metaKey && !event.ctrlKey && !event.shiftKey && !event.altKey) {
    event.preventDefault();
    const target = new URL(pageLink.href);
    refreshList(listParams(pageLink.dataset.page, target.searchParams));
    return;
  }
  const button = event.target.closest('[data-save-url]');
  if (!button) return;
  const saved = button.getAttribute('aria-pressed') !== 'true';
  button.disabled = true;
  try {
    const response = await fetch(button.dataset.saveUrl, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrf },
      body: JSON.stringify({ saved }),
    });
    if (!response.ok) throw new Error('Не удалось обновить избранное.');
    const data = await response.json();
    if (savedOnly) {
      await refreshList(listParams(new URLSearchParams(location.search).get('page') || '1'));
    } else {
      button.setAttribute('aria-pressed', String(data.saved));
      button.classList.toggle('btn-outline-danger', data.saved);
      button.classList.toggle('btn-outline-primary', !data.saved);
      button.textContent = data.saved ? 'Убрать' : 'Сохранить';
    }
    feedback(data.saved ? 'Заказ в избранном.' : 'Заказ удалён из избранного.');
  } catch {
    feedback('Не удалось обновить избранное. Повторите попытку.', true);
  } finally {
    button.disabled = false;
  }
});

const modal = document.querySelector('#invoice-details');
const details = document.querySelector('#detail-values');
const detailStatus = document.querySelector('#detail-status');
const detailTitle = document.querySelector('#invoice-title');
const currency = new Intl.NumberFormat('ru-RU', { style: 'currency', currency: 'GBP' });
const integer = new Intl.NumberFormat('ru-RU');

modal.addEventListener('show.bs.modal', async event => {
  const url = event.relatedTarget?.dataset.detailUrl;
  if (!url) return;
  detailRequest?.abort();
  const controller = new AbortController();
  detailRequest = controller;
  detailTitle.textContent = 'Детали заказа';
  detailStatus.textContent = 'Загрузка…';
  detailStatus.hidden = false;
  details.hidden = true;
  try {
    const response = await fetch(url, { signal: controller.signal });
    if (!response.ok) throw new Error();
    const data = await response.json();
    if (controller.signal.aborted) return;
    detailTitle.textContent = `Заказ № ${data.number}`;
    const fields = {
      date: data.date.split('-').reverse().join('.'),
      market: data.market,
      lines: integer.format(data.lines),
      units: integer.format(data.units),
      total: currency.format(data.total),
    };
    for (const [field, value] of Object.entries(fields)) {
      details.querySelector(`[data-field="${field}"]`).textContent = value;
    }
    detailStatus.hidden = true;
    details.hidden = false;
  } catch (error) {
    if (error.name !== 'AbortError') detailStatus.textContent = 'Не удалось загрузить данные заказа.';
  }
});
modal.addEventListener('hide.bs.modal', () => detailRequest?.abort());
