# CollabDocs

CollabDocs is a collaborative document management backend application built using Django REST Framework and PostgreSQL. It provides REST APIs for managing workspaces, documents, version history, comments, tags, and role-based access.

## Project Status

Under development.

## Technology Stack

- Python
- Django
- Django REST Framework
- PostgreSQL 18.6
- Docker and Docker Compose
- Psycopg
- Django Filter
- Postman
- Git and GitHub

## Planned Features

- User authentication and management
- Workspace creation and membership management
- Role-based access control
- Document creation and management
- Document version history
- Threaded comments
- Document tagging
- Audit logging using Django signals
- Atomic database transactions
- Custom request logging middleware
- Query optimization, filtering and aggregation

## Project Structure

```text
collabdocs/
├── config/
├── users/
├── workspaces/
├── documents/
├── comments/
├── tags/
├── audit_logs/
├── common/
├── .env.example
├── .gitignore
├── docker-compose.yml
├── manage.py
├── pyproject.toml
├── uv.lock
└── README.md
```

## Prerequisites

- Python 3.14 or later
- uv
- Git
- Docker Desktop
- Postman

## Local Development Setup

### 1. Clone the repository

Copy the repository URL from GitHub and run:

```bash
git clone <repository-url>
cd collabdocs
```

### 2. Install dependencies

```bash
uv sync --locked
```

### 3. Configure environment variables

Copy the environment configuration template:

```powershell
Copy-Item .env.example .env
```

Generate a Django secret key:

```bash
uv run python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Update the secret key and database password in your local `.env` file.

Never commit the `.env` file to GitHub.

### 4. Start PostgreSQL

Ensure Docker Desktop is running.

```bash
docker compose up -d
docker compose ps
```

PostgreSQL runs on localhost port 5433 by default.

### 5. Verify Django configuration

```bash
uv run python manage.py check
```

### 6. Verify database connectivity

```bash
uv run python manage.py shell -c "from django.db import connection; connection.ensure_connection(); print(connection.is_usable())"
```

Expected output: `True`

### 7. Apply migrations

Use a fresh local database if this project's built-in Django user migrations were applied before the custom User model was introduced.

```bash
uv run python manage.py migrate
```

### 8. Start the development server

```bash
uv run python manage.py runserver
```

Base URL: http://127.0.0.1:8000/

## Team Responsibilities

| Member | Responsibilities |
|---|---|
| Member 1 | User management, authentication and shared permissions |
| Member 2 | Workspaces, memberships and role management |
| Member 3 | Documents, versioning and document transactions |
| Member 4 | Comments, tags, audit logs and custom middleware |

## Git Contribution Workflow

Each member should work on their assigned feature branch.

- `main` — stable integrated code
- `develop` — development and integration
- `feature/users`
- `feature/workspaces`
- `feature/documents`
- `feature/collaboration`

Create pull requests into the development branch for review and integration.

Avoid committing directly to the main branch.

## API Testing

Postman will be used to test all REST API endpoints, including authentication, validation, permissions, transactions and error handling.

The complete Postman collection will be added as development progresses.

## Security Guidelines

- Never commit credentials or secret keys.
- Use environment variables for sensitive configuration.
- Do not commit virtual environments.
- Commit Django migration files.
- Validate incoming API requests.
- Enforce workspace-level access permissions.

## Contributors

Developed collaboratively by the four-member CollabDocs team.
