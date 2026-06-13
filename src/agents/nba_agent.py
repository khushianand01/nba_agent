from typing import Tuple
from src.agents.base_agent import BaseAgent
from src.models.input import LoanContext
from src.models.output import (
    FusionAgentOutput,
    LeadStateAgentOutput,
    NBAAgentOutput,
    AgentTelemetry,
    NBAAction,
    NBAPriority
)
from src.services.base import BaseLLM

class NBAAgent(BaseAgent):
    def __init__(self, model_service: BaseLLM):
        super().__init__("NBAAgent")
        self.model_service = model_service

    def analyze(
        self,
        loan: LoanContext,
        fusion: FusionAgentOutput,
        lead_state: LeadStateAgentOutput
    ) -> Tuple[NBAAgentOutput, AgentTelemetry]:
        
        allowed_actions = [action.value for action in NBAAction]
        allowed_priorities = [prio.value for prio in NBAPriority]
        
        prompt = f"""You are a collections strategy engine.

Given the loan context, the consolidated intelligence profile, and the classified lead state, recommend the single optimal compliance-safe action.

LOAN CONTEXT:
- Loan ID: {loan.loan_id}
- Outstanding Dues: {loan.outstanding_amount}
- Days Past Due (DPD): {loan.dpd}
- Bucket: {loan.bucket}

INTELLIGENCE PROFILE:
- Behavior Profile: {fusion.behavior_profile.value}
- Verification Status: {fusion.verification_status}
- Risk Level: {fusion.risk_level.value}
- Contradictions: {fusion.contradictions}
- Key Findings: {fusion.key_findings}

CLASSIFIED LEAD STATE:
- State: {lead_state.state.value} (Confidence: {lead_state.confidence})

ALLOWED ACTIONS:
{", ".join(allowed_actions)}

ALLOWED PRIORITIES:
{", ".join(allowed_priorities)}

RULES:
- Action must be from the allowed actions list.
- Priority must be from the allowed priorities list.
- Stop collections (indicate account is resolved) if repayment is VERIFIED or status is STOP_COLLECTIONS.
- Escalate to FIELD_VISIT or AGENT_CALL if TAMPERED / HIGH_RISK_DEFAULT or contradictory stalling is detected.
- Request proof if payment claimed but no proof is uploaded (verification_status = NO_PROOF).

Format your output exactly as a JSON object matching this schema. Think step by step but return JSON only:
{{
  "action": "One of: {', '.join(allowed_actions)}",
  "priority": "One of: {', '.join(allowed_priorities)}",
  "confidence": 0.0,
  "reasoning": ["Point-by-point strategic reasoning justification"]
}}
"""
        return self.execute_with_validation(
            prompt=prompt,
            model_service=self.model_service,
            response_model=NBAAgentOutput
        )
