FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY main.py .

# ⭐ 關鍵：用 shell form + exec + $PORT
CMD exec uvicorn main:app --host 0.0.0.0 --port ${PORT}
