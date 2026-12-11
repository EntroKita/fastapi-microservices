# Итоговая домашняя работа — ToDo и Short URL

В рамках работы разработаны два самостоятельных микросервиса на FastAPI. Каждый сервис использует собственную базу SQLite, автоматически создаёт таблицу при запуске и предоставляет документацию Swagger UI по адресу `/docs`.

## Возможности сервисов

| Сервис | Метод и путь | Назначение |
|---|---|---|
| ToDo | `POST /items` | Создать задачу с названием, необязательным описанием и статусом выполнения |
| ToDo | `GET /items` | Получить список задач |
| ToDo | `GET /items/{item_id}` | Получить задачу по ID |
| ToDo | `PUT /items/{item_id}` | Обновить задачу |
| ToDo | `DELETE /items/{item_id}` | Удалить задачу |
| Short URL | `POST /shorten` | Создать короткую ссылку для исходного URL |
| Short URL | `GET /{short_id}` | Перенаправить на исходный URL со статусом `307` |
| Short URL | `GET /stats/{short_id}` | Получить идентификатор ссылки и исходный URL в JSON |

## Хранение данных и проверка

У каждого сервиса свой Dockerfile. В контейнерах приложения запускаются через Uvicorn на порту 80, а файлы SQLite хранятся в `/app/data`. К этому каталогу подключаются отдельные именованные тома Docker.

Работа API проверена локально через `curl`. Для проверки томов созданы задача и короткая ссылка. Затем оба контейнера были удалены и заново созданы с теми же томами. Задача осталась доступна, а короткая ссылка по-прежнему перенаправляла на исходный URL и возвращала сведения о нём через `/stats/{short_id}`.

## Docker Hub

Оба образа собраны и опубликованы на Docker Hub с тегом `latest`.

- [ToDo — falfafel/todo:latest](https://hub.docker.com/r/falfafel/todo/tags)
- [Short URL — falfafel/shorturl:latest](https://hub.docker.com/r/falfafel/shorturl/tags)

## Как запустить локально

Откройте терминал в папке проекта. В окружении Python 3.14 установите зависимости:

```bash
./.venv/bin/python -m pip install -r todo/requirements.txt -r shorturl/requirements.txt
```

Запустите ToDo в первом терминале:

```bash
./.venv/bin/python -m uvicorn todo.main:app --port 8000
```

Во втором терминале откройте ту же папку и запустите Short URL:

```bash
./.venv/bin/python -m uvicorn shorturl.main:app --port 8001
```

## Как запустить через Docker

Остановите локальные сервисы, если они уже занимают порты 8000 и 8001. Сначала создайте два тома для баз данных, затем запустите контейнеры. Docker сам скачает образы, если их ещё нет на компьютере.

```bash
docker volume create todo_data
docker volume create shorturl_data
docker run -d --name homework-todo -p 8000:80 -v todo_data:/app/data falfafel/todo:latest
docker run -d --name homework-shorturl -p 8001:80 -v shorturl_data:/app/data falfafel/shorturl:latest
```

При любом способе запуска запросы можно попробовать в браузере через [ToDo /docs](http://localhost:8000/docs) и [Short URL /docs](http://localhost:8001/docs).

## Как запустить через Docker Compose

Освободите порты 8000 и 8001, если сервисы уже запущены другим способом. В папке проекта выполните:

```bash
docker compose up -d
```

Compose скачает образы при необходимости и создаст свои именованные тома для баз данных. ToDo будет доступен на порту 8000, Short URL — на порту 8001. Чтобы остановить оба сервиса и сохранить данные в томах, выполните `docker compose down`.
