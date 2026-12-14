# Release Desk V1 - Architecture Overview

## System Design Principles

Release Desk is built on three core principles from the business document:

1. **The AI proposes; deterministic code decides**
   - LLMs classify, summarize, and draft
   - Policy engine makes all money/access decisions
   - No execution without approval

2. **Evidence tiers matter**
   - 5-tier payment verification system
   - Tier 4+ required for goods release
   - Each tier explicitly tracked and auditable

3. **Everything leaves a record**
   - Append-only audit log with hash chain
   - Tamper-evident checkpoints
   - Complete action history

## High-Level Architecture

```
┌─────────────┐
│   Browser   │
│  (PWA/Web)  │
└──────┬──────┘
       │
       ↓
┌─────────────────────────────────────────┐
│          Caddy (Reverse Proxy)          │
│     Auto HTTPS, Static Files, CDN       │
└──────┬──────────────────────────────────┘
       │
       ↓
┌─────────────────────────────────────────┐
│         Django Web Application          │
│  ┌────────────────────────────────────┐ │
│  │  Multi-Tenant Middleware           │ │
│  │  - Workspace Isolation             │ │
│  │  - Row-Level Security              │ │
│  └────────────────────────────────────┘ │
│  ┌────────────────────────────────────┐ │
│  │  API Layer (Django REST Framework) │ │
│  └────────────────────────────────────┘ │
│  ┌────────────────────────────────────┐ │
│  │  Business Logic                    │ │
│  │  - Cases, Contacts, Payments       │ │
│  │  - Actions, Approvals              │ │
│  │  - Evidence Verification           │ │
│  └────────────────────────────────────┘ │
└──────┬──────────────────────────────────┘
       │
       ├─────────────────┬─────────────────┐
       ↓                 ↓                 ↓
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│  PostgreSQL  │  │    Redis     │  │   Object     │
│   Database   │  │ Cache/Queue  │  │   Storage    │
└──────────────┘  └──────┬───────┘  └──────────────┘
                         │
                         ↓
                  ┌──────────────┐
                  │    Celery    │
                  │   Workers    │
                  │              │
                  │ - Events     │
                  │ - AI Tasks   │
                  │ - Execution  │
                  │ - Audit      │
                  └──────┬───────┘
                         │
       ┌─────────────────┼─────────────────┐
       ↓                 ↓                 ↓
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│  Anthropic   │  │   WhatsApp   │  │   M-Pesa     │
│  Claude API  │  │  Cloud API   │  │   Daraja     │
└──────────────┘  └──────────────┘  └──────────────┘
```

## Data Flow: Payment to Release

This is the critical path that demonstrates the evidence-gating principle:

```
1. M-Pesa Callback Arrives
   ↓
2. Store Raw Event (tier 3 - callback received)
   ↓
3. Create Payment Record
   - Status: pending_verification
   - Evidence tier: 3 (callback)
   ↓
4. Queue Verification Task
   ↓
5. Query Daraja Transaction Status
   ↓
6. Upgrade to Tier 4 (provider query)
   - Status: confirmed
   - Evidence tier: 4
   ↓
7. AI Proposes Release Action
   - Risk level: high
   - Required payment: linked
   ↓
8. Policy Engine Evaluates
   - Check kill switch: enabled ✓
   - Check approval: not yet ✗
   - Decision: requires approval
   ↓
9. Human Approval
   - User reviews evidence
   - Approves action
   ↓
10. Policy Engine Re-checks
   - Kill switch: enabled ✓
   - Approval: valid ✓
   - Payment tier: 4 ✓
   - Payload unchanged: ✓
   - Decision: allowed
   ↓
11. Execution
   - Action executed
   - External reference recorded
   - Audit log updated
```

## Component Details

### 1. Web Layer (Django)

**Responsibilities:**
- Serve HTML/PWA interface
- Provide REST API
- Handle authentication
- Enforce tenant isolation

**Key Files:**
- `release_desk/settings/` - Configuration
- `release_desk/urls.py` - Routing
- `apps/*/views.py` - Request handlers

### 2. Data Layer (PostgreSQL)

**Schema Design:**
- Every table has `tenant_id` for isolation
- Indexes on tenant + status/date fields
- Row-level security for multi-tenancy

**Key Tables:**
- `tenants` - Workspace isolation
- `events` - Raw event storage
- `payments` - Evidence-tracked payments
- `proposed_actions` - Action records with approval binding
- `audit_logs` - Hash-chained audit trail

### 3. Queue Layer (Celery + Redis)

**Four Queues:**
- `events` - High priority event processing
- `ai` - AI understanding tasks
- `execution` - Action execution
- `default` - Other background work

**Periodic Tasks (Celery Beat):**
- Daily digest (8 AM)
- Stale enquiry check (every 4 hours)
- Payment reconciliation (every 2 hours)
- Audit checkpoint (2 AM daily)

### 4. AI Layer (Anthropic Claude)

**Usage Pattern:**
```python
# AI never executes, only proposes
result = ai.classify(message)
proposed_action = ProposedAction.create(
    action_type='send_reply',
    action_payload={'message': result.draft},
    risk_level='medium'  # Requires approval
)
```

**Cost Controls:**
- Daily spend cap per tenant
- Task queuing and prioritization
- Model selection (Haiku for classification, Sonnet for drafting)
- Spend tracking and alerts

### 5. Webhook Layer

**WhatsApp:**
- GET: Verification challenge
- POST: Message events with HMAC signature

**M-Pesa Daraja:**
- POST: Payment callbacks (unsigned)
- Layered security: URL secret + IP allow + payload validation

**Security Pattern:**
```python
# Store first, process later
event = Event.create(raw_payload=data, external_id=unique_id)
acknowledge_immediately()
process_event.delay(event.id)  # Async
```

### 6. Policy Engine (Deterministic)

**Decision Logic:**
```python
def can_execute(action):
    if kill_switch_active:
        return False
    
    if action.risk_level == HIGH:
        if not action.approved:
            return False
        if action.required_payment:
            if payment.evidence_tier < 4:
                return False
    
    if action.payload_changed:
        return False
    
    return True
```

## Security Layers

### 1. Network Security
- Firewall: Only 80, 443, SSH
- Caddy: Auto HTTPS, security headers
- DDoS protection: Cloudflare (optional)

### 2. Application Security
- CSRF tokens on all mutations
- Session-based auth with secure cookies
- SQL injection prevention (ORM)
- XSS prevention (template escaping)

### 3. Data Security
- Encrypted credentials (Fernet)
- Hashed passwords (Django default)
- SSL/TLS in transit
- Database encryption at rest (optional)

### 4. Business Logic Security
- Kill switch (global agent disable)
- Spend caps (per tenant, per agent)
- Approval expiry (24 hours)
- Tamper detection (payload digest)

### 5. Audit Security
- Append-only logs
- Hash chain linking
- External checkpoints
- Chain verification

## Scaling Strategy

### Phase 1: Single Server (0-50 businesses)
- Current architecture
- One VPS with Docker Compose
- Sufficient for V1

### Phase 2: Separated Services (50-500 businesses)
- Managed PostgreSQL
- Managed Redis
- Multiple web instances
- Dedicated worker machines
- Load balancer

### Phase 3: Distributed (500+ businesses)
- Database read replicas
- Regional deployment
- CDN for static assets
- Horizontal worker scaling
- Advanced monitoring

## Monitoring Points

### Application Metrics
- Request latency (p50, p95, p99)
- Error rates by endpoint
- Background task success/failure rates
- Queue depths

### Business Metrics
- Events processed per hour
- AI tasks per tenant
- Approval turnaround time
- Payment verification time

### Infrastructure Metrics
- CPU usage
- Memory usage
- Database connections
- Queue length
- Disk I/O

## Failure Modes and Recovery

### Database Failure
- **Detection:** Health check fails
- **Impact:** Complete outage
- **Recovery:** Restore from backup, replay events
- **Prevention:** Managed PostgreSQL with auto-failover

### Redis Failure
- **Detection:** Queue tasks fail
- **Impact:** No async processing
- **Recovery:** Restart Redis, tasks auto-retry
- **Prevention:** Redis persistence enabled

### Webhook Delivery Failure
- **Detection:** External system retries
- **Impact:** Missed events
- **Recovery:** Idempotency prevents duplicates
- **Prevention:** Fast acknowledgment, async processing

### AI Provider Outage
- **Detection:** API errors
- **Impact:** No AI understanding
- **Recovery:** Queue backs up, processes when restored
- **Prevention:** Retry logic, fallback models

### Worker Crash
- **Detection:** No task processing
- **Impact:** Delayed background work
- **Recovery:** Docker auto-restarts
- **Prevention:** Health checks, exception handling

## Development vs Production

| Aspect | Development | Production |
|--------|-------------|------------|
| DEBUG | True | False |
| Secret Keys | Simple | Strong (50+ chars) |
| Database | SQLite or local Postgres | Managed PostgreSQL |
| Redis | Local | Managed with persistence |
| Celery | Eager mode (optional) | Separate workers |
| SSL | Not required | Required (Caddy auto) |
| Monitoring | Console logs | Sentry + uptime checks |
| Backups | Optional | Daily automated |
| Email | Console backend | SMTP |

## Technology Choices Rationale

**Django:** Mature, batteries-included, excellent ORM, strong security defaults

**PostgreSQL:** ACID compliance, JSON support, row-level security, proven scale

**Celery:** Industry standard for Python async tasks, Redis integration

**Anthropic Claude:** Strong reasoning, function calling, competitive pricing

**Docker Compose:** Simple deployment, service orchestration, easy rollback

**Caddy:** Auto HTTPS, simple config, modern defaults

**PWA:** Installable, offline-capable, no app store approval needed
