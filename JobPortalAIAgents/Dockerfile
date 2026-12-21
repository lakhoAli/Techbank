FROM python:3.13-slim

WORKDIR /app

# Install dependencies first for better layer caching.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY static ./static
COPY run.py .

# Local data (SQLite tracker, audit log, uploaded resumes).
RUN mkdir -p data
VOLUME ["/app/data"]

EXPOSE 8000

# Bind 0.0.0.0 inside the container; map ports with `docker run -p 8000:8000`.
ENV HOST=0.0.0.0
CMD ["python", "run.py"]
