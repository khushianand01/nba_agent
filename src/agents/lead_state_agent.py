from typing import Tuple
from src.agents.base_agent import BaseAgent
from src.models.output import FusionAgentOutput, LeadStateAgentOutput, AgentTelemetry, LeadState
from src.services.base import BaseLLM

class LeadStateAgent(BaseAgent):
    def __init__(self, model_service: BaseLLM):
        super().__init__("LeadStateAgent")
        self.model_service = model_service

    def analyze(self, fusion: FusionAgentOutput, loan_id: str) -> Tuple[LeadStateAgentOutput, AgentTelemetry]:
        allowed_states = [state.value for state in LeadState]
        
        prompt = f"""You are a collections risk classification analyst.

Based on the verified customer profile and history below, classify the current customer status into exactly one of the allowed states:

{", ".join(allowed_states)}

VERIFIED CUSTOMER PROFILE:
- Loan ID: {loan_id}
- Timeline Summary: {fusion.timeline_summary}
- Behavior Profile: {fusion.behavior_profile.value}
- Payment Verification Status: {fusion.verification_status}
- Risk Level: {fusion.risk_level.value}
- Fraud Signals: {fusion.fraud_signals}
- Contradictions: {fusion.contradictions}
- Key Findings: {fusion.key_findings}

Format your output exactly as a JSON object matching this schema. State MUST come from the allowed list:
{{
  "state": "One of: {', '.join(allowed_states)}",
  "confidence": 0.0
}}
"""
        return self.execute_with_validation(
            prompt=prompt,
            model_service=self.model_service,
            response_model=LeadStateAgentOutput
        )
