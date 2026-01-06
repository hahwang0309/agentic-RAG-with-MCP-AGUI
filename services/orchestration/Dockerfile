FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY services/orchestration/requirements.txt .
RUN pip install --no-cache-dir --default-timeout=1000 -r requirements.txt

# Copy shared modules
COPY shared /app/shared

# Copy service code
COPY services/orchestration /app/services/orchestration

WORKDIR /app/services/orchestration

# Expose port
EXPOSE 8001

# Set PYTHONPATH to include the 'shared' directory
ENV PYTHONPATH=/app

# Run the service
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"]
