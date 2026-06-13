from typing import Tuple
from src.agents.base_agent import BaseAgent
from src.models.input import LoanContext
from src.models.output import (
    FusionAgentOutput,
    LeadStateAgentOutput,
    NBAAgentOutput,
    SummaryAgentOutput,
    AgentTelemetry
)
from src.services.base import BaseLLM

class SummaryAgent(BaseAgent):
    def __init__(self, model_service: BaseLLM):
        super().__init__("SummaryAgent")
        self.model_service = model_service

    def analyze_brief(
        self,
        loan: LoanContext,
        fusion: FusionAgentOutput,
        lead_state: LeadStateAgentOutput,
        nba: NBAAgentOutput
    ) -> Tuple[SummaryAgentOutput, AgentTelemetry]:
        
        prompt = f"""You are a collections operations writer.

Synthesize the final collections analysis and recommendations into a highly concise, professional, business-friendly collections brief.

LOAN DETAILS:
- Loan ID: {loan.loan_id}
- DPD: {loan.dpd}
- Outstanding Amount: {loan.outstanding_amount}

INTELLIGENCE DETAILS:
- Behavior Profile: {fusion.behavior_profile.value}
- Payment Verification: {fusion.verification_status}
- Contradictions: {fusion.contradictions}
- Risk Level: {fusion.risk_level.value}
- Classified State: {lead_state.state.value}

NEXT BEST ACTION RECOMMENDATION:
- Action: {nba.action.value}
- Priority: {nba.priority.value}
- Strategy Reasoning: {nba.reasoning}

INSTRUCTIONS:
- Generate a unified collections brief containing exactly these 6 headers (use numbered markdown list or bold headers):
  1. Timeline
  2. Customer Behavior Profile
  3. Payment Verification
  4. Risk Signals
  5. Recommended Action
  6. Expected Outcome
- Format the brief in clean Markdown.
- Output a single JSON object. The complete 6-section Markdown brief text MUST be the value of the "summary_text" key.
- Do NOT output any markdown headers, explanations, or text outside of the JSON block.
- Schema:
{{
  "summary_text": "Insert the complete 6-section brief here, using standard escape sequences like \\n for newlines."
}}
"""
        return self.execute_with_validation(
            prompt=prompt,
            model_service=self.model_service,
            response_model=SummaryAgentOutput
        )
