from django.urls import include, path
from rest_framework.routers import DefaultRouter
from . import api

r = DefaultRouter()
r.register("contacts", api.ContactV, "contact")
r.register("cases", api.CaseV, "case")
r.register("events", api.EventV, "event")
r.register("actions", api.ActionV, "action")
r.register("approvals", api.ApprovalV, "approval")
r.register("payments", api.PaymentV, "payment")
r.register("audit-logs", api.AuditV, "auditlog")

urlpatterns = [
    path("auth/register/", api.register),
    path("auth/login/", api.login),
    path("auth/logout/", api.logout),
    path("auth/me/", api.me),
    path("dashboard/overview/", api.overview),
    path("webhooks/daraja/<uuid:token>/", api.daraja_webhook),
    path("", include(r.urls)),
]
