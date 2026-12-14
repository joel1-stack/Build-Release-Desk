import hashlib, json, uuid
from datetime import timedelta
from django.conf import settings
from django.db import models
from django.utils import timezone


def digest(payload):
    return hashlib.sha256(json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()


def in_24h():
    return timezone.now() + timedelta(hours=24)


class Workspace(models.Model):
    name = models.CharField(max_length=120)
    webhook_token = models.UUIDField(default=uuid.uuid4, unique=True)  # secret in the Daraja callback URL
    created = models.DateTimeField(auto_now_add=True)


class Membership(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="memberships")
    workspace = models.ForeignKey(Workspace, on_delete=models.CASCADE, related_name="members")
    role = models.CharField(max_length=20, default="owner")


class Scoped(models.Model):
    workspace = models.ForeignKey(Workspace, on_delete=models.CASCADE)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        abstract = True
        ordering = ["-id"]


class Contact(Scoped):
    name = models.CharField(max_length=160)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=40, blank=True)
    company = models.CharField(max_length=160, blank=True)


class Case(Scoped):
    contact = models.ForeignKey(Contact, null=True, blank=True, on_delete=models.SET_NULL)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20, default="open")  # open, in_progress, waiting, closed
    priority = models.CharField(max_length=10, default="normal")


class Event(Scoped):
    source = models.CharField(max_length=30)  # whatsapp, email, daraja, manual
    event_type = models.CharField(max_length=60, blank=True)
    external_id = models.CharField(max_length=120, null=True, blank=True)
    payload = models.JSONField(default=dict)
    status = models.CharField(max_length=20, default="stored")  # stored, processing, processed, failed
    case = models.ForeignKey(Case, null=True, blank=True, on_delete=models.SET_NULL)

    class Meta(Scoped.Meta):
        unique_together = [("workspace", "external_id")]  # deduplication


class Payment(Scoped):
    reference = models.CharField(max_length=60)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, default="KES")
    status = models.CharField(max_length=24, default="observed")  # observed, pending_verification, confirmed, rejected, reversed
    evidence_tier = models.PositiveSmallIntegerField(default=1)  # 1 claim ... 3 callback, 4 provider query, 5 reconciled
    evidence = models.JSONField(default=dict)

    class Meta(Scoped.Meta):
        unique_together = [("workspace", "reference")]  # idempotency


class ProposedAction(Scoped):
    case = models.ForeignKey(Case, null=True, blank=True, on_delete=models.SET_NULL)
    action_type = models.CharField(max_length=60)  # e.g. send_message, release_goods, refund
    risk = models.CharField(max_length=10, default="medium")  # low, medium, high
    payload = models.JSONField(default=dict)
    payload_digest = models.CharField(max_length=64, editable=False)
    status = models.CharField(max_length=20, default="pending")  # pending, approved, rejected, cancelled, expired, executed, failed
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    approved_digest = models.CharField(max_length=64, blank=True)
    expires_at = models.DateTimeField(default=in_24h)
    reason = models.CharField(max_length=300, blank=True)

    def save(self, *a, **k):
        self.payload_digest = digest(self.payload)
        super().save(*a, **k)


class AuditLog(Scoped):
    actor = models.CharField(max_length=120)
    verb = models.CharField(max_length=60)
    resource = models.CharField(max_length=40)
    resource_id = models.CharField(max_length=40, blank=True)
    detail = models.JSONField(default=dict)
    prev_hash = models.CharField(max_length=64, blank=True)
    hash = models.CharField(max_length=64)


def audit(ws, actor, verb, obj, detail=None):
    prev = AuditLog.objects.filter(workspace=ws).order_by("-id").first()
    detail = detail or {}
    rid = str(getattr(obj, "pk", "") or "")
    ph = prev.hash if prev else ""
    h = hashlib.sha256(f"{ph}|{ws.pk}|{actor}|{verb}|{type(obj).__name__}|{rid}|{json.dumps(detail, sort_keys=True, default=str)}".encode()).hexdigest()
    return AuditLog.objects.create(workspace=ws, actor=str(actor), verb=verb, resource=type(obj).__name__.lower(),
                                   resource_id=rid, detail=detail, prev_hash=ph, hash=h)
