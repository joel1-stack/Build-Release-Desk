# Release Desk V1

**Business Action Control System**

> Nothing goes out until the evidence says so. Release Desk proposes, you approve, and every decision leaves a record.

[![License: Proprietary](https://img.shields.io/badge/License-Proprietary-red.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Django 4.2+](https://img.shields.io/badge/django-4.2+-green.svg)](https://www.djangoproject.com/)

## What is Release Desk?

Release Desk is an **approval-and-evidence layer** between incoming business events (WhatsApp enquiries, M-Pesa payments, emails) and consequential actions (customer replies, goods release, refunds). 

**The Core Promise:**
- AI reads messages and proposes actions
- Deterministic code verifies evidence and policy
- Nothing executes without proper approval
- Every action leaves a tamper-evident audit trail

## Key Features

✅ **Multi-Tenant Architecture** - Workspace isolation from day one  
✅ **5-Tier Evidence Verification** - From screenshots to reconciled statements  
✅ **Approval Workflow** - Risk-based (low/medium/high) with expiry  
✅ **WhatsApp Integration** - Cloud API with signature verification  
✅ **M-Pesa Integration** - Daraja callbacks with layered security  
✅ **AI Understanding** - Anthropic Claude with spend tracking & kill switch  
✅ **Hash-Chained Audit** - Tamper-evident, append-only logs  
✅ **PWA Ready** - Installable, works offline  

## Quick Start

### Prerequisites

- Python 3.11+
- PostgreSQL 15+
- Redis 7+
- Docker & Docker Compose (recommended)

### Installation

```bash
# Clone repository
git clone https://github.com/joel1-stack/Build-Release-Desk.git
cd Build-Release-Desk

# Copy environment template
cp .env.example .env

# Generate encryption key
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"

# Edit .env with your keys
nano .env
```

### Run with Docker (Recommended)

```bash
# Start all services
docker-compose up -d --build

# Run migrations
docker-compose exec web python manage.py migrate

# Create superuser
docker-compose exec web python manage.py createsuperuser

# Access at http://localhost:8000
```

### Run Locally

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run migrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser

# Start services
python manage.py runserver  # Terminal 1
celery -A release_desk worker -l info  # Terminal 2
celery -A release_desk beat -l info  # Terminal 3
```

## Architecture

```
WhatsApp/M-Pesa/Email
         ↓
    Event Storage (idempotent)
         ↓
    AI Understanding (propose)
         ↓
    Policy Engine (verify)
         ↓
    Human Approval (authorize)
         ↓
    Execution (controlled)
         ↓
    Audit Log (tamper-evident)
```

## API Endpoints

Base URL: `/api/v1/`

| Endpoint | Purpose |
|----------|---------|
| `/auth/*` | Authentication & registration |
| `/workspaces/` | Multi-tenant workspaces |
| `/dashboard/*` | Dashboard statistics |
| `/cases/` | Business matter tracking |
| `/contacts/` | Customer/supplier records |
| `/events/` | Incoming events (WhatsApp, M-Pesa) |
| `/actions/` | Proposed actions & approvals |
| `/payments/` | 5-tier payment verification |
| `/audit-logs/` | Hash-chained audit trail |
| `/webhooks/whatsapp/` | WhatsApp Cloud API receiver |
| `/webhooks/daraja/` | M-Pesa Daraja callbacks |

Full API documentation: [docs/API.md](docs/API.md)

## Project Structure

```
release-desk/
├── apps/              # Django apps (tenants, users, events, etc.)
├── libs/              # Utilities (encryption, policy, evidence)
├── release_desk/      # Django project settings
├── static/            # CSS, JS, PWA manifest
├── templates/         # HTML templates
├── docs/              # Documentation
└── docker-compose.yml # Service orchestration
```

## Security

- **Multi-tenant isolation** - Row-level security
- **Kill switch** - Global agent execution disable
- **Approval expiry** - 24-hour default
- **Evidence tiers** - Only tier 4+ can release goods
- **Payload digest** - Tamper detection
- **Audit chain** - Hash-linked, append-only
- **Encrypted credentials** - Fernet encryption
- **Webhook verification** - HMAC signatures

## Configuration

Required environment variables:

```bash
SECRET_KEY=your-django-secret-key
ENCRYPTION_KEY=your-fernet-key
ANTHROPIC_API_KEY=your-anthropic-key
WHATSAPP_ACCESS_TOKEN=your-whatsapp-token
MPESA_CONSUMER_KEY=your-daraja-key
```

See `.env.example` for complete list.

## Development

```bash
# Run tests
python manage.py test

# Create migrations
python manage.py makemigrations

# Check code
black . && flake8 . && isort .

# View logs
docker-compose logs -f
```

## Deployment

See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for production deployment guide.

**Production checklist:**
- [ ] Set DEBUG=False
- [ ] Strong SECRET_KEY (50+ chars)
- [ ] Configure PostgreSQL with backups
- [ ] Set up Redis persistence
- [ ] Enable HTTPS (Caddy auto-configures)
- [ ] Configure Sentry monitoring
- [ ] Test backup restore

## Documentation

- [Architecture Overview](docs/ARCHITECTURE.md)
- [API Documentation](docs/API.md)
- [Deployment Guide](docs/DEPLOYMENT.md)
- [Quick Start Guide](QUICKSTART.md)

## Technology Stack

- **Backend:** Django 4.2+, Django REST Framework
- **Database:** PostgreSQL 15+ (multi-tenant, row-level security)
- **Cache/Queue:** Redis + Celery (4 queues)
- **AI:** Anthropic Claude (spend tracking, kill switch)
- **Deployment:** Docker Compose, Caddy (auto HTTPS)
- **Monitoring:** Sentry

## License

Proprietary - All rights reserved

## Support

- **Documentation:** [docs/](docs/)
- **Issues:** [GitHub Issues](https://github.com/joel1-stack/Build-Release-Desk/issues)
- **Email:** support@releasedesk.io

---

**Built for businesses that need to coordinate actual customer commitments, payments, and releases across disconnected systems.**
