# Быстрый старт

## Статус бота
Бот запущен и работает как @ProblemCatchBot

## Управление ботом

### Просмотр логов
```bash
cd /root/tgbots/chat_monitor_bot
docker compose logs bot -f
```

### Остановка бота
```bash
docker compose down
```

### Запуск бота
```bash
docker compose up -d
```

### Перезапуск бота
```bash
docker compose restart bot
```

## Первоначальная настройка

### 1. Настройка Privacy Mode
**ОБЯЗАТЕЛЬНО!** Отключите Privacy Mode через @BotFather:
1. Напишите `/mybots` в @BotFather
2. Выберите @ProblemCatchBot
3. Bot Settings → Group Privacy → Turn off

### 2. Добавление бота в группу
1. Добавьте @ProblemCatchBot в вашу группу
2. Вы автоматически станете администратором этого чата в боте
3. Запомните или скопируйте chat_id группы

### 3. Получение chat_id группы
Способ 1: Через специального бота
- Добавьте @username_to_id_bot или @getmyid_bot в группу
- Они покажут chat_id

Способ 2: Через логи
- Напишите что-то в группе
- Посмотрите логи бота: `docker compose logs bot`
- В логах будет виден chat_id

### 4. Настройка SMTP
1. Напишите боту в личку: `/start`
2. Выполните команду: `/settings`
3. Введите chat_id вашей группы (например: -1001234567890)
4. Введите email получателя
5. Введите SMTP настройки вашего почтового сервиса

Пример для Gmail:
- Host: smtp.gmail.com
- Port: 587
- Login: ваш@gmail.com
- Password: пароль приложения (App Password)
- From: ваш@gmail.com

### 5. Добавление триггеров
```
/add_trigger -1001234567890 важно
/add_trigger -1001234567890 срочно
/add_trigger -1001234567890 проблема
```

### 6. Просмотр настроек
```
/list_triggers -1001234567890
/stats -1001234567890
/recent -1001234567890
```

## Как работает бот

### Автоматический триггер
Когда в группе кто-то пишет сообщение, содержащее триггер-слово (например "важно"), сообщение автоматически отправляется на настроенный email.

### Ручной триггер
1. Ответьте (Reply) на любое сообщение в группе
2. В тексте ответа упомяните бота: `@ProblemCatchBot`
3. Сообщение будет отправлено на email

## Полезные команды

### Docker
```bash
# Просмотр запущенных контейнеров
docker compose ps

# Просмотр логов базы данных
docker compose logs db

# Просмотр использования ресурсов
docker stats chatmonitor_bot chatmonitor_db

# Полная очистка (удалит все данные!)
docker compose down -v
```

### Бот (в личке с ботом)
```
/start - Начать работу
/help - Справка
/settings - Настроить SMTP
/add_trigger <chat_id> <слово> - Добавить триггер
/remove_trigger <chat_id> <слово> - Удалить триггер
/list_triggers <chat_id> - Список триггеров
/stats <chat_id> - Статистика
/recent <chat_id> - Последние отправки
```

## Структура проекта
```
/root/tgbots/chat_monitor_bot/
├── app/
│   ├── models.py          # Модели БД
│   ├── database.py        # Подключение к БД
│   ├── crud.py            # CRUD операции
│   ├── email_sender.py    # Отправка email
│   └── handlers.py        # Обработчики команд
├── main.py                # Точка входа
├── requirements.txt       # Зависимости
├── Dockerfile
├── docker-compose.yml
└── .env                   # Конфигурация с токеном
```

## Решение проблем

### Бот не отвечает
1. Проверьте, что Privacy Mode выключен
2. Проверьте логи: `docker compose logs bot`

### Email не отправляются
1. Проверьте SMTP настройки
2. Для Gmail используйте App Password, не обычный пароль
3. Проверьте, что триггеры добавлены: `/list_triggers <chat_id>`

### Бот не видит сообщения в группе
1. Privacy Mode должен быть выключен!
2. Перезапустите бота: `docker compose restart bot`
