"""
Event processors for different sources.
"""
from apps.contacts.models import Contact
from apps.cases.models import Case
from apps.payments.models import Payment
from django.utils import timezone
from django.utils.dateparse import parse_datetime


class WhatsAppProcessor:
    """Process WhatsApp messages."""
    
    def process(self, event):
        """Process a WhatsApp message event."""
        data = event.raw_payload
        entry = data.get('entry', [{}])[0]
        changes = entry.get('changes', [{}])[0]
        value = changes.get('value', {})
        messages = value.get('messages', [])
        
        if not messages:
            return
        
        message = messages[0]
        from_number = message.get('from')
        message_type = message.get('type')
        message_text = ''
        
        if message_type == 'text':
            message_text = message.get('text', {}).get('body', '')
        
        # Find or create contact
        contact, _ = Contact.objects.get_or_create(
            tenant=event.tenant,
            whatsapp_phone=from_number,
            defaults={
                'name': f'Customer {from_number}',
                'phone': from_number,
                'contact_type': Contact.TYPE_CUSTOMER
            }
        )
        
        # Find or create case
        case, created = Case.objects.get_or_create(
            tenant=event.tenant,
            contact=contact,
            status__in=[Case.STATUS_OPEN, Case.STATUS_PENDING],
            defaults={
                'title': f'Enquiry from {contact.name}',
                'description': message_text[:500]
            }
        )
        
        # Link event to case
        event.case = case
        event.save(update_fields=['case'])
        
        # Update case activity
        case.last_activity_at = timezone.now()
        case.save(update_fields=['last_activity_at'])
        
        # Create AI task to understand and propose action
        from apps.ai.models import AITask
        from apps.ai.tasks import run_ai_task
        
        ai_task = AITask.objects.create(
            tenant=event.tenant,
            event=event,
            case=case,
            task_type=AITask.TASK_CLASSIFY,
            model_used='claude-3-5-haiku-20241022',
            input_data={
                'system': 'Classify the customer message and suggest an action.',
                'messages': [{
                    'role': 'user',
                    'content': f"Customer message: {message_text}\n\nClassify intent and suggest response."
                }]
            }
        )
        
        run_ai_task.delay(ai_task.id)


class MPesaProcessor:
    """Process M-Pesa payment callbacks."""
    
    def process(self, event):
        """Process an M-Pesa payment callback."""
        data = event.raw_payload
        
        # Extract payment details
        transaction_id = data.get('TransID') or data.get('MpesaReceiptNumber')
        amount = float(data.get('TransAmount', 0))
        phone = data.get('MSISDN') or data.get('PhoneNumber', '')
        payer_name = data.get('FirstName', '') + ' ' + data.get('MiddleName', '') + ' ' + data.get('LastName', '')
        payer_name = payer_name.strip()
        
        # Payment date
        trans_time = data.get('TransTime') or data.get('TransactionDate')
        if trans_time:
            # Parse M-Pesa datetime format (YYYYMMDDHHmmss)
            if len(trans_time) == 14:
                payment_date = timezone.datetime.strptime(trans_time, '%Y%m%d%H%M%S')
                payment_date = timezone.make_aware(payment_date)
            else:
                payment_date = timezone.now()
        else:
            payment_date = timezone.now()
        
        # Check if payment already exists
        if Payment.objects.filter(receipt_number=transaction_id).exists():
            return
        
        # Create payment record at tier 3 (callback received, unverified)
        payment = Payment.objects.create(
            tenant=event.tenant,
            event=event,
            receipt_number=transaction_id,
            amount=amount,
            currency='KES',
            payer_phone=phone,
            payer_name=payer_name,
            payment_method='mpesa',
            status=Payment.STATUS_PENDING_VERIFICATION,
            evidence_tier=Payment.TIER_3_CALLBACK,
            evidence_data={'callback': data},
            payment_date=payment_date
        )
        
        # Try to find matching contact
        if phone:
            contact = Contact.objects.filter(
                tenant=event.tenant,
                phone__icontains=phone[-9:]  # Last 9 digits
            ).first()
            
            if contact:
                payment.contact = contact
                payment.save(update_fields=['contact'])
        
        # Queue for verification (upgrade to tier 4)
        from apps.payments.tasks import verify_payment
        verify_payment.apply_async(args=[payment.id], countdown=30)  # Wait 30 seconds
        
        # Log audit
        from apps.audit.tasks import log_audit
        log_audit.delay(
            tenant_id=event.tenant_id,
            action='payment_received',
            data={
                'payment_id': payment.id,
                'receipt_number': transaction_id,
                'amount': float(amount),
                'phone': phone
            }
        )


class EmailProcessor:
    """Process email events."""
    
    def process(self, event):
        """Process an email event."""
        # TODO: Implement email processing
        pass
