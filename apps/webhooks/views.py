"""
Webhook receivers for WhatsApp and M-Pesa.
"""
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.conf import settings
import hashlib
import hmac
import json


@method_decorator(csrf_exempt, name='dispatch')
class WhatsAppWebhookView(APIView):
    """
    WhatsApp Cloud API webhook receiver.
    Handles verification and message events.
    """
    authentication_classes = []
    permission_classes = []
    
    def get(self, request):
        """Handle webhook verification."""
        mode = request.GET.get('hub.mode')
        token = request.GET.get('hub.verify_token')
        challenge = request.GET.get('hub.challenge')
        
        if mode == 'subscribe' and token == settings.WHATSAPP_VERIFY_TOKEN:
            return Response(int(challenge))
        
        return Response({'error': 'Verification failed'}, status=status.HTTP_403_FORBIDDEN)
    
    def post(self, request):
        """Handle incoming WhatsApp events."""
        # Verify signature
        signature = request.headers.get('X-Hub-Signature-256', '')
        
        if not self.verify_signature(request.body, signature):
            return Response({'error': 'Invalid signature'}, status=status.HTTP_403_FORBIDDEN)
        
        # Store raw event
        from apps.events.models import Event
        from apps.tenants.models import Tenant
        from apps.events.tasks import process_event
        
        # TODO: Determine tenant from phone number ID
        # For now, using first active tenant (single-tenant mode)
        tenant = Tenant.objects.filter(is_active=True).first()
        
        if not tenant:
            return Response({'error': 'No active tenant'}, status=status.HTTP_404_NOT_FOUND)
        
        # Extract message ID as external ID
        data = request.data
        entry = data.get('entry', [{}])[0]
        changes = entry.get('changes', [{}])[0]
        value = changes.get('value', {})
        messages = value.get('messages', [])
        
        if messages:
            message = messages[0]
            external_id = message.get('id')
            
            # Check for duplicate
            if Event.objects.filter(
                tenant=tenant,
                external_id=external_id,
                source=Event.SOURCE_WHATSAPP
            ).exists():
                return Response({'status': 'duplicate'})
            
            # Store event
            event = Event.objects.create(
                tenant=tenant,
                external_id=external_id,
                source=Event.SOURCE_WHATSAPP,
                event_type='message',
                raw_payload=data
            )
            
            # Queue for processing
            process_event.delay(event.id)
        
        return Response({'status': 'received'})
    
    def verify_signature(self, payload, signature):
        """Verify Meta webhook signature."""
        if not signature:
            return False
        
        # Extract signature value
        signature = signature.replace('sha256=', '')
        
        # Calculate expected signature
        secret = settings.WHATSAPP_APP_SECRET.encode()
        expected = hmac.new(secret, payload, hashlib.sha256).hexdigest()
        
        return hmac.compare_digest(signature, expected)


@method_decorator(csrf_exempt, name='dispatch')
class DarajaWebhookView(APIView):
    """
    M-Pesa Daraja callback receiver.
    Handles C2B payment notifications.
    """
    authentication_classes = []
    permission_classes = []
    
    def post(self, request):
        """Handle M-Pesa callback."""
        # Daraja callbacks are NOT cryptographically signed
        # Security layers:
        # 1. Long secret token in URL
        # 2. IP allowlisting (should be done at firewall/Caddy)
        # 3. Payload validation
        # 4. Amount/reference matching
        # 5. Provider status query for verification
        
        from apps.events.models import Event
        from apps.tenants.models import Tenant
        from apps.events.tasks import process_event
        
        # TODO: Determine tenant from shortcode
        # For now, using first active tenant (single-tenant mode)
        tenant = Tenant.objects.filter(is_active=True).first()
        
        if not tenant:
            return Response({'ResultCode': 1, 'ResultDesc': 'No active tenant'})
        
        # Extract transaction reference
        data = request.data
        transaction_id = data.get('TransID') or data.get('TransactionID') or data.get('MpesaReceiptNumber')
        
        if not transaction_id:
            return Response({'ResultCode': 1, 'ResultDesc': 'Missing transaction ID'})
        
        # Check for duplicate
        if Event.objects.filter(
            tenant=tenant,
            external_id=transaction_id,
            source=Event.SOURCE_MPESA
        ).exists():
            return Response({'ResultCode': 0, 'ResultDesc': 'Duplicate'})
        
        # Store event
        event = Event.objects.create(
            tenant=tenant,
            external_id=transaction_id,
            source=Event.SOURCE_MPESA,
            event_type='payment_callback',
            raw_payload=data
        )
        
        # Queue for processing
        process_event.delay(event.id)
        
        # Return success to Daraja
        return Response({
            'ResultCode': 0,
            'ResultDesc': 'Accepted'
        })
