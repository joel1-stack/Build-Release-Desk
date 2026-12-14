from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from django.db import transaction
from django.utils import timezone
from rest_framework import mixins, serializers, status, viewsets
from rest_framework.authtoken.models import Token
from rest_framework.decorators import action, api_view, authentication_classes, permission_classes
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .models import (AuditLog, Case, Contact, Event, Membership, Payment, ProposedAction, Workspace, audit)

User = get_user_model()


def ws_of(request):
    m = request.user.memberships.select_related("workspace").first()
    if not m:
        raise PermissionDenied("No workspace for this user.")
    return m.workspace


# ---------- serializers ----------
def make(model_, ro=(), fields="__all__"):
    class S(serializers.ModelSerializer):
        class Meta:
            model = model_
            exclude = ["workspace"] if fields == "__all__" else None
            read_only_fields = list(ro) + ["created"]
    return S


ContactS = make(Contact)
CaseS = make(Case)
EventS = make(Event, ro=["status"])
PaymentS = make(Payment, ro=["status", "evidence_tier", "evidence"])
ActionS = make(ProposedAction, ro=["status", "payload_digest", "requested_by", "approved_by", "approved_digest", "reason"])
AuditS = make(AuditLog)


# ---------- base ----------
class Scoped(viewsets.ModelViewSet):
    model = None
    serializer_class = None

    def get_queryset(self):
        qs = self.model.objects.filter(workspace=ws_of(self.request))
        st = self.request.query_params.get("status")
        return qs.filter(status=st) if st and hasattr(self.model, "status") else qs

    def perform_create(self, s):
        obj = s.save(workspace=ws_of(self.request), **self.create_extra())
        audit(obj.workspace, self.request.user, "created", obj)

    def create_extra(self):
        return {}

    def perform_update(self, s):
        obj = s.save()
        audit(obj.workspace, self.request.user, "updated", obj)


class ContactV(Scoped):
    model, serializer_class = Contact, ContactS


class CaseV(Scoped):
    model, serializer_class = Case, CaseS

    @action(detail=True, methods=["post"])
    def close(self, request, pk=None):
        c = self.get_object(); c.status = "closed"; c.save()
        audit(c.workspace, request.user, "closed", c)
        return Response(CaseS(c).data)

    @action(detail=True, methods=["post"])
    def reopen(self, request, pk=None):
        c = self.get_object(); c.status = "open"; c.save()
        audit(c.workspace, request.user, "reopened", c)
        return Response(CaseS(c).data)


class EventV(Scoped):
    model, serializer_class = Event, EventS
    http_method_names = ["get", "post", "head", "options"]

    def create_extra(self):
        return {"source": "manual"} if not self.request.data.get("source") else {}


class PaymentV(Scoped):
    model, serializer_class = Payment, PaymentS
    http_method_names = ["get", "post", "head", "options"]

    def create_extra(self):
        return {"status": "observed", "evidence_tier": 1}  # a typed entry is only a claim

    @action(detail=True, methods=["post"])
    def verify(self, request, pk=None):
        p = self.get_object()
        if p.status == "observed":
            p.status = "pending_verification"; p.save()
            audit(p.workspace, request.user, "verification_requested", p)
        # Wire the Daraja status query / reconciliation into confirm_payment() below.
        return Response(PaymentS(p).data, status=status.HTTP_202_ACCEPTED)

    @action(detail=True, methods=["get"])
    def evidence(self, request, pk=None):
        p = self.get_object()
        return Response({"tier": p.evidence_tier, "status": p.status, "evidence": p.evidence})


def confirm_payment(payment, tier, evidence):
    """ONLY server-side verification code calls this (provider query / reconciled statement). Never an endpoint."""
    if tier < 4:
        raise ValueError("Confirmation needs tier 4 or 5 evidence.")
    payment.status, payment.evidence_tier, payment.evidence = "confirmed", tier, evidence
    payment.save()
    audit(payment.workspace, "system", "payment_confirmed", payment, {"tier": tier})


class ActionV(Scoped):
    model, serializer_class = ProposedAction, ActionS
    http_method_names = ["get", "post", "patch", "head", "options"]

    def create_extra(self):
        return {"requested_by": self.request.user}

    def perform_update(self, s):
        old = s.instance.payload_digest
        obj = s.save()
        if obj.payload_digest != old and obj.status == "approved":  # payload changed: approval is void
            obj.status, obj.approved_digest, obj.approved_by = "pending", "", None
            obj.save()
            audit(obj.workspace, self.request.user, "approval_voided", obj)
        else:
            audit(obj.workspace, self.request.user, "updated", obj)

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        a = self.get_object()
        if a.status != "pending":
            raise ValidationError("Only pending actions can be approved.")
        if a.expires_at < timezone.now():
            a.status = "expired"; a.save()
            raise ValidationError("This approval request has expired.")
        a.status, a.approved_by, a.approved_digest = "approved", request.user, a.payload_digest
        a.save()
        audit(a.workspace, request.user, "approved", a, {"digest": a.payload_digest})
        return Response(ActionS(a).data)

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        a = self.get_object()
        reason = (request.data.get("reason") or "").strip()
        if not reason:
            raise ValidationError("A rejection reason is required.")
        a.status, a.reason = "rejected", reason[:300]; a.save()
        audit(a.workspace, request.user, "rejected", a, {"reason": reason})
        return Response(ActionS(a).data)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        a = self.get_object(); a.status = "cancelled"; a.save()
        audit(a.workspace, request.user, "cancelled", a)
        return Response(ActionS(a).data)

    @action(detail=True, methods=["post"])
    @transaction.atomic
    def execute(self, request, pk=None):
        a = ProposedAction.objects.select_for_update().get(pk=self.get_object().pk)
        if a.status != "approved" or a.approved_digest != a.payload_digest:
            raise ValidationError("No valid approval for the current action.")
        if a.expires_at < timezone.now():
            raise ValidationError("Approval expired. Request a fresh approval.")
        if a.risk == "high":
            pay = Payment.objects.filter(workspace=a.workspace, pk=a.payload.get("payment_id"), status="confirmed").first()
            if not pay:
                raise ValidationError("High-risk release needs a confirmed payment (tier 4 or 5 evidence).")
        # TODO: perform the real effect here (send WhatsApp message, release goods...) via an integration service.
        a.status = "executed"; a.save()
        audit(a.workspace, request.user, "executed", a, {"digest": a.payload_digest})
        return Response(ActionS(a).data)


class ApprovalV(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = ActionS

    def get_queryset(self):
        return ProposedAction.objects.filter(workspace=ws_of(self.request), status="pending", expires_at__gt=timezone.now())


class AuditV(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = AuditS

    def get_queryset(self):
        return AuditLog.objects.filter(workspace=ws_of(self.request))


# ---------- auth, dashboard, webhook ----------
def user_payload(u):
    m = u.memberships.select_related("workspace").first()
    return {"id": u.pk, "email": u.email, "name": u.first_name, "workspace": {"id": m.workspace_id, "name": m.workspace.name} if m else None}


@api_view(["POST"])
@permission_classes([AllowAny])
def register(request):
    d = request.data
    email, pw, name = (d.get("email") or "").strip().lower(), d.get("password") or "", d.get("name") or ""
    if not email or len(pw) < 8:
        raise ValidationError("Enter an email and a password of at least 8 characters.")
    if User.objects.filter(username=email).exists():
        raise ValidationError("An account with this email already exists.")
    with transaction.atomic():
        u = User.objects.create_user(username=email, email=email, password=pw, first_name=name)
        w = Workspace.objects.create(name=d.get("workspace") or f"{name or email}'s workspace")
        Membership.objects.create(user=u, workspace=w)
    return Response({"token": Token.objects.get_or_create(user=u)[0].key, "user": user_payload(u)}, status=201)


@api_view(["POST"])
@permission_classes([AllowAny])
def login(request):
    u = authenticate(username=(request.data.get("email") or "").strip().lower(), password=request.data.get("password") or "")
    if not u:
        raise ValidationError("Email or password is incorrect.")
    return Response({"token": Token.objects.get_or_create(user=u)[0].key, "user": user_payload(u)})


@api_view(["POST"])
def logout(request):
    Token.objects.filter(user=request.user).delete()
    return Response(status=204)


@api_view(["GET"])
def me(request):
    return Response(user_payload(request.user))


@api_view(["GET"])
def overview(request):
    w = ws_of(request)
    now = timezone.now()
    return Response({
        "open_cases": Case.objects.filter(workspace=w).exclude(status="closed").count(),
        "pending_approvals": ProposedAction.objects.filter(workspace=w, status="pending", expires_at__gt=now).count(),
        "ready_to_execute": ProposedAction.objects.filter(workspace=w, status="approved").count(),
        "payments_to_verify": Payment.objects.filter(workspace=w, status__in=["observed", "pending_verification"]).count(),
        "confirmed_payments": Payment.objects.filter(workspace=w, status="confirmed").count(),
        "events_today": Event.objects.filter(workspace=w, created__date=now.date()).count(),
    })


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def daraja_webhook(request, token):
    """Unsigned by Safaricom: the secret token in the URL identifies the workspace. Stores an OBSERVATION only."""
    w = Workspace.objects.filter(webhook_token=token).first()
    if not w:
        return Response(status=404)
    b = request.data if isinstance(request.data, dict) else {}
    cb = (b.get("Body") or {}).get("stkCallback")
    if cb:
        items = {i.get("Name"): i.get("Value") for i in (cb.get("CallbackMetadata") or {}).get("Item", [])}
        ref, amt = items.get("MpesaReceiptNumber"), items.get("Amount")
    else:
        ref, amt = b.get("TransID"), b.get("TransAmount")
    if ref:
        ev, created = Event.objects.get_or_create(workspace=w, external_id=ref,
                                                  defaults={"source": "daraja", "event_type": "payment_callback", "payload": b})
    else:
        ev, created = Event.objects.create(workspace=w, source="daraja", event_type="payment_callback", payload=b), True
    if ref and amt and created:
        Payment.objects.get_or_create(workspace=w, reference=ref, defaults={"amount": amt, "status": "observed", "evidence_tier": 3, "evidence": {"event": ev.pk}})
        audit(w, "daraja", "payment_observed", ev, {"reference": ref})
    return Response({"ResultCode": 0, "ResultDesc": "Accepted"})
