# Release Desk API Documentation

## Base URL

```
Development: http://localhost:8000
Production: https://yourdomain.com
```

## Authentication

Release Desk uses session-based authentication for web access and can support token authentication for API access.

### Login

```http
POST /api/v1/users/login/
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "your-password"
}
```

**Response:**
```json
{
  "user": {
    "id": 1,
    "email": "user@example.com",
    "first_name": "John",
    "last_name": "Doe"
  },
  "token": "session-token"
}
```

## Core Endpoints

### Tenants (Workspaces)

#### List Workspaces
```http
GET /api/v1/tenants/workspaces/
```

#### Get Workspace Details
```http
GET /api/v1/tenants/workspaces/{id}/
```

#### Switch Workspace
```http
POST /api/v1/tenants/switch/
Content-Type: application/json

{
  "tenant_id": 1
}
```

### Cases

#### List Cases
```http
GET /api/v1/cases/?status=open&page=1
```

**Query Parameters:**
- `status`: open, pending, completed, cancelled
- `page`: Page number
- `search`: Search by case number or title

#### Get Case Details
```http
GET /api/v1/cases/{id}/
```

#### Create Case
```http
POST /api/v1/cases/
Content-Type: application/json

{
  "contact_id": 1,
  "title": "New enquiry",
  "description": "Customer wants to order...",
  "priority": 2
}
```

### Contacts

#### List Contacts
```http
GET /api/v1/contacts/?contact_type=customer
```

#### Get Contact Details
```http
GET /api/v1/contacts/{id}/
```

#### Create Contact
```http
POST /api/v1/contacts/
Content-Type: application/json

{
  "name": "John Doe",
  "phone": "+254712345678",
  "whatsapp_phone": "+254712345678",
  "email": "john@example.com",
  "contact_type": "customer"
}
```

### Payments

#### List Payments
```http
GET /api/v1/payments/?status=confirmed
```

**Query Parameters:**
- `status`: received, pending_verification, confirmed, rejected, reversed, disputed
- `evidence_tier`: 1-5

#### Get Payment Details
```http
GET /api/v1/payments/{id}/
```

**Response:**
```json
{
  "id": 1,
  "receipt_number": "QAX7KLM8YZ",
  "amount": "5000.00",
  "currency": "KES",
  "payer_phone": "254712345678",
  "payer_name": "John Doe",
  "status": "confirmed",
  "evidence_tier": 4,
  "evidence_tier_display": "Provider Query",
  "can_release_goods": true,
  "payment_date": "2026-12-14T10:30:00Z",
  "verified_at": "2026-12-14T10:31:00Z"
}
```

### Actions (Proposed Actions)

#### List Pending Approvals
```http
GET /api/v1/actions/?status=pending_approval
```

#### Get Action Details
```http
GET /api/v1/actions/{id}/
```

**Response:**
```json
{
  "id": 1,
  "action_type": "release_goods",
  "risk_level": "high",
  "status": "pending_approval",
  "case": {
    "id": 1,
    "case_number": "CASE-202612-0001",
    "title": "Order from John"
  },
  "required_payment": {
    "id": 1,
    "receipt_number": "QAX7KLM8YZ",
    "amount": "5000.00",
    "status": "confirmed",
    "evidence_tier": 4
  },
  "created_at": "2026-12-14T10:35:00Z",
  "approval_expires_at": null
}
```

#### Approve Action
```http
POST /api/v1/actions/{id}/approve/
Content-Type: application/json

{
  "notes": "Approved after verifying payment"
}
```

#### Reject Action
```http
POST /api/v1/actions/{id}/reject/
Content-Type: application/json

{
  "reason": "Payment amount mismatch"
}
```

### Audit Logs

#### List Audit Logs
```http
GET /api/v1/audit/?action=payment_verified&page=1
```

**Query Parameters:**
- `action`: Filter by action type
- `date_from`: ISO date (YYYY-MM-DD)
- `date_to`: ISO date (YYYY-MM-DD)

#### Verify Audit Chain
```http
GET /api/v1/audit/verify-chain/
```

**Response:**
```json
{
  "total_entries": 1543,
  "issues_found": 0,
  "last_sequence": 1543,
  "last_hash": "a1b2c3d4...",
  "chain_valid": true
}
```

### Events

#### List Events
```http
GET /api/v1/events/?source=whatsapp&status=processed
```

## Webhook Endpoints

### WhatsApp Webhook

**Verification (GET):**
```http
GET /webhooks/whatsapp/?hub.mode=subscribe&hub.verify_token=YOUR_TOKEN&hub.challenge=CHALLENGE
```

**Events (POST):**
```http
POST /webhooks/whatsapp/
X-Hub-Signature-256: sha256=SIGNATURE
Content-Type: application/json

{
  "entry": [{
    "changes": [{
      "value": {
        "messages": [{
          "id": "wamid.xxx",
          "from": "254712345678",
          "type": "text",
          "text": {
            "body": "Hello, I want to order..."
          }
        }]
      }
    }]
  }]
}
```

### M-Pesa Daraja Webhook

```http
POST /webhooks/daraja/callback/
Content-Type: application/json

{
  "TransactionType": "Pay Bill",
  "TransID": "QAX7KLM8YZ",
  "TransTime": "20261214103000",
  "TransAmount": "5000.00",
  "BusinessShortCode": "174379",
  "BillRefNumber": "ORDER-001",
  "MSISDN": "254712345678",
  "FirstName": "John",
  "MiddleName": "",
  "LastName": "Doe"
}
```

**Response:**
```json
{
  "ResultCode": 0,
  "ResultDesc": "Accepted"
}
```

## Error Responses

All API endpoints return errors in this format:

```json
{
  "error": "Error message",
  "detail": "Detailed explanation",
  "code": "ERROR_CODE"
}
```

**Common HTTP Status Codes:**
- `200 OK`: Success
- `201 Created`: Resource created
- `400 Bad Request`: Invalid request data
- `401 Unauthorized`: Authentication required
- `403 Forbidden`: Insufficient permissions
- `404 Not Found`: Resource not found
- `429 Too Many Requests`: Rate limit exceeded
- `500 Internal Server Error`: Server error

## Rate Limiting

- **API Endpoints:** 100 requests per minute per user
- **Webhook Endpoints:** 1000 requests per minute per tenant

## Webhooks Best Practices

1. **Always verify signatures** (WhatsApp)
2. **Return 200 OK quickly** - process async
3. **Handle duplicates** - use idempotency keys
4. **Implement retries** - with exponential backoff
5. **Log all webhook payloads** - for debugging

## Testing

### Test Credentials

**Sandbox M-Pesa:**
- Consumer Key: Available from Daraja Portal
- Consumer Secret: Available from Daraja Portal
- Shortcode: 174379 (sandbox)
- Test number: 254708374149

**WhatsApp Test:**
- Use Meta's test phone number
- Send test messages to verify webhook

## Support

For API support:
- Email: api-support@yourdomain.com
- Docs: https://docs.yourdomain.com
