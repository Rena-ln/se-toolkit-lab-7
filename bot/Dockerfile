# SE Toolkit Bot Dockerfile
FROM python:3.14-slim

WORKDIR /app

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv

# Copy project files
COPY pyproject.toml uv.lock ./

# Install dependencies using uv
RUN uv sync --frozen --no-dev

# Copy bot source code
COPY bot.py ./
COPY config.py ./
COPY handlers/ ./handlers/
COPY services/ ./services/

# Run the bot
CMD ["uv", "run", "bot.py"]
