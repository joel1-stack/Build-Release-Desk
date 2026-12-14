"""
M-Pesa Daraja API client.
"""
import requests
import base64
from datetime import datetime
from django.conf import settings
from django.core.cache import cache


class MPesaClient:
    """Client for M-Pesa Daraja API."""
    
    def __init__(self, tenant):
        self.tenant = tenant
        self.environment = settings.MPESA_ENVIRONMENT
        
        if self.environment == 'sandbox':
            self.base_url = 'https://sandbox.safaricom.co.ke'
        else:
            self.base_url = 'https://api.safaricom.co.ke'
        
        self.consumer_key = settings.MPESA_CONSUMER_KEY
        self.consumer_secret = settings.MPESA_CONSUMER_SECRET
        self.shortcode = settings.MPESA_SHORTCODE
        self.passkey = settings.MPESA_PASSKEY
    
    def get_access_token(self):
        """Get OAuth access token (cached)."""
        cache_key = f'mpesa_token_{self.tenant.id}'
        token = cache.get(cache_key)
        
        if token:
            return token
        
        # Request new token
        url = f'{self.base_url}/oauth/v1/generate?grant_type=client_credentials'
        auth = (self.consumer_key, self.consumer_secret)
        
        response = requests.get(url, auth=auth)
        response.raise_for_status()
        
        data = response.json()
        token = data['access_token']
        expires_in = int(data.get('expires_in', 3600))
        
        # Cache for slightly less than expiry time
        cache.set(cache_key, token, expires_in - 60)
        
        return token
    
    def query_transaction_status(self, receipt_number):
        """
        Query transaction status from Daraja.
        This upgrades evidence from tier 3 to tier 4.
        """
        token = self.get_access_token()
        url = f'{self.base_url}/mpesa/transactionstatus/v1/query'
        
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        password = base64.b64encode(
            f'{self.shortcode}{self.passkey}{timestamp}'.encode()
        ).decode()
        
        payload = {
            'Initiator': 'testapi',  # TODO: Get from settings
            'SecurityCredential': password,
            'CommandID': 'TransactionStatusQuery',
            'TransactionID': receipt_number,
            'PartyA': self.shortcode,
            'IdentifierType': '4',  # Organization shortcode
            'ResultURL': settings.MPESA_RESULT_URL,
            'QueueTimeOutURL': settings.MPESA_TIMEOUT_URL,
            'Remarks': 'Transaction status query',
            'Occasion': ''
        }
        
        headers = {
            'Authorization': f'Bearer {token}',
            'Content-Type': 'application/json'
        }
        
        try:
            response = requests.post(url, json=payload, headers=headers, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            
            # Check response
            if data.get('ResponseCode') == '0':
                return {
                    'verified': True,
                    'response': data
                }
            else:
                return {
                    'verified': False,
                    'error': data.get('ResponseDescription', 'Unknown error')
                }
        
        except Exception as e:
            return {
                'verified': False,
                'error': str(e)
            }
