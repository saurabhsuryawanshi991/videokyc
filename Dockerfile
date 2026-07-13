# # # =========================
# # # 1️⃣ Build Frontend (Vite)
# # # =========================
# # FROM node:20 AS frontend-build

# # WORKDIR /app/frontend

# # # Copy package files and install dependencies
# # COPY frontend/package*.json ./
# # RUN npm install

# # # Copy source and build frontend
# # COPY frontend/ ./
# # RUN npm run build

# # # =========================
# # # 2️⃣ Backend (Django + Daphne)
# # # =========================
# # FROM python:3.12-slim

# # ENV PYTHONDONTWRITEBYTECODE=1
# # ENV PYTHONUNBUFFERED=1

# # WORKDIR /app

# # # Install system dependencies
# # RUN apt-get update && apt-get install -y \
# #     build-essential \
# #     libpq-dev \
# #     && rm -rf /var/lib/apt/lists/*

# # # Install Python dependencies
# # COPY backend/requirements.txt .
# # RUN pip install --upgrade pip
# # RUN pip install --no-cache-dir -r requirements.txt

# # # Copy backend code
# # COPY backend/ .

# # # Create required directories
# # RUN mkdir -p /app/templates /app/static/kycvideocall/assets

# # # =========================
# # # 3️⃣ Copy Frontend Build into Django folders
# # # =========================
# # # index.html → Django templates
# # COPY --from=frontend-build /app/frontend/dist/index.html /app/templates/kycvideocall/index.html

# # # assets → Django static folder
# # COPY --from=frontend-build /app/frontend/dist/assets /app/static/kycvideocall/assets

# # # =========================
# # # 4️⃣ Collect static files
# # # =========================
# # RUN python manage.py collectstatic --noinput

# # # =========================
# # # 5️⃣ Expose port 9000 for LAN access
# # # =========================
# # EXPOSE 9000

# # # =========================
# # # 6️⃣ Run Daphne on port 9000
# # # =========================
# # CMD ["daphne", "-b", "0.0.0.0", "-p", "9000", "config.asgi:application"]

# # =========================
# # 1️⃣ Build Frontend (Vite)
# # =========================
# FROM node:20 AS frontend-build

# WORKDIR /app/frontend

# # Copy package files and install dependencies
# COPY frontend/package*.json ./
# RUN npm install

# # Copy source and build frontend
# COPY frontend/ ./
# RUN npm run build

# # =========================
# # 2️⃣ Backend (Django + Daphne)
# # =========================
# FROM python:3.12-slim

# ENV PYTHONDONTWRITEBYTECODE=1
# ENV PYTHONUNBUFFERED=1

# WORKDIR /app

# # Install system dependencies
# RUN apt-get update && apt-get install -y \
#     build-essential \
#     libpq-dev \
#     gcc \
#     g++ \
#     curl \
#     unixodbc \
#     unixodbc-dev \
#     && rm -rf /var/lib/apt/lists/*

# # Install Microsoft ODBC driver (needed for SQL Server, safe even if unused)
# RUN apt-get update && apt-get install -y curl gnupg \
#     && curl https://packages.microsoft.com/keys/microsoft.asc | gpg --dearmor -o /usr/share/keyrings/microsoft-prod.gpg \
#     && echo "deb [signed-by=/usr/share/keyrings/microsoft-prod.gpg] https://packages.microsoft.com/debian/12/prod bookworm main" > /etc/apt/sources.list.d/mssql-release.list \
#     && apt-get update \
#     && ACCEPT_EULA=Y apt-get install -y msodbcsql17 \
#     && rm -rf /var/lib/apt/lists/*

# # Install Python dependencies
# COPY backend/requirements.txt .
# RUN pip install --upgrade pip
# RUN pip install --no-cache-dir -r requirements.txt

# # Copy backend code
# COPY backend/ .

# # Create required directories
# RUN mkdir -p /app/templates /app/static/kycvideocall/assets

# # =========================
# # 3️⃣ Copy Frontend Build into Django folders
# # =========================
# # index.html → Django templates
# COPY --from=frontend-build /app/frontend/dist/index.html /app/templates/kycvideocall/index.html

# # assets → Django static folder
# COPY --from=frontend-build /app/frontend/dist/assets /app/static/kycvideocall/assets

# # =========================
# # 4️⃣ Collect static files
# # =========================
# RUN python manage.py collectstatic --noinput

# # =========================
# # 5️⃣ Expose port 9000 for LAN access
# # =========================
# EXPOSE 9000

# # =========================
# # 6️⃣ Run Daphne on port 9000
# # =========================
# CMD ["daphne", "-b", "0.0.0.0", "-p", "9000", "config.asgi:application"]

# =========================
# Builder Stage
# =========================

# new file
# FROM python:3.12-slim AS builder

# ENV PYTHONDONTWRITEBYTECODE=1
# ENV PYTHONUNBUFFERED=1

# WORKDIR /app

# # Build dependencies (only needed for pip install)
# RUN apt-get update && apt-get install -y \
#     build-essential \
#     gcc \
#     g++ \
#     libpq-dev \
#     && rm -rf /var/lib/apt/lists/*

# # Install Python packages into a separate location
# COPY backend/requirements.txt .
# RUN pip install --upgrade pip
# RUN pip install --prefix=/install --no-cache-dir -r requirements.txt


# # =========================
# # Runtime Stage
# # =========================
# FROM python:3.12-slim

# ENV PYTHONDONTWRITEBYTECODE=1
# ENV PYTHONUNBUFFERED=1

# WORKDIR /app

# # Runtime dependencies only
# RUN apt-get update && apt-get install -y \
#     libpq5 \
#     unixodbc \
#     unixodbc-dev \
#     && rm -rf /var/lib/apt/lists/*

# # Copy installed Python packages
# COPY --from=builder /install /usr/local

# # Copy backend application
# COPY backend/ .

# # Create directories if needed
# RUN mkdir -p /app/templates \
#     && mkdir -p /app/static

# # Collect static files
# RUN python manage.py collectstatic --noinput

# # Expose Daphne port
# EXPOSE 9000

# # Run Daphne
# CMD ["daphne", "-b", "0.0.0.0", "-p", "9000", "config.asgi:application"]

# new antoher 

FROM python:3.12-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Build dependencies (only needed for pip install)
RUN apt-get update && apt-get install -y \
    build-essential \
    gcc \
    g++ \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Install Python packages into a separate location
COPY backend/requirements.txt .
RUN pip install --upgrade pip
RUN pip install --prefix=/install --no-cache-dir -r requirements.txt


# =========================
# Runtime Stage
# =========================
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Runtime dependencies only (ADDED ODBC SUPPORT HERE)
RUN apt-get update && apt-get install -y \
    libpq5 \
    unixodbc \
    unixodbc-dev \
    curl \
    gnupg2 \
    && rm -rf /var/lib/apt/lists/*

# Microsoft ODBC Driver for SQL Server (ADDED - REQUIRED)
RUN apt-get update && apt-get install -y curl gnupg2 ca-certificates \
    && mkdir -p /etc/apt/keyrings \
    && curl -fsSL https://packages.microsoft.com/keys/microsoft.asc \
    | gpg --dearmor -o /etc/apt/keyrings/microsoft.gpg \
    && echo "deb [arch=amd64 signed-by=/etc/apt/keyrings/microsoft.gpg] https://packages.microsoft.com/debian/12/prod bookworm main" \
    > /etc/apt/sources.list.d/mssql-release.list \
    && apt-get update \
    && ACCEPT_EULA=Y apt-get install -y msodbcsql17 \
    && rm -rf /var/lib/apt/lists/*

# Copy installed Python packages
COPY --from=builder /install /usr/local

# Copy backend application
COPY backend/ .

# Create directories if needed
RUN mkdir -p /app/templates \
    && mkdir -p /app/static

# Collect static files
RUN python manage.py collectstatic --noinput

# Expose Daphne port
EXPOSE 9000

# Run Daphne
CMD ["daphne", "-b", "0.0.0.0", "-p", "9000", "config.asgi:application"]