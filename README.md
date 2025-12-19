# Telegram Chat Monitor Bot

Telegram-бот для мониторинга групповых чатов и отправки сообщений на email по триггерам.

## Возможности

- Работа в нескольких группах одновременно
- Автоматическая отправка сообщений на email по ключевым словам (триггерам)
- Ручная отправка сообщений через упоминание бота
- Настройка SMTP для каждого чата отдельно
- Статистика по сообщениям и отправкам
- История последних отправок

## Технологии

- Python 3.11
- aiogram 3
- PostgreSQL
- SQLAlchemy (async)
- Docker & docker-compose

## Установка и запуск

1. Клонируйте репозиторий или скопируйте файлы проекта

2. Создайте файл `.env` с токеном бота:
```env
BOT_TOKEN=your_bot_token_here
DATABASE_URL=postgresql+asyncpg://botuser:botpass@db:5432/chatmonitor
```

3. Запустите через docker-compose:
```bash
docker-compose up -d --build
```

4. Проверьте логи:
```bash
docker-compose logs -f bot
```

## Использование

### Первоначальная настройка

1. Добавьте бота в вашу группу
2. Вы автоматически становитесь администратором этого чата в боте
3. Напишите боту в личку `/help` для получения инструкций
4. Настройте SMTP через команду `/settings`
5. Добавьте триггеры через `/add_trigger`

### Команды администратора (в личке с ботом)

- `/start` - Начать работу с ботом
- `/help` - Справка по командам
- `/settings` - Настроить SMTP для чата
- `/add_trigger <chat_id> <слово>` - Добавить триггер-слово
- `/remove_trigger <chat_id> <слово>` - Удалить триггер
- `/list_triggers <chat_id>` - Список всех триггеров
- `/stats <chat_id>` - Статистика чата
- `/recent <chat_id>` - Последние 10 отправок

### Как получить chat_id

1. Добавьте бота @username_to_id_bot в группу
2. Или используйте бота @getmyid_bot
3. Chat ID групп обычно начинается с `-100`

### Автоматические триггеры

Когда сообщение в группе содержит любое из заданных слов-триггеров, оно автоматически отправляется на настроенный email.

### Ручной триггер

1. Ответьте (reply) на любое сообщение в группе
2. В тексте ответа упомяните бота: `@your_bot_name`
3. Сообщение будет отправлено на email, даже если не содержит триггеров

## Примеры настройки SMTP

### Gmail
- Host: `smtp.gmail.com`
- Port: `587`
- Login: ваш email
- Password: пароль приложения (App Password)
- From: ваш email

### Yandex
- Host: `smtp.yandex.ru`
- Port: `587`
- Login: ваш email
- Password: пароль
- From: ваш email

### Mail.ru
- Host: `smtp.mail.ru`
- Port: `587`
- Login: ваш email
- Password: пароль
- From: ваш email

## Структура проекта

```
chat_monitor_bot/
├── app/
│   ├── __init__.py
│   ├── models.py          # Модели БД
│   ├── database.py        # Подключение к БД
│   ├── crud.py            # CRUD операции
│   ├── email_sender.py    # Отправка email
│   └── handlers.py        # Обработчики команд
├── main.py                # Точка входа
├── requirements.txt       # Зависимости
├── Dockerfile
├── docker-compose.yml
├── .env                   # Конфигурация
└── README.md
```

## Privacy Mode

**ВАЖНО**: Бот должен работать с выключенным Privacy Mode, чтобы читать все сообщения в группе.

Настройка через @BotFather:
1. Отправьте `/mybots`
2. Выберите вашего бота
3. Bot Settings → Group Privacy
4. Выберите "Turn off"

## Остановка бота

```bash
docker-compose down
```

Для полного удаления с данными:
```bash
docker-compose down -v
```
