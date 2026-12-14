from django.urls import path
from . import views

urlpatterns = [
    path('whatsapp/', views.WhatsAppWebhookView.as_view(), name='whatsapp-webhook'),
    path('daraja/callback/', views.DarajaWebhookView.as_view(), name='daraja-callback'),
]
