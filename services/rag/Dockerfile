FROM python:3.10-slim

WORKDIR /app

# Install dependencies
COPY services/rag/requirements.txt .
RUN pip install --no-cache-dir --default-timeout=1000 -r requirements.txt

# Copy shared modules
COPY shared /app/shared

# Copy service code
COPY services/rag /app/services/rag

WORKDIR /app/services/rag

# Expose port
EXPOSE 8003

# Set PYTHONPATH to include the 'shared' directory
ENV PYTHONPATH=/app

# Run the service
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8003"]