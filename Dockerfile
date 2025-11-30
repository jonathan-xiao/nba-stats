FROM python:3.11-slim
WORKDIR /app

# Install system deps (minimal) and python deps
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy app
COPY . .

ENV PORT=5000
EXPOSE 5000

# Use gunicorn as the production server
CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "app:app"]
