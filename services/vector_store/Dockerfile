FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY services/vector_store/requirements.txt .
RUN pip install --no-cache-dir --default-timeout=1000 -r requirements.txt

# Copy shared modules
COPY shared /app/shared

# Copy service code
COPY services/vector_store /app/services/vector_store

WORKDIR /app/services/vector_store

# Create data directory
RUN mkdir -p /app/chroma_data

# Expose port
EXPOSE 8005

# Set PYTHONPATH to include the 'shared' directory
ENV PYTHONPATH=/app

# Run the service
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8005"]