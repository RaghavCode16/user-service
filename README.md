# User Service (FastAPI)

A production-style backend service for user management with authentication, authorization, caching, rate limiting, and observability.

---

## 🚀 Features

* JWT Authentication (access + refresh tokens with rotation)
* Role-Based Access Control (user / admin)
* Redis caching & rate limiting
* PostgreSQL (via SQLAlchemy)
* Alembic migrations (schema management)
* Prometheus metrics (`/metrics`)
* Fully containerized (Docker)

---
## 📐 System Design

flowchart LR

    Client["Client (Browser / Curl)"]
    
    Client -->|HTTP Request| API["FastAPI App (Docker)"]

    API -->|Auth / Business Logic| Service["User Service Layer"]
    Service -->|ORM| DB["PostgreSQL"]
    
    API -->|Cache / Sessions| Redis["Redis"]
    API -->|Metrics| Metrics["/metrics endpoint"]

    Prom["Prometheus"] -->|Scrape| Metrics

    subgraph Containers
        API
        DB
        Redis
        Prom
    end

## How it works (quick)
Client calls API (login, register, etc.)
FastAPI handles auth + logic
PostgreSQL stores user data
Redis handles:
 refresh tokens
 caching
 rate limiting
Prometheus collects metrics from /metrics

## Tech Stack

### Backend
FastAPI
SQLAlchemy
Alembic
### Database
PostgreSQL
### Caching / Session
Redis
### Security
JWT (access + refresh tokens)
Passlib (bcrypt hashing)
### Observability
Prometheus
### Infrastructure
Docker
Docker Compose

## ⚙️ Run the service

### 1. Start all services

```bash
docker-compose up --build
```

### 2. Run database migrations

```bash
docker-compose exec app alembic upgrade head
```

---

## 🌐 Access

* API Docs → http://localhost:8000/docs
* Metrics → http://localhost:8000/metrics
* Prometheus → http://localhost:9090

---

## 🔑 Basic usage

### Register

```bash
curl -X POST http://localhost:8000/auth/register \
-H "Content-Type: application/json" \
-d '{"email":"user@example.com","password":"password123"}'
```

### Login

```bash
curl -X POST http://localhost:8000/auth/login \
-H "Content-Type: application/x-www-form-urlencoded" \
-d "username=user@example.com&password=password123"
```

### Get users (requires token)

```bash
curl http://localhost:8000/user/ \
-H "Authorization: Bearer <access_token>"
```

---

## 🧠 Architecture

```text
FastAPI → PostgreSQL → Redis → Prometheus
```

---

## 📌 Notes

* Refresh tokens are stored securely (hashed) in Redis
* Rate limiting is applied on login endpoint
* Admin-only endpoints require role = "admin"

---

## 🛑 Stop

```bash
docker-compose down
```
