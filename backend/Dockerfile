# ----------------------------------------
# Step 1: Build Vite frontend
# ----------------------------------------
FROM node:20 AS frontend-build

WORKDIR /app/frontend

# Copy package.json and package-lock.json / yarn.lock
COPY frontend/package*.json ./

# Install dependencies
RUN npm install

# Copy frontend source
COPY frontend/ ./

# Build frontend
RUN npm run build

# ----------------------------------------
# Step 2: Build Django backend
# ----------------------------------------
FROM python:3.12-slim

# Environment variables
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# System dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Python dependencies
COPY backend/requirements.txt ./
RUN pip install --upgrade pip
RUN pip install --no-cache-dir -r requirements.txt

# Copy backend code
COPY backend/ ./

# Create templates folder for SPA index.html
RUN mkdir -p templates

# Copy frontend build
# - index.html goes to templates
# - assets go to static/kycvideocall/assets
COPY --from=frontend-build /app/frontend/dist/index.html ./templates/index.html
COPY --from=frontend-build /app/frontend/dist/assets ./static/kycvideocall/assets

# Collect static files
RUN python manage.py collectstatic --noinput

# Expose port
EXPOSE 9000

# Run Daphne ASGI server with SSL
CMD ["daphne", "-e", "ssl:9000:privateKey=cert/key.pem:certKey=cert/cert.pem", "config.asgi:application"]