"""
Security utilities for Release Desk.
"""
import hashlib
import hmac
from typing import Optional


def verify_webhook_signature(payload: bytes, signature: str, secret: str, algorithm: str = 'sha256') -> bool:
    """
    Verify webhook signature using HMAC.
    Used for WhatsApp and other signed webhooks.
    """
    if not signature or not secret:
        return False
    
    # Remove algorithm prefix if present
    if '=' in signature:
        signature = signature.split('=', 1)[1]
    
    # Calculate expected signature
    expected = hmac.new(
        secret.encode(),
        payload,
        getattr(hashlib, algorithm)
    ).hexdigest()
    
    # Constant-time comparison
    return hmac.compare_digest(signature, expected)


def generate_idempotency_key(tenant_id: int, source: str, external_id: str) -> str:
    """
    Generate idempotency key for event deduplication.
    """
    data = f"{tenant_id}:{source}:{external_id}"
    return hashlib.sha256(data.encode()).hexdigest()


def sanitize_phone_number(phone: str) -> str:
    """
    Sanitize phone number for comparison.
    Removes spaces, dashes, and country codes.
    """
    # Remove common separators
    phone = phone.replace(' ', '').replace('-', '').replace('(', '').replace(')', '')
    
    # Remove Kenya country code
    if phone.startswith('+254'):
        phone = phone[4:]
    elif phone.startswith('254'):
        phone = phone[3:]
    elif phone.startswith('0'):
        phone = phone[1:]
    
    return phone


def mask_sensitive_data(data: str, visible_chars: int = 4) -> str:
    """
    Mask sensitive data for logging.
    Shows only last N characters.
    """
    if not data or len(data) <= visible_chars:
        return '*' * len(data)
    
    return '*' * (len(data) - visible_chars) + data[-visible_chars:]
