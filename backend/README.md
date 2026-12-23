# ConstructAI Backend

Python FastAPI backend for ConstructAI - AI-Powered Construction Site Safety & Risk Management Platform.

## Technology Stack

- **Framework**: FastAPI
- **Database**: PostgreSQL with SQLAlchemy ORM
- **Migrations**: Alembic
- **Authentication**: JWT (JSON Web Tokens)
- **AI/CV**: YOLO, OpenCV, PyTorch
- **Validation**: Pydantic

## Project Structure

```
backend/
├── alembic/              # Database migrations
├── app/
│   ├── api/              # API routes
│   │   ├── deps.py       # Dependencies (auth, permissions)
│   │   └── v1/           # API version 1
│   │       ├── auth.py
│   │       └── users.py
│   ├── core/             # Core utilities
│   │   ├── security.py   # Password hashing, JWT
│   │   ├── exceptions.py
│   │   └── utils.py
│   ├── models/           # SQLAlchemy models
│   ├── repositories/     # Data access layer
│   ├── schemas/          # Pydantic schemas
│   ├── services/         # Business logic layer
│   ├── ai/               # AI/CV modules (Milestone 3+)
│   ├── config.py         # Configuration
│   ├── database.py       # Database setup
│   └── main.py           # FastAPI application
├── tests/                # Tests
├── uploads/              # Uploaded files
├── processed/            # Processed files
├── .env                  # Environment variables
├── alembic.ini           # Alembic configuration
├── requirements.txt      # Python dependencies
└── README.md
```

## Setup Instructions

### Prerequisites

- Python 3.10 or higher
- PostgreSQL 12 or higher
- pip

### Installation

1. **Create virtual environment**:
   ```bash
   python -m venv venv
   
   # Windows
   .\venv\Scripts\activate
   
   # Linux/Mac
   source venv/bin/activate
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Setup PostgreSQL**:
   
   Create a database:
   ```sql
   CREATE DATABASE constructai;
   ```

4. **Configure environment**:
   
   Copy `.env.example` to `.env` and configure:
   ```bash
   cp .env.example .env
   ```
   
   Update the following values in `.env`:
   ```
   DATABASE_URL=postgresql://username:password@localhost:5432/constructai
   SECRET_KEY=your-secret-key-here-use-openssl-rand-hex-32
   ```

5. **Run database migrations**:
   ```bash
   alembic upgrade head
   ```

6. **Seed initial data** (optional):
   ```bash
   python seed_data.py
   ```

7. **Start the development server**:
   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

## API Documentation

Once the server is running, visit:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Database Migrations

Create a new migration:
```bash
alembic revision --autogenerate -m "description"
```

Apply migrations:
```bash
alembic upgrade head
```

Rollback last migration:
```bash
alembic downgrade -1
```

## Default Users (after seeding)

| Email | Password | Role |
|-------|----------|------|
| admin@constructai.com | Admin@123 | Admin |
| manager@constructai.com | Manager@123 | Site Manager |
| officer@constructai.com | Officer@123 | Safety Officer |

## Development

### Code Structure

- **Models**: Database table definitions
- **Schemas**: Request/response validation
- **Repositories**: Database queries
- **Services**: Business logic
- **API Routes**: HTTP endpoints

### Adding a New Feature

1. Create model in `app/models/`
2. Create migration: `alembic revision --autogenerate -m "add feature"`
3. Create schemas in `app/schemas/`
4. Create repository in `app/repositories/`
5. Create service in `app/services/`
6. Create API routes in `app/api/v1/`
7. Register routes in `app/api/v1/__init__.py`

## Testing

Run tests:
```bash
pytest
```

Run with coverage:
```bash
pytest --cov=app tests/
```

## Milestone 1 Status

✅ Completed:
- Project structure
- Database models and relationships
- Alembic migrations setup
- JWT authentication
- User management
- Role-based access control
- API documentation

## Next Steps (Milestone 2)

- Construction site CRUD operations
- Inspection management
- File upload functionality
- Media storage service
