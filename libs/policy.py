"""
Policy engine for deterministic action approval.
The AI proposes; this code decides.
"""
from apps.actions.models import ProposedAction
from apps.payments.models import Payment


class PolicyEngine:
    """
    Deterministic policy engine for action approval.
    Never relies on AI judgment for critical decisions.
    """
    
    def evaluate(self, proposed_action: ProposedAction) -> dict:
        """
        Evaluate whether an action should be allowed.
        Returns policy decision with reasoning.
        """
        policy_result = {
            'allowed': False,
            'reason': '',
            'checks': []
        }
        
        # Check 1: Kill switch
        from django.conf import settings
        if not settings.AGENTS_ENABLED:
            policy_result['reason'] = 'Kill switch active'
            return policy_result
        
        # Check 2: Risk level and approval requirements
        if proposed_action.risk_level == ProposedAction.RISK_LOW:
            # Low risk: auto-approve
            policy_result['allowed'] = True
            policy_result['reason'] = 'Low risk action'
            return policy_result
        
        if proposed_action.risk_level == ProposedAction.RISK_MEDIUM:
            # Medium risk: requires approval
            if proposed_action.status not in [
                ProposedAction.STATUS_APPROVED,
                ProposedAction.STATUS_AUTO_APPROVED
            ]:
                policy_result['reason'] = 'Approval required'
                return policy_result
        
        if proposed_action.risk_level == ProposedAction.RISK_HIGH:
            # High risk: requires approval AND verified payment
            if proposed_action.status not in [
                ProposedAction.STATUS_APPROVED,
                ProposedAction.STATUS_AUTO_APPROVED
            ]:
                policy_result['reason'] = 'Approval required'
                return policy_result
            
            # Check payment if required
            if proposed_action.required_payment:
                if not proposed_action.required_payment.can_release_goods():
                    policy_result['reason'] = 'Payment not verified (insufficient evidence tier)'
                    policy_result['checks'].append({
                        'check': 'payment_verification',
                        'passed': False,
                        'tier': proposed_action.required_payment.evidence_tier,
                        'status': proposed_action.required_payment.status
                    })
                    return policy_result
                
                policy_result['checks'].append({
                    'check': 'payment_verification',
                    'passed': True,
                    'tier': proposed_action.required_payment.evidence_tier
                })
        
        # Check 3: Approval expiry
        if proposed_action.approval_expires_at:
            from django.utils import timezone
            if timezone.now() > proposed_action.approval_expires_at:
                policy_result['reason'] = 'Approval expired'
                return policy_result
        
        # Check 4: Payload digest (tamper detection)
        if proposed_action.generate_digest() != proposed_action.action_digest:
            policy_result['reason'] = 'Action payload tampered'
            return policy_result
        
        # All checks passed
        policy_result['allowed'] = True
        policy_result['reason'] = 'All policy checks passed'
        return policy_result


# Singleton instance
policy_engine = PolicyEngine()
