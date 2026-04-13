# =========================
# 1️⃣ Build Frontend (Vite)
# =========================
FROM node:20 AS frontend-build

WORKDIR /app/frontend

# Copy package files and install dependencies
COPY frontend/package*.json ./
RUN npm install

# Copy source and build frontend
COPY frontend/ ./
RUN npm run build

# =========================
# 2️⃣ Backend (Django + Daphne)
# =========================
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY backend/requirements.txt .
RUN pip install --upgrade pip
RUN pip install --no-cache-dir -r requirements.txt

# Copy backend code
COPY backend/ .

# Create required directories
RUN mkdir -p /app/templates /app/static/kycvideocall/assets

# =========================
# 3️⃣ Copy Frontend Build into Django folders
# =========================
# index.html → Django templates
COPY --from=frontend-build /app/frontend/dist/index.html /app/templates/kycvideocall/index.html

# assets → Django static folder
COPY --from=frontend-build /app/frontend/dist/assets /app/static/kycvideocall/assets

# =========================
# 4️⃣ Collect static files
# =========================
RUN python manage.py collectstatic --noinput

# =========================
# 5️⃣ Expose port 9000 for LAN access
# =========================
EXPOSE 9000

# =========================
# 6️⃣ Run Daphne on port 9000
# =========================
CMD ["daphne", "-b", "0.0.0.0", "-p", "9000", "config.asgi:application"]