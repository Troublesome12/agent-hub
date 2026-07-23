FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Seed the DB from the CSV on image build so a fresh deploy has the full
# catalog immediately. Safe to re-run (idempotent upsert by slug).
RUN python -m app.config_generator

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
