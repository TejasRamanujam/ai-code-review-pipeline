FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV PYTHONUNBUFFERED=1
ENV REDIS_URL=redis://redis:6379/0

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
