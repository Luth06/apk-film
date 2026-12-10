FROM python:3.11-slim

WORKDIR /app

# Instal dependensi Python
COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

# Salin kode backend, frontend, dan aset data game
COPY backend ./backend
COPY frontend ./frontend
COPY data ./data

# Pastikan folder data bisa ditulisi (untuk community_labels.json)
RUN chmod -R 777 /app/data

EXPOSE 7860

CMD ["sh", "-c", "uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-7860}"]
