"""
Evidence verification utilities.
"""
from apps.payments.models import Payment
from typing import Dict, Any


class EvidenceVerifier:
    """
    Evidence verification logic.
    Determines evidence tier and verification status.
    """
    
    @staticmethod
    def assess_payment_evidence(payment: Payment) -> Dict[str, Any]:
        """
        Assess payment evidence and determine tier.
        Returns assessment with recommendations.
        """
        assessment = {
            'current_tier': payment.evidence_tier,
            'tier_name': payment.get_evidence_tier_display(),
            'can_release': payment.can_release_goods(),
            'recommendations': []
        }
        
        # Tier-specific recommendations
        if payment.evidence_tier == Payment.TIER_1_SCREENSHOT:
            assessment['recommendations'].append(
                'Customer screenshot is not verified. Request forwarded SMS or await callback.'
            )
        elif payment.evidence_tier == Payment.TIER_2_FORWARDED_SMS:
            assessment['recommendations'].append(
                'Forwarded message is unverified. Await Daraja callback for confirmation.'
            )
        elif payment.evidence_tier == Payment.TIER_3_CALLBACK:
            assessment['recommendations'].append(
                'Callback received but unsigned. Query provider status to upgrade to tier 4.'
            )
            if not payment.verified_at:
                assessment['recommendations'].append(
                    'Verification query pending. This will upgrade evidence to tier 4.'
                )
        elif payment.evidence_tier == Payment.TIER_4_PROVIDER_QUERY:
            assessment['can_release_note'] = 'Evidence tier 4 is sufficient for most releases.'
            if payment.amount > 100000:  # Large amount
                assessment['recommendations'].append(
                    'Large amount detected. Consider reconciling against statement (tier 5) for high-value releases.'
                )
        elif payment.evidence_tier == Payment.TIER_5_RECONCILED:
            assessment['can_release_note'] = 'Highest evidence tier. Payment fully reconciled.'
        
        return assessment
    
    @staticmethod
    def compare_payment_amounts(claimed: float, actual: float, tolerance: float = 0.01) -> bool:
        """
        Compare payment amounts with tolerance for rounding.
        """
        return abs(claimed - actual) <= tolerance
    
    @staticmethod
    def match_payment_reference(reference: str, order_ref: str) -> bool:
        """
        Match payment reference against order reference.
        """
        # Normalize references
        ref1 = reference.upper().replace(' ', '').replace('-', '')
        ref2 = order_ref.upper().replace(' ', '').replace('-', '')
        
        return ref1 == ref2 or ref1 in ref2 or ref2 in ref1


# Singleton instance
evidence_verifier = EvidenceVerifier()
