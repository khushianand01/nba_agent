from typing import Tuple
from src.agents.base_agent import BaseAgent
from src.models.input import LoanContext
from src.models.output import (
    ChatAnalyzerOutput,
    CallAnalyzerOutput,
    OCRAnalyzerOutput,
    FusionAgentOutput,
    AgentTelemetry
)
from src.services.base import BaseReasoningLLM

class FusionAgent(BaseAgent):
    def __init__(self, model_service: BaseReasoningLLM):
        super().__init__("FusionAgent")
        self.model_service = model_service

    def analyze(
        self,
        loan: LoanContext,
        chat: ChatAnalyzerOutput,
        call: CallAnalyzerOutput,
        ocr: OCRAnalyzerOutput
    ) -> Tuple[FusionAgentOutput, AgentTelemetry]:
        
        # Format the inputs for context injection
        prompt = f"""You are a collections intelligence fusion analyst.

Combine WhatsApp analytics, Call transcripts, OCR payment proofs, and loan metadata to reconstruct a timeline, detect contradictions, assess behavioral risk, identify fraud signals, and produce a unified risk profile.

LOAN CONTEXT:
- Loan ID: {loan.loan_id}
- Outstanding Dues: {loan.outstanding_amount}
- Days Past Due (DPD): {loan.dpd}
- Bucket: {loan.bucket}

WHATSAPP CHAT ANALYTICS:
- Claimed payment amount: {chat.claimed_amount}
- Claimed payment date: {chat.claimed_payment_date}
- Agreed PTP date: {chat.promise_to_pay_date}
- Channel mentioned: {chat.payment_channel}
- Customer tone: {chat.tone}
- Debt acknowledged: {chat.debt_acknowledged}
- Chat behavior signals: {chat.behavior_signals}
- Chat analyst note: {chat.analyst_note}
- Key statements made: {chat.key_statements}

CALL LOG ANALYTICS:
- Call date: {call.call_date}
- Call outcome/disposition: {call.disposition}
- Caller sentiment: {call.sentiment}
- Caller sentiment arc: {call.sentiment_arc}
- Verbal PTP amount: {call.verbal_ptp_amount}
- Verbal PTP date: {call.verbal_ptp_date}
- Commitment specificity: {call.commitment_specificity}
- Verbal contradiction with chat detected: {call.contradiction_with_chat}
- Call analyst note: {call.analyst_note}
- Call observations: {call.observations}

OCR RECEIPT ANALYTICS:
- Receipt verification status: {ocr.verification_status}
- Extracted amount: {ocr.amount}
- Reference number: {ocr.reference_number}
- Sender: {ocr.sender}
- Receiver: {ocr.receiver}
- Bank: {ocr.bank}
- OCR Confidence: {ocr.confidence}
- Tampering / fraud signals: {ocr.tampering_signals}

SPECIAL INSTRUCTION IF OCR IS ABSENT (verification_status = NO_PROOF):
- Set verification_status = "NO_PROOF"
- Weight behavioral evidence (like tone, chat & call consistency) heavily.
- Increase the overall risk level if the customer claims payment was made but refuses or fails to provide proof.

Format your output exactly as a JSON object matching this schema. Think step by step but return JSON only:
{{
  "timeline_summary": "Reconstruct a chronological timeline of interactions",
  "behavior_profile": "One of: Cooperative & Paying, Cooperative but Delayed, Evasive/Stalling, Actively Disputing, High Default Risk, Fraudulent Signals Detected",
  "verification_status": "Status of payment verification: VERIFIED, PARTIAL_MATCH, MISMATCH, NO_PROOF",
  "risk_level": "One of: LOW, MEDIUM, HIGH",
  "fraud_signals": ["List of any fraud or tampering signals detected"],
  "contradictions": ["List of direct contradictions between channels (e.g. Chat vs Call, OCR vs Context)"],
  "key_findings": ["List of most critical business takeaways"]
}}
"""
        return self.execute_with_validation(
            prompt=prompt,
            model_service=self.model_service,
            response_model=FusionAgentOutput
        )
