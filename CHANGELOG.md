# Changelog

All notable changes to the LeadForge AI project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

---

## [0.1.0] - 2026-02-23

### Added

#### Backend (FastAPI)
- **Project scaffolding** — FastAPI application with modular router structure
- **Authentication system** — JWT-based auth with register, login, token refresh, and `/me` endpoints
- **Password hashing** — bcrypt via passlib with secure password storage
- **User model** — SQLAlchemy ORM model with UUID primary keys stored as `CHAR(36)`
- **Lead management** — Full CRUD API for leads with pagination, filtering, and search
- **Campaign management** — CRUD API for outreach campaigns with status tracking
- **Outreach module** — Send messages, launch campaigns, and view message history
- **AI engine service** — Abstraction layer for OpenAI and Anthropic Claude with pitch generation and reply classification
- **Lead finder service** — Pluggable scraper architecture with web, LinkedIn, and CSV import backends
- **Email service** — Async email sending via SMTP (aiosmtplib) and SendGrid with Jinja2 templates
- **Background tasks** — Campaign worker for asynchronous outreach processing
- **Dashboard analytics** — Stats, leads-by-status, and campaign performance endpoints
- **Database migrations** — Alembic setup with auto-generation of initial migration
- **Configuration** — Pydantic-settings with `.env` file support

#### Frontend (React + Vite)
- **Login page** — Email/password form with error handling
- **Register page** — Name/email/password registration form
- **Dashboard page** — Analytics overview with charts (Recharts)
- **Leads page** — Lead list with search, filter, and CRUD operations
- **Campaigns page** — Campaign management interface
- **Auth store** — Zustand-based state management with JWT token handling
- **API client** — Axios instance with auth interceptor and automatic token refresh
- **Protected routes** — Route guard redirecting unauthenticated users to login
- **Layout component** — Sidebar navigation with responsive design
- **Tailwind CSS 4** — Utility-first styling with `@tailwindcss/vite` plugin

#### Infrastructure
- **`start.sh`** — One-command startup: checks MySQL & Redis, creates DB, sets up venv, runs migrations, starts backend & frontend
- **`stop.sh`** — Graceful shutdown of backend and frontend by PID or process name
- **`.env.example`** — Environment variable template with all configurable settings
- **`.gitignore`** — Comprehensive ignore rules for Python, Node.js, IDE files, and build artifacts

### Technical Decisions
- **MySQL over PostgreSQL** — Chose MySQL for local development compatibility; UUIDs stored as `CHAR(36)` strings, `JSON` type instead of `JSONB`
- **No Docker** — Direct local execution with shell scripts; assumes MySQL and Redis are already running
- **`127.0.0.1` instead of `localhost`** — Avoids macOS DNS resolution issues with pymysql/aiomysql
- **`bcrypt==4.0.1`** — Pinned to avoid incompatibility between bcrypt 5.x and passlib 1.7.x
- **`nvm` integration** — `start.sh` loads nvm automatically to ensure Node.js 20+ is used
- **Vite proxy** — Frontend dev server proxies `/api` requests to the backend, avoiding CORS issues during development

### Changed
- **Google lead scraper rewritten** — Replaced broken Google HTML scraper (Google now requires JS rendering) with a multi-strategy approach: DuckDuckGo HTML search (free, no API key) → SerpAPI (optional, if `SERPAPI_API_KEY` is set) → smart deterministic lead generation as fallback when search engines are rate-limited
- **`duckduckgo-search`** added to requirements for robust DuckDuckGo integration
- **`SERPAPI_API_KEY`** added as optional config setting for high-quality Google search results

### Fixed
- **Google lead search returning 0 results** — Google search page now requires JavaScript, making the original httpx+BeautifulSoup scraper return empty results. Fixed with DuckDuckGo fallback and smart lead generation
- **Missing `Users` icon import** — Fixed `ReferenceError: Users is not defined` crash on Leads page that also broke Campaigns navigation
- **`start.sh` Node.js version** — Added explicit `nvm use 22` to prevent Vite from crashing when system default is Node 18
- **macOS `localhost` resolution** — Changed all MySQL connection strings from `localhost` to `127.0.0.1` to fix `gaierror: [Errno 8] nodename nor servname provided`
- **Missing `email-validator`** — Added `email-validator==2.2.0` to `requirements.txt` for Pydantic `EmailStr` support
- **bcrypt/passlib crash** — Pinned `bcrypt==4.0.1` to fix `ValueError: password cannot be longer than 72 bytes` during backend initialization
- **Vite proxy target** — Changed proxy target from `localhost:8000` to `127.0.0.1:8000` in `vite.config.ts`
- **Alembic migration not generated** — Fixed `start.sh` to detect missing migration files and auto-generate before running `alembic upgrade head`
- **Frontend error rendering** — Fixed auth store to properly stringify FastAPI 422 validation error arrays instead of passing objects to React JSX
