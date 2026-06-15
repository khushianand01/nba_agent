from typing import Tuple
from src.agents.base_agent import BaseAgent
from src.models.input import WhatsAppData
from src.models.output import ChatAnalyzerOutput, AgentTelemetry
from src.services.base import BaseLLM

class ChatAnalyzer(BaseAgent):
    def __init__(self, model_service: BaseLLM):
        super().__init__("ChatAnalyzer")
        self.model_service = model_service

    def analyze(self, data: WhatsAppData) -> Tuple[ChatAnalyzerOutput, AgentTelemetry]:
        prompt = f"""You are a debt recovery chat analyst.

Analyze the WhatsApp conversation and extract the relevant collections details.

CRITICAL INSTRUCTIONS:
- Fact-Extraction First: Extracting concrete payment details mentioned by the customer in the chat has the HIGHEST PRIORITY.
- You MUST capture payment facts such as claimed amount, claimed payment date, reference number (e.g., UTR number, UPI transaction ID, bank reference number, transfer ID), and payment channel if mentioned.
- Do NOT ignore any payment reference numbers or transaction IDs mentioned in the chat. They must be extracted exactly.
- Classify behavior signals, tone, and credibility only after extracting all concrete facts.

Think step by step internally but output JSON only.

Input:

Conversation: {data.wa_text}

Outstanding due: {data.wa_due if data.wa_due is not None else ""}

PTP date: {data.wa_ptp_date if data.wa_ptp_date else ""}

Tone: {data.wa_tone if data.wa_tone else ""}

Channel mentioned: {data.wa_channel if data.wa_channel else ""}

Signals: {", ".join(data.wa_signals)}

Format your output exactly as a JSON object matching this schema:
{{
  "claimed_amount": "",
  "claimed_payment_date": "",
  "promise_to_pay_date": null,
  "payment_channel": "",
  "tone": "",
  "debt_acknowledged": false,
  "behavior_signals": [],
  "credibility_score": 0.0,
  "analyst_note": "",
  "key_statements": [],
  "reference_number": ""
}}
"""
        return self.execute_with_validation(
            prompt=prompt,
            model_service=self.model_service,
            response_model=ChatAnalyzerOutput
        )
