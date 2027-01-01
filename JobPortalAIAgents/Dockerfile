
FROM python:3.13-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application files
COPY app ./app
COPY static ./static
COPY alembic.ini .
COPY alembic ./alembic
COPY run.py .

# Create persistent data directory
RUN mkdir -p /app/data

VOLUME ["/app/data"]

# Application configuration
ENV HOST=0.0.0.0
ENV PORT=8000
ENV PYTHONUNBUFFERED=1

EXPOSE 8000

# Start FastAPI application
CMD ["python", "run.py"]
