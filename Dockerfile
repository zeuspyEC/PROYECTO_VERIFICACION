# Dockerfile for Immigration CRM Django Application
# Deploy to Google Cloud Run

FROM python:3.11-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PORT=8080

# Set work directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    libffi-dev \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy project files (includes Firebase credentials)
COPY . .

# Collect static files
RUN python manage.py collectstatic --noinput

# Run migrations (for SQLite - in production use proper DB)
RUN python manage.py migrate --noinput

# Expose port
EXPOSE 8080

# Run the application
CMD exec gunicorn --bind :$PORT --workers 2 --threads 4 config.wsgi:application
