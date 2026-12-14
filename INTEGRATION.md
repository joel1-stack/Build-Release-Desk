# Frontend-Backend Integration Guide

## Overview

Release Desk V1 now has a complete frontend-backend integration with a single-page application and full REST API.

## Frontend

**Location**: `static/app/index.html`

**Access**: Navigate to `/app/` after starting the server

**Features**:
- Authentication (register, login, logout)
- Dashboard with overview statistics
- Cases management (create, list, close, reopen)
- Contacts management (CRUD operations)
- Events log (view all system events)
- Payments tracking (record, verify, view evidence tiers)
- Approvals workflow (approve/reject/execute actions)
- Audit logs (tamper-evident audit trail)

## API Endpoints

### Authentication
- `POST /api/v1/auth/register/` - Register new user and workspace
- `POST /api/v1/auth/login/` - Login and get token
- `POST /api/v1/auth/logout/` - Logout (delete token)
- `GET /api/v1/auth/me/` - Get current user info

### Dashboard
- `GET /api/v1/dashboard/overview/` - Get statistics for dashboard

### Resources (Standard REST endpoints)
- `/api/v1/cases/` - Case management
  - Custom actions: `POST /{id}/close/`, `POST /{id}/reopen/`
- `/api/v1/contacts/` - Contact management
- `/api/v1/events/` - Event log (read + create)
- `/api/v1/payments/` - Payment tracking (read + create)
  - Custom actions: `POST /{id}/verify/`, `GET /{id}/evidence/`
- `/api/v1/actions/` - Proposed actions
  - Custom actions: `POST /{id}/approve/`, `POST /{id}/reject/`, `POST /{id}/cancel/`, `POST /{id}/execute/`
- `/api/v1/approvals/` - Pending approvals (read-only)
- `/api/v1/audit-logs/` - Audit trail (read-only)

### Webhooks
- `POST /webhooks/whatsapp/` - WhatsApp Cloud API webhook
- `POST /webhooks/daraja/{token}/` - M-Pesa Daraja callback

## Authentication

The API uses **Token Authentication** as the primary method:

```javascript
// Store token after login/register
localStorage.rd_token = response.token;

// Include in all requests
headers: {
  'Authorization': 'Token ' + localStorage.rd_token
}
```

Session authentication is also available as a fallback for browser-based testing.

## Running Locally

1. **Copy environment variables**:
   ```bash
   cp .env.example .env
   ```

2. **Start services with Docker**:
   ```bash
   docker-compose up -d
   ```

3. **Run migrations**:
   ```bash
   docker-compose exec web python manage.py migrate
   ```

4. **Create superuser** (optional):
   ```bash
   docker-compose exec web python manage.py createsuperuser
   ```

5. **Access the app**:
   - Frontend: http://localhost:8000/app/
   - Admin: http://localhost:8000/admin/
   - API: http://localhost:8000/api/v1/

## Development Without Docker

If you want to run locally without Docker:

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Update .env for local services:
   ```
   DATABASE_URL=postgresql://user:pass@localhost:5432/releasedesk
   REDIS_URL=redis://localhost:6379/0
   ```

3. Start PostgreSQL and Redis locally

4. Run migrations:
   ```bash
   python manage.py migrate
   ```

5. Start Celery worker (separate terminal):
   ```bash
   celery -A release_desk worker -l info
   ```

6. Start Celery beat (separate terminal):
   ```bash
   celery -A release_desk beat -l info
   ```

7. Start Django dev server:
   ```bash
   python manage.py runserver
   ```

## API Testing

Use the browsable API at http://localhost:8000/api/v1/ when logged in with session auth.

Or use curl/httpie/Postman:

```bash
# Register
curl -X POST http://localhost:8000/api/v1/auth/register/ \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"testpass123","name":"Test User","workspace":"Test Workspace"}'

# Login
curl -X POST http://localhost:8000/api/v1/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"testpass123"}'

# Use token in subsequent requests
curl -H "Authorization: Token YOUR_TOKEN_HERE" \
  http://localhost:8000/api/v1/dashboard/overview/
```

## Multi-Tenant Architecture

All data is automatically scoped to the user's tenant (workspace). The middleware and viewsets handle tenant isolation transparently.

## Security Features

- Token-based authentication
- CSRF protection for session auth
- Tenant isolation in all queries
- Audit logging for all mutations
- Policy checks for high-risk actions
- Payment verification tiers (1-5)
- Approval digest locking
- Kill switch for emergency shutdown

## Next Steps

- Configure WhatsApp webhook in Meta Developer Portal
- Configure M-Pesa Daraja callback URL
- Set up production Anthropic API key
- Configure HTTPS with Caddy
- Set up monitoring (Sentry, etc.)
- Deploy to VPS or cloud provider

## Documentation

- Architecture: `docs/ARCHITECTURE.md`
- Deployment: `docs/DEPLOYMENT.md`
- API Reference: `docs/API.md`
- Quick Start: `QUICKSTART.md`
