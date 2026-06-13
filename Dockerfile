# Використовуємо офіційний легкий образ Python
FROM python:3.10-slim

# Встановлюємо робочу директорію всередині контейнера
WORKDIR /app

# Копіюємо всі файли з репозиторію в контейнер
COPY . /app

# Встановлюємо залежності з requirements.txt, який лежить у BotGame
RUN pip install --no-cache-dir -r BotGame/requirements.txt

# Команда для запуску бота (вказуємо правильний шлях до main.py)
CMD ["python", "BotGame/main.py"]
