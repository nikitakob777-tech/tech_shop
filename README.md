# SDN — интернет-магазин электроники (Python / Django)

Учебный проект. Переписан с Node.js + React на **Django + PostgreSQL**, запускается в **Docker**.

## Что умеет
- каталог товаров, фильтры по типу и бренду, пагинация (9 товаров на странице);
- карточка товара с характеристиками;
- регистрация и вход по email, корзина (добавить / уменьшить / удалить), итоговая сумма;
- админ-панель магазина (роль `ADMIN`): добавление типов, брендов, товаров с картинкой и характеристиками, удаление товаров;
- стандартная админка Django: `/django-admin/`.

## Что изменилось по сравнению с Node-версией
| Было | Стало |
|---|---|
| Express, REST API (`/api/...`) | Django views и шаблоны |
| React + MobX + Bootstrap | шаблоны Django + Bootstrap 5 (тот же тёмный стиль) |
| JWT в `localStorage` | сессии Django (cookie `HttpOnly`) + CSRF-защита |
| bcrypt | PBKDF2 (встроенный хешер Django) |
| Sequelize | Django ORM, миграции в `shop/migrations/` |
| `role` можно было передать при регистрации | роль всегда `USER`; админа назначают через `createsuperuser` или `/django-admin/` |
| `.env` в `server/` | `.env` в корне (имена переменных `DB_*`, `SECRET_KEY` те же) |

Не переносились: модель `Rating` и связь «тип–бренд» (в исходном коде они не использовались), кнопка «Оформить заказ» (в исходнике тоже была без действия).

## Структура
```
config/          настройки проекта (settings.py, urls.py)
shop/            приложение: models, views, forms, admin, templates, static, tests
Dockerfile
docker-compose.yml
requirements.txt
.env.example
```

## Запуск без Docker (Windows, PowerShell)
Нужны Python 3.12+ и PostgreSQL.
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

copy .env.example .env        # затем откройте .env и впишите свой SECRET_KEY и пароль БД
# создайте в PostgreSQL базу и пользователя из .env (pgAdmin или psql)

python manage.py migrate
python manage.py createsuperuser     # первый администратор
python manage.py seed_demo           # по желанию: демо-товары
python manage.py runserver
```
Откройте http://127.0.0.1:8000. Для локальной разработки в `.env` можно поставить `DEBUG=1`.
Если PowerShell не даёт активировать окружение: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

**VS Code:** `Ctrl+Shift+P` → *Python: Select Interpreter* → выберите `.venv`. (Ядро для ноутбуков, если нужно: `pip install ipykernel`, затем выберите это же окружение как kernel.)

## Запуск в Docker
```powershell
copy .env.example .env      # впишите SECRET_KEY и DB_PASSWORD
docker compose up --build
```
Сайт: http://localhost:8000. В соседнем терминале:
```powershell
docker compose exec web python manage.py createsuperuser
docker compose exec web python manage.py seed_demo
```
Остановить: `docker compose down` (данные сохраняются в томах). Удалить вместе с данными: `docker compose down -v`.

## Тесты
```powershell
python manage.py test
```

## GitHub
```powershell
git init
git add .
git commit -m "Django-версия магазина SDN"
git branch -M main
git remote add origin https://github.com/<ваш-логин>/<новый-репозиторий>.git
git push -u origin main
```
Перед `git add` проверьте, что файл `.env` не попадает в коммит (`git status` не должен его показывать).

## Ограничения
- Картинки отдаёт сам Django — это нормально для учебного проекта; в продакшене их раздают через nginx или облачное хранилище.
- Bootstrap и шрифт подключаются с CDN, нужен интернет.
