# Release Desk V1 - Deployment Guide

This guide covers deploying Release Desk from development to production.

## Pre-Deployment Checklist

Before deploying to production, ensure you have:

- [ ] Completed WhatsApp Business verification with Meta
- [ ] Obtained Daraja sandbox credentials (or production shortcode)
- [ ] Generated a strong `SECRET_KEY` (50+ characters)
- [ ] Generated an `ENCRYPTION_KEY` using Fernet
- [ ] Set up a domain with DNS pointing to your server
- [ ] Configured SSL certificates (Caddy handles this automatically)
- [ ] Set up PostgreSQL database with backups
- [ ] Set up Redis with persistence
- [ ] Configured Sentry for error monitoring
- [ ] Created Telegram bot for approval notifications
- [ ] Tested backup and restore procedures

## Environment Setup

### 1. Generate Secret Keys

```bash
# Generate Django SECRET_KEY
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"

# Generate encryption key
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

### 2. Production Environment Variables

Create `.env` file (never commit this):

```bash
# Django
SECRET_KEY=your-50-character-secret-key-here
DEBUG=False
ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com
DJANGO_SETTINGS_MODULE=release_desk.settings.production

# Database
DATABASE_URL=postgresql://user:password@localhost:5432/releasedesk_production

# Redis
REDIS_URL=redis://localhost:6379/0

# Security
SECURE_SSL_REDIRECT=True
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True

# AI Configuration
ANTHROPIC_API_KEY=sk-ant-api03-your-production-key
ANTHROPIC_MODEL=claude-3-5-sonnet-20241022
AI_DAILY_SPEND_CAP_USD=100.00

# WhatsApp Cloud API
WHATSAPP_PHONE_NUMBER_ID=your-phone-number-id
WHATSAPP_ACCESS_TOKEN=your-permanent-token
WHATSAPP_APP_SECRET=your-app-secret
WHATSAPP_VERIFY_TOKEN=your-secure-verify-token-min-20-chars

# M-Pesa Daraja (Production)
MPESA_ENVIRONMENT=production
MPESA_CONSUMER_KEY=your-production-consumer-key
MPESA_CONSUMER_SECRET=your-production-consumer-secret
MPESA_SHORTCODE=your-production-shortcode
MPESA_PASSKEY=your-production-passkey
MPESA_CALLBACK_URL=https://yourdomain.com/webhooks/daraja/callback
MPESA_TIMEOUT_URL=https://yourdomain.com/webhooks/daraja/timeout
MPESA_RESULT_URL=https://yourdomain.com/webhooks/daraja/result

# Encryption
ENCRYPTION_KEY=your-fernet-encryption-key

# Telegram Bot
TELEGRAM_BOT_TOKEN=your-bot-token

# Email
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
DEFAULT_FROM_EMAIL=noreply@yourdomain.com

# Monitoring
SENTRY_DSN=https://your-sentry-dsn
SENTRY_ENVIRONMENT=production

# Kill Switch
AGENTS_ENABLED=True
```

## Deployment Options

### Option 1: Single VPS Deployment (Recommended for V1)

#### Using Hetzner or DigitalOcean

**1. Provision Server**
- Ubuntu 22.04 LTS or newer
- Minimum: 2 vCPU, 4 GB RAM
- Recommended: 2 vCPU, 8 GB RAM
- Storage: 40 GB SSD

**2. Initial Server Setup**

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER

# Install Docker Compose
sudo apt install docker-compose-plugin -y

# Logout and login again for docker group to take effect
```

**3. Clone and Configure**

```bash
# Clone repository
git clone <your-repo-url> /opt/release-desk
cd /opt/release-desk

# Copy environment file
cp .env.example .env
nano .env  # Edit with production values

# Set correct permissions
chmod 600 .env
```

**4. Configure Domain in Caddyfile**

```bash
nano Caddyfile
```

Replace `localhost` with your domain:

```
yourdomain.com {
    reverse_proxy web:8000
    # ... rest of configuration
}
```

**5. Deploy**

```bash
# Build and start services
docker-compose up -d --build

# Run migrations
docker-compose exec web python manage.py migrate

# Create superuser
docker-compose exec web python manage.py createsuperuser

# Collect static files
docker-compose exec web python manage.py collectstatic --noinput

# Check logs
docker-compose logs -f
```

**6. Verify Deployment**

- Visit `https://yourdomain.com` - should show homepage
- Visit `https://yourdomain.com/admin` - should show admin login
- Visit `https://yourdomain.com/health/` - should return healthy status

### Option 2: Managed Services Deployment

#### Using DigitalOcean Managed Services

**Services:**
- App Platform (web + workers)
- Managed PostgreSQL
- Managed Redis

**Benefits:**
- Automatic scaling
- Managed backups
- Zero-downtime deployments
- Less operational overhead

**Cost:** ~$100-200/month for small deployment

## Post-Deployment Configuration

### 1. Configure WhatsApp Webhook

In Meta Business Suite:

1. Go to your WhatsApp app configuration
2. Navigate to Webhooks
3. Enter callback URL: `https://yourdomain.com/webhooks/whatsapp/`
4. Enter verify token (from your `.env`)
5. Subscribe to message events

### 2. Configure Daraja Callback URLs

Contact Safaricom to register:
- Callback URL: `https://yourdomain.com/webhooks/daraja/callback`
- Timeout URL: `https://yourdomain.com/webhooks/daraja/timeout`
- Result URL: `https://yourdomain.com/webhooks/daraja/result`

### 3. Set Up Backups

**Automated Daily Backups:**

```bash
# Create backup script
sudo nano /opt/release-desk/backup.sh
```

```bash
#!/bin/bash
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/opt/backups/release-desk"
mkdir -p $BACKUP_DIR

# Database backup
docker-compose exec -T db pg_dump -U releasedesk releasedesk | gzip > $BACKUP_DIR/db_$DATE.sql.gz

# Media files backup
tar -czf $BACKUP_DIR/media_$DATE.tar.gz media/

# Keep only last 30 days
find $BACKUP_DIR -type f -mtime +30 -delete

echo "Backup completed: $DATE"
```

```bash
# Make executable
chmod +x /opt/release-desk/backup.sh

# Add to crontab (daily at 2 AM)
sudo crontab -e
# Add: 0 2 * * * /opt/release-desk/backup.sh
```

### 4. Configure Monitoring

**Uptime Monitoring:**
- UptimeRobot (free)
- Monitor: `https://yourdomain.com/health/`
- Alert on: Down for 2 minutes

**Error Monitoring:**
- Sentry already configured via `SENTRY_DSN`
- Configure alerts for new issues

**Resource Monitoring:**
```bash
# View resource usage
docker stats

# View logs
docker-compose logs -f --tail=100
```

## Security Hardening

### 1. Firewall Configuration

```bash
# Allow only necessary ports
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow ssh
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
```

### 2. SSH Hardening

```bash
# Disable password authentication
sudo nano /etc/ssh/sshd_config
# Set: PasswordAuthentication no
# Set: PubkeyAuthentication yes
sudo systemctl restart sshd
```

### 3. Automatic Security Updates

```bash
sudo apt install unattended-upgrades -y
sudo dpkg-reconfigure -plow unattended-upgrades
```

## Scaling Considerations

### When to Scale

Scale when you observe:
- CPU usage consistently >70%
- Memory usage >80%
- Database connections near max
- Response times >500ms p95
- Queue delays >30 seconds

### Scaling Steps

**1. Vertical Scaling (Easier)**
- Upgrade to larger VPS
- More CPU/RAM handles more load

**2. Horizontal Scaling (Better long-term)**
- Separate database server
- Multiple web instances behind load balancer
- Dedicated worker machines
- Read replicas for database

## Troubleshooting

### Services won't start

```bash
# Check logs
docker-compose logs

# Check specific service
docker-compose logs web
docker-compose logs db
docker-compose logs redis

# Restart services
docker-compose restart
```

### Database connection errors

```bash
# Check database is running
docker-compose ps db

# Check database logs
docker-compose logs db

# Verify connection settings in .env
```

### Webhook not receiving events

1. Check webhook URL is accessible: `curl https://yourdomain.com/webhooks/whatsapp/`
2. Verify SSL certificate is valid
3. Check webhook signature verification
4. Review event logs in database

### High memory usage

```bash
# Check which service is using memory
docker stats

# Restart heavy services
docker-compose restart celery_worker
docker-compose restart web
```

## Rollback Procedure

If deployment fails:

```bash
# Stop services
docker-compose down

# Restore database
gunzip < /opt/backups/release-desk/db_TIMESTAMP.sql.gz | docker-compose exec -T db psql -U releasedesk releasedesk

# Restore media
tar -xzf /opt/backups/release-desk/media_TIMESTAMP.tar.gz

# Checkout previous version
git checkout <previous-commit>

# Rebuild and restart
docker-compose up -d --build
```

## Production Checklist

Before going live with real customers:

- [ ] SSL certificate active and valid
- [ ] Backups running and tested restore
- [ ] Monitoring and alerts configured
- [ ] Error tracking (Sentry) active
- [ ] WhatsApp webhook verified and working
- [ ] Daraja callbacks tested in production
- [ ] Kill switch tested and working
- [ ] Daily spend caps verified
- [ ] Approval flow tested end-to-end
- [ ] Evidence verification tested with real payment
- [ ] Audit log integrity verified
- [ ] Load testing completed
- [ ] Security scan completed
- [ ] Documentation reviewed and updated
- [ ] Runbook created for common issues

## Support and Maintenance

### Regular Tasks

**Daily:**
- Monitor error rates in Sentry
- Check uptime alerts
- Review failed executions

**Weekly:**
- Review AI spending against cap
- Check backup integrity
- Update dependencies if needed

**Monthly:**
- Review audit logs for anomalies
- Rotate access keys and tokens
- Review and optimize database queries
- Check disk space usage

### Getting Help

- Check logs: `docker-compose logs -f`
- Review documentation in `/docs`
- Check GitHub issues
- Contact: support@yourdomain.com

## License

Proprietary - All rights reserved
