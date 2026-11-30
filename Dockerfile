# Cactus Bot: one small container that runs the Discord bot.
FROM python:3.13-slim

# Show log lines immediately and do not write .pyc files
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

# Dependencies first, so a rebuild after a code change is fast
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY bot.py config.py ./
COPY cogs ./cogs
COPY utils ./utils

# Run as an ordinary user that can write only to the data folder
RUN useradd --create-home --uid 1000 bot \
    && mkdir -p /app/data \
    && chown bot:bot /app/data
USER bot

# The /link table lives here; compose.yaml keeps it in a volume
ENV DATA_DIR=/app/data
VOLUME /app/data

CMD ["python", "bot.py"]
