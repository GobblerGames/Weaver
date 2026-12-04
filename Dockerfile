FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app
COPY pyproject.toml .
RUN pip install --no-cache-dir --upgrade pip && pip install --no-cache-dir .
COPY src ./src

RUN mkdir -p /data
VOLUME ["/data"]

EXPOSE 8080
CMD ["python", "-m", "src.main"]
