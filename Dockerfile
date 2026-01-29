FROM python:3.11-slim

# Install Redis
RUN apt-get update && apt-get install -y redis-server && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements and install Python dependencies
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy backend code
COPY backend/ ./backend/
COPY jewellery_images/ ./jewellery_images/

# Create uploads directory
RUN mkdir -p uploads

# Expose port
EXPOSE 8000

# Start Redis and the backend
CMD redis-server --daemonize yes && cd backend && python main.py
