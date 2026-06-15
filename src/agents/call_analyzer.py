from typing import Tuple
from src.agents.base_agent import BaseAgent
from src.models.input import CallData
from src.models.output import CallAnalyzerOutput, AgentTelemetry
from src.services.base import BaseLLM

class CallAnalyzer(BaseAgent):
    def __init__(self, model_service: BaseLLM):
        super().__init__("CallAnalyzer")
        self.model_service = model_service

    def analyze(self, data: CallData) -> Tuple[CallAnalyzerOutput, AgentTelemetry]:
        prompt = f"""You are a debt recovery call analyst.

Analyze the call transcript and extracted data points. Extract caller sentiment, disposition, and key commitments.

CRITICAL INSTRUCTIONS:
- Fact-Extraction First: Extracting concrete payment details mentioned by the customer in the call has the HIGHEST PRIORITY.
- You MUST capture payment facts such as claimed amount, payment date, reference number (e.g., UPI transaction ID, bank reference number, transfer ID, receipt ref), and payment channel if mentioned.
- Do NOT ignore any payment reference numbers or transaction IDs mentioned in the transcript. They must be extracted exactly.
- Classify disposition and sentiment only after extracting all concrete facts.

Think step by step internally but output JSON only.

Input:

Transcript: {data.call_text}

Call date: {data.call_date}

Duration: {data.call_duration}

Agent ID: {data.call_agent}

PTP amount on call: {data.call_ptp_amount if data.call_ptp_amount is not None else ""}

Observations: {", ".join(data.call_signals)}

Format your output exactly as a JSON object matching this schema:
{{
  "call_date": "",
  "disposition": "",
  "sentiment": "",
  "sentiment_arc": "flat",
  "verbal_ptp_amount": "",
  "verbal_ptp_date": "",
  "commitment_specificity": "none",
  "contradiction_with_chat": false,
  "escalation_flag": false,
  "observations": [],
  "analyst_note": "",
  "claimed_amount": "",
  "payment_date": "",
  "reference_number": "",
  "payment_channel": ""
}}
"""
        return self.execute_with_validation(
            prompt=prompt,
            model_service=self.model_service,
            response_model=CallAnalyzerOutput
        )
