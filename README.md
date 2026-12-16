# СРС № 5. Розничные продажи

Самостоятельный проект Django с локальным Tabler Core 1.8.2. Страницы: обзор, заказы, избранное.

## Запуск

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python manage.py migrate
.venv/bin/python manage.py import_invoices data/invoices.csv
.venv/bin/python manage.py runserver
```

Откройте http://127.0.0.1:8000/. В Windows используйте `.venv\Scripts\python.exe`. Команда импорта загружает 4 809 заказов из CSV и создаёт записи в локальной SQLite. Вход не требуется: избранное связано с текущей сессией браузера. Настройки фильтра месяца и страны хранятся отдельно в localStorage.

## Данные

Daqing Chen, UCI Machine Learning Repository, [Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail). В данные проекта включены реальные заказы за октябрь и ноябрь 2011 года. Из строк с положительными количеством и ценой рассчитаны число строк, количество товара и сумма в GBP. Отмены и строки без положительной суммы исключены. Идентификаторы покупателей не экспортированы. Повторить преобразование при наличии оригинального Excel можно командой `python data/prepare_invoices.py "Online Retail.xlsx" data/invoices.csv`, установив openpyxl для этого шага.

[Tabler](https://github.com/tabler/tabler) распространяется по лицензии MIT. Локальные файлы находятся в `static/vendor/tabler`.
