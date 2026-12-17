# Wanderlust Travels

A travel agency web app: browse tour packages, book seats, and manage your bookings.

## Architecture

Matches the three-service deployment layout:

| Service       | Tech                          | Port  | Exposed |
|---------------|-------------------------------|-------|---------|
| `frontend`    | HTML/CSS/JS served by nginx   | 8080  | Public  |
| `api-server`  | Python, FastAPI, SQLAlchemy   | 8080  | Private |
| `db`          | PostgreSQL 17 (alpine)        | 5432  | Private |

The frontend proxies `/api/*` to `api-server`, and `api-server` connects to `db` through `DATABASE_URL`.

## Run with Docker

```bash
cp .env.example .env          # set POSTGRES_PASSWORD
docker compose up --build
```

Open http://localhost:8080.

## Run locally (SQLite)

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload --port 8080
```

The UI calls `/api` on its own origin, so the full app needs the nginx proxy from the Docker setup. Locally you can run the API alone; its docs are at http://localhost:8080/docs.

## Tests

```bash
cd backend
pytest
```

## API

| Method | Path                            | Description                                   |
|--------|---------------------------------|-----------------------------------------------|
| GET    | `/api/health`                   | Health check                                  |
| GET    | `/api/packages?q=&category=&max_price=` | List and filter packages             |
| GET    | `/api/packages/{id}`            | Package details                               |
| POST   | `/api/bookings`                 | Book seats (`package_id`, `customer_name`, `customer_email`, `phone`, `travelers`) |
| GET    | `/api/bookings?email=`          | List bookings for an email                    |
| POST   | `/api/bookings/{reference}/cancel` | Cancel a booking and release its seats     |
