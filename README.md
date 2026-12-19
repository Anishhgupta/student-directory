# Student Directory

A full-stack student management application built with **FastAPI, PostgreSQL and Streamlit**. It provides a REST API for managing student records and an interactive dashboard for browsing, editing and analyzing academic data.

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-REST_API-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Database-4169E1?logo=postgresql&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-Frontend-FF4B4B?logo=streamlit&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)

## Live demo

[![Open Streamlit app](https://img.shields.io/badge/Live%20Demo-Open%20Streamlit-FF4B4B?logo=streamlit&logoColor=white)](https://student-directory-ngnhf6buzmoznidcxtvojp.streamlit.app/)
[![FastAPI docs](https://img.shields.io/badge/API-Swagger%20UI-009688?logo=fastapi&logoColor=white)](https://student-api-k2iw.onrender.com/docs)

| Service | Link |
| --- | --- |
| Streamlit frontend | [Open Student Directory](https://student-directory-ngnhf6buzmoznidcxtvojp.streamlit.app/) |
| FastAPI backend | [Swagger UI](https://student-api-k2iw.onrender.com/docs) |
| Student data endpoint | [GET /students](https://student-api-k2iw.onrender.com/students) |
| API documentation | [ReDoc](https://student-api-k2iw.onrender.com/redoc) |
| OpenAPI schema | [JSON schema](https://student-api-k2iw.onrender.com/openapi.json) |

**Deployment status:** Frontend and backend deployed, managed PostgreSQL connected, and student creation tested through the live Streamlit app.

> This is a public learning demo. Use fictional student records only. The API does not yet implement authentication. Free-tier cloud services may take time to wake up or expire.

## Overview

Student Directory is a learning project demonstrating the separation of frontend, backend and database layers, from request validation and relational database operations to containerized development.

### Features

- Create, retrieve, update and delete student records.
- Filter by course and sort by name, age or marks.
- Server-side pagination for browsing records.
- Automatic grade calculation from marks.
- Pydantic validation and HTTP error handling.
- Dashboard metrics, marks visualization and CSV export of the current page.
- Persistent PostgreSQL storage using a Docker volume.
- FastAPI interactive API documentation (Swagger UI).

## Dashboard

![Student Directory dashboard showing sample student records, filters, pagination and marks](docs/dashboard.webp)

*Local Streamlit frontend connected to the Dockerized FastAPI backend.*

## System architecture

### Local development

```mermaid
flowchart LR
    U["User / browser"] -->|HTTP :8501| UI["Streamlit frontend<br/>Python requests"]
    subgraph Docker["Docker Compose"]
        API["FastAPI<br/>REST endpoints + Pydantic"]
        ORM["SQLAlchemy ORM"]
        DB[("PostgreSQL<br/>student_db")]
        VOL[("postgres_data<br/>persistent volume")]
        API --> ORM
        ORM -->|db:5432| DB
        DB --- VOL
    end
    UI <-->|HTTP JSON<br/>127.0.0.1:8000| API
    style UI fill:#ffe7e7,stroke:#dc2626,color:#111827
    style API fill:#dcfce7,stroke:#15803d,color:#111827
    style ORM fill:#f3f4f6,stroke:#6b7280,color:#111827
    style DB fill:#dbeafe,stroke:#2563eb,color:#111827
    style VOL fill:#f3f4f6,stroke:#6b7280,color:#111827
```

Streamlit sends HTTP requests to the FastAPI service. Pydantic validates incoming data, SQLAlchemy performs database operations, and PostgreSQL stores student records. The Docker volume retains data between ordinary container restarts and removals.

### Live cloud deployment

```mermaid
flowchart LR
    U["Browser"] --> UI["Streamlit Community Cloud"]
    UI <-->|HTTPS JSON| API["Render Web Service<br/>FastAPI Docker image"]
    API <-->|DATABASE_URL<br/>private connection| DB[("Render PostgreSQL")]
```

The frontend is hosted on Streamlit Community Cloud; the Dockerized backend and managed PostgreSQL database run on Render. The screenshot above shows the locally tested version. Streamlit only requires the public API URL; PostgreSQL credentials remain on the backend.

## Technology stack

| Layer | Technology |
| --- | --- |
| Frontend | Streamlit, Pandas, Requests |
| Backend | Python, FastAPI, Uvicorn |
| Validation | Pydantic v2, email-validator |
| Database access | SQLAlchemy, psycopg2 |
| Database | PostgreSQL |
| Configuration | Environment variables, python-dotenv |
| Containers | Docker, Docker Compose |
| Cloud hosting | Render, Streamlit Community Cloud |
| Version control | Git, GitHub |

## Repository structure

```text
student-directory/
├── frontend/
│   ├── student_dashboard.py    # Streamlit frontend
│   └── requirements.txt        # Frontend dependencies
├── docs/
│   └── dashboard.webp          # Application screenshot
├── playground.py               # FastAPI routes, schemas and database model
├── req.txt                     # Backend dependencies
├── Dockerfile                  # FastAPI container
├── docker-compose.yml          # API and PostgreSQL services
├── .dockerignore               # Docker build exclusions
├── .gitignore                  # Git exclusions
├── .env.example                # Environment variable template
└── README.md
```

The real `.env` file and earlier JSON-based practice scripts are intentionally excluded from source control.

## Getting started

### Prerequisites

- Python 3.12 (for running the frontend locally)
- Docker Desktop with Docker Compose
- Git

### 1. Configure environment variables

After cloning the repository, open its root folder in a terminal.

Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

macOS / Linux:

```bash
cp .env.example .env
```

Open `.env` and replace the example password with a strong, randomly generated alphanumeric password. The Compose configuration builds the API's internal database URL from this password.

If a database volume already exists, keep its configured password or update the database credentials deliberately; changing `POSTGRES_PASSWORD` alone does not change the password of an initialized database.

### 2. Start the backend and database

Start Docker Desktop, then run:

```bash
docker compose up -d --build
docker compose ps
```

- API: <http://127.0.0.1:8000>
- Swagger UI: <http://127.0.0.1:8000/docs>
- OpenAPI schema: <http://127.0.0.1:8000/openapi.json>

The backend uses the Compose service name `db` and port `5432` to connect to PostgreSQL.

### 3. Start the Streamlit frontend

Open a second terminal at the repository root.

In an activated Python virtual environment:

```bash
python -m pip install -r frontend/requirements.txt
python -m streamlit run frontend/student_dashboard.py
```

Open <http://localhost:8501>. The default API URL is `http://127.0.0.1:8000`.

Use the **Add student** screen to populate the directory, or create a record through Swagger UI. The sidebar's **Test connection** button verifies that the backend is reachable.

### 4. Inspect the database

Open a PostgreSQL shell inside Docker:

```bash
docker compose exec db psql -U postgres -d student_db
```

```sql
SELECT * FROM students;
```

To exit psql, type `\q`.

For pgAdmin on the host, if not already configured, publish the PostgreSQL port under the Compose `db` service:

```yaml
ports:
  - "127.0.0.1:15432:5432"
```

Then recreate the services with `docker compose up -d`. In pgAdmin, use host `127.0.0.1`, port `15432`, database `student_db`, username `postgres` and your own password. The API still uses `db:5432`.

## API reference

| Method | Endpoint | Description |
| --- | --- | --- |
| GET | `/students` | List, filter, sort and paginate students |
| GET | `/student/{student_id}` | Retrieve a specific student |
| POST | `/createstudent` | Create a new student |
| PUT | `/updatestudent/{student_id}` | Update an existing student |
| DELETE | `/deletestudent/{student_id}` | Delete a student |

### Query parameters

| Parameter | Example | Purpose |
| --- | --- | --- |
| `course` | `BCA` | Case-insensitive course filter |
| `sort_by` | `marks` | Sort records |
| `order` | `desc` | Ascending or descending |
| `page` | `1` | Page number |
| `limit` | `10` | Records per page (maximum 100) |

Example: `GET /students?course=BCA&sort_by=marks&order=desc&page=1&limit=10`

### Example create request

Send the following JSON to `POST /createstudent` using Swagger UI:

```json
{
  "id": "S002",
  "name": "Aarav Sharma",
  "age": 20,
  "course": "BCA",
  "year": 2,
  "email": "aarav@example.com",
  "marks": 85
}
```

### Grade calculation

| Marks | Grade |
| --- | --- |
| 90–100 | A |
| 80–89 | B |
| 70–79 | C |
| 60–69 | D |
| 0–59 | F |

Grades are calculated from marks rather than entered manually.

## Docker commands

| Command | Purpose |
| --- | --- |
| `docker compose up -d --build` | Build and start the API and database |
| `docker compose ps` | Check service status |
| `docker compose logs -f api` | Follow backend logs |
| `docker compose logs -f db` | Follow database logs |
| `docker compose down` | Stop and remove containers (keep named volumes) |

Avoid `docker compose down -v` unless you intentionally want to remove the database volume and its stored records.

## Cloud deployment

The deployed application uses three independent components:

| Component | Hosting | Configuration |
| --- | --- | --- |
| Frontend | Streamlit Community Cloud | `API_BASE_URL` |
| Backend | Render Web Service (Docker) | `DATABASE_URL`, `PORT=8000` |
| Database | Render PostgreSQL | Managed database, private connection |

To reproduce this deployment:

1. Create a managed PostgreSQL database on Render.
2. Deploy the repository as a Docker Web Service in the same Render region as the database.
3. Set `DATABASE_URL` in the backend's environment settings using the internal database URL with the explicit driver prefix `postgresql+psycopg2://`. Set `PORT=8000` to match the Dockerfile.
4. Verify the backend via [Swagger UI](https://student-api-k2iw.onrender.com/docs).
5. Deploy `frontend/student_dashboard.py` on Streamlit Community Cloud using the frontend's `requirements.txt`.
6. Add the backend's public address in Streamlit's Secrets settings:

   ```toml
   API_BASE_URL = "https://student-api-k2iw.onrender.com"
   ```

Docker Compose remains the local development setup. Render manages the cloud database independently. The deployed frontend can be opened [here](https://student-directory-ngnhf6buzmoznidcxtvojp.streamlit.app/).

### Verification

- FastAPI container startup and live status confirmed.
- Streamlit application deployed and student creation tested through the frontend.
- Additional CRUD, filtering, sorting and pagination checks can be performed using the dashboard or Swagger UI.

## Security and limitations

- Use fictional student records and example email addresses in public demonstrations.
- This learning project does not include user authentication or role-based authorization; do not expose real student data through its public CRUD endpoints.
- Keep `.env`, database passwords, connection credentials and Streamlit secrets outside version control.
- A new cloud database does not automatically contain the local Docker records.
- The current schema is created by SQLAlchemy; future schema changes may require migrations.
- Render free-tier services may have cold starts, and free PostgreSQL instances expire after 30 days; keep a backup of any demo records worth retaining.

## Future improvements

- JWT authentication, password hashing and role-based authorization.
- Modular FastAPI structure and Alembic database migrations.
- Pytest integration tests, GitHub Actions CI/CD and Redis caching.
- Expanded dashboard analytics.

## Author

**Anish Gupta**
