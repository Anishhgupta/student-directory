FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY req.txt .
RUN python -m pip install --no-cache-dir -r req.txt

COPY playground.py .

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "playground:app", "--host", "0.0.0.0", "--port", "8000"]
