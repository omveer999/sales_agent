# LeadForge AI

AI-powered lead generation and outreach platform for SaaS businesses. LeadForge AI helps sales teams discover high-quality leads, generate personalized outreach content using LLMs, and manage multi-channel campaigns — all from a single dashboard.

## Features

- **AI Lead Discovery** — Find and enrich leads from multiple sources (web scraping, CSV import, mock data)
- **Smart Outreach** — Generate personalized sales pitches using OpenAI or Anthropic Claude
- **Campaign Management** — Create, launch, and track multi-step outreach campaigns
- **Email Automation** — Send emails via SMTP or SendGrid with template support
- **Reply Classification** — AI-powered classification of prospect replies (interested, not interested, follow-up)
- **Analytics Dashboard** — Real-time stats on leads, campaigns, and outreach performance
- **JWT Authentication** — Secure user registration, login, and token refresh

## Tech Stack

| Layer | Technology |
|-------|-----------|
| **Backend** | Python 3.13, FastAPI, SQLAlchemy 2.0 (async), Alembic |
| **Frontend** | React 19, TypeScript, Vite 7, Tailwind CSS 4 |
| **Database** | MySQL 8+ |
| **Cache/Queue** | Redis |
| **AI Providers** | OpenAI GPT, Anthropic Claude |
| **Email** | aiosmtplib, SendGrid |
| **Scraping** | httpx, BeautifulSoup4, Playwright |
| **State Mgmt** | Zustand |
| **Auth** | JWT (python-jose), bcrypt (passlib) |

## Project Structure

```
sales-agent/
├── backend/
│   ├── app/
│   │   ├── auth/           # JWT utils & dependencies
│   │   ├── config.py       # Pydantic settings (env-based)
│   │   ├── database.py     # Async SQLAlchemy engine & session
│   │   ├── main.py         # FastAPI app entry point
│   │   ├── models/         # SQLAlchemy ORM models
│   │   ├── routers/        # API route handlers
│   │   ├── schemas/        # Pydantic request/response schemas
│   │   ├── services/       # Business logic (AI, email, scraping)
│   │   └── tasks/          # Background task workers
│   ├── alembic/            # Database migrations
│   ├── alembic.ini
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/     # Reusable UI components
│   │   ├── pages/          # Route pages (Dashboard, Leads, etc.)
│   │   ├── services/       # API client (axios)
│   │   ├── store/          # Zustand state stores
│   │   ├── App.tsx         # Router & app shell
│   │   └── main.tsx        # Entry point
│   ├── package.json
│   └── vite.config.ts
├── .env.example            # Environment variable template
├── start.sh                # Start all services
├── stop.sh                 # Stop all services
├── CHANGELOG.md
└── README.md
```

## Prerequisites

| Requirement | Version |
|-------------|---------|
| Python | 3.11+ |
| Node.js | 20.19+ (use `nvm` to manage) |
| MySQL | 8.0+ running on `localhost:3306` |
| Redis | 6+ running on `localhost:6379` |

## Quick Start

### 1. Clone the repository

```bash
git clone https://github.com/your-username/sales-agent.git
cd sales-agent
```

### 2. Configure environment

```bash
cp .env.example backend/.env
```

Edit `backend/.env` and set your API keys:

```dotenv
# Required for AI features
OPENAI_API_KEY=sk-...
# or
ANTHROPIC_API_KEY=sk-ant-...

# Change for production
SECRET_KEY=your-random-secret-key
```

### 3. Start everything

```bash
./start.sh
```

This script will:
1. Verify MySQL and Redis are running
2. Create the `leadforge` database if it doesn't exist
3. Set up a Python virtual environment and install dependencies
4. Run database migrations (auto-generates initial migration if needed)
5. Start the FastAPI backend on port **8000**
6. Install npm packages and start the Vite dev server on port **5173**

### 4. Open the app

| URL | Description |
|-----|-------------|
| http://localhost:5173 | Frontend (React) |
| http://localhost:8000/docs | API documentation (Swagger UI) |
| http://localhost:8000/api/health | Health check endpoint |

### 5. Create your account

Visit http://localhost:5173/register and sign up with your name, email, and password.

### 6. Stop services

```bash
./stop.sh
```

## API Endpoints

### Auth
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/register` | Register a new user |
| POST | `/api/auth/login` | Login and get tokens |
| POST | `/api/auth/refresh` | Refresh access token |
| GET | `/api/auth/me` | Get current user profile |

### Leads
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/leads` | List leads (paginated, filterable) |
| POST | `/api/leads` | Create a lead manually |
| GET | `/api/leads/{id}` | Get lead details |
| PATCH | `/api/leads/{id}` | Update a lead |
| DELETE | `/api/leads/{id}` | Delete a lead |
| POST | `/api/leads/import/csv` | Import leads from CSV |
| POST | `/api/leads/search` | AI-powered lead search |

### Campaigns
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/campaigns` | List campaigns |
| POST | `/api/campaigns` | Create a campaign |
| GET | `/api/campaigns/{id}` | Get campaign details |
| PATCH | `/api/campaigns/{id}` | Update a campaign |
| DELETE | `/api/campaigns/{id}` | Delete a campaign |
| POST | `/api/campaigns/generate-pitch` | AI-generate a pitch |

### Outreach
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/outreach/send` | Send a message |
| POST | `/api/outreach/launch/{id}` | Launch campaign outreach |
| GET | `/api/outreach/messages/{id}` | Get campaign messages |
| POST | `/api/outreach/classify-reply` | AI-classify a reply |

### Dashboard
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/outreach/dashboard/stats` | Overview stats |
| GET | `/api/outreach/dashboard/leads-by-status` | Lead status breakdown |
| GET | `/api/outreach/dashboard/campaign-performance` | Campaign metrics |

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `mysql+aiomysql://root@127.0.0.1:3306/leadforge` | Async MySQL connection |
| `SYNC_DATABASE_URL` | `mysql+pymysql://root@127.0.0.1:3306/leadforge` | Sync MySQL (for Alembic) |
| `REDIS_URL` | `redis://localhost:6379/0` | Redis connection |
| `SECRET_KEY` | `change-me-...` | JWT signing secret |
| `OPENAI_API_KEY` | — | OpenAI API key |
| `ANTHROPIC_API_KEY` | — | Anthropic API key |
| `SMTP_HOST` | `localhost` | SMTP server host |
| `SMTP_PORT` | `1025` | SMTP server port |
| `SENDGRID_API_KEY` | — | SendGrid API key |
| `FRONTEND_URL` | `http://localhost:5173` | Frontend origin (CORS) |

## Development

### Backend only

```bash
cd backend
source venv/bin/activate
uvicorn app.main:app --reload --port 8000
```

### Frontend only

```bash
cd frontend
npm run dev
```

### Database migrations

```bash
cd backend
source venv/bin/activate

# Create a new migration after model changes
alembic revision --autogenerate -m "describe your change"

# Apply migrations
alembic upgrade head

# Rollback one step
alembic downgrade -1
```

## License

MIT
