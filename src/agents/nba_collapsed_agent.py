from typing import Tuple
from src.agents.base_agent import BaseAgent
from src.models.input import LoanContext
from src.models.output import (
    ChatAnalyzerOutput,
    CallAnalyzerOutput,
    OCRAnalyzerOutput,
    NBAFullOutput,
    NBAAction,
    NBAPriority,
    BehaviorProfile,
    LeadState,
    AgentTelemetry,
)
from src.services.base import BaseLLM


class NBACollapsedAgent(BaseAgent):
    """
    Collapsed agent: Fusion + Lead State + NBA + Summary in a single LLM call.
    Uses full chain-of-thought reasoning across all three channels before
    committing to a decision and producing a precise one-sentence summary.
    Eliminates 3 sequential round-trips compared to the original pipeline.
    """

    def __init__(self, model_service: BaseLLM):
        super().__init__("NBACollapsedAgent")
        self.model_service = model_service

    def analyze(
        self,
        loan: LoanContext,
        chat: ChatAnalyzerOutput,
        call: CallAnalyzerOutput,
        ocr: OCRAnalyzerOutput,
    ) -> Tuple[NBAFullOutput, AgentTelemetry]:

        allowed_actions   = [a.value for a in NBAAction]
        allowed_priorities = [p.value for p in NBAPriority]
        allowed_states    = [s.value for s in LeadState]
        allowed_behaviors = [b.value for b in BehaviorProfile]

        prompt = f"""You are a senior collections intelligence analyst. Your job is to cross-validate all available evidence channels and make a single, confident recovery decision.

Think step by step through the following reasoning process before outputting your JSON:

STEP 1 — UNDERSTAND THE LOAN CONTEXT
- Loan ID: {loan.loan_id}
- Outstanding Amount: {loan.outstanding_amount}
- Days Past Due (DPD): {loan.dpd}
- Bucket: {loan.bucket}

STEP 2 — REVIEW EACH CHANNEL INDEPENDENTLY

[WhatsApp Channel]
- Claimed payment amount: {chat.claimed_amount or "Not stated"}
- Claimed payment date: {chat.claimed_payment_date or "Not stated"}
- Promise to pay date: {chat.promise_to_pay_date or "None"}
- Payment channel mentioned: {chat.payment_channel or "Not stated"}
- Customer tone: {chat.tone or "Unknown"}
- Debt acknowledged: {chat.debt_acknowledged}
- Behavior signals: {chat.behavior_signals}
- Credibility score: {chat.credibility_score}
- Analyst note: {chat.analyst_note or "None"}
- Key statements: {chat.key_statements}
- Reference number: {chat.reference_number or "Not stated"}

[Call Transcript Channel]
- Call date: {call.call_date or "Unknown"}
- Disposition: {call.disposition or "Unknown"}
- Customer sentiment: {call.sentiment or "Unknown"}
- Sentiment arc: {call.sentiment_arc}
- Verbal PTP amount: {call.verbal_ptp_amount or "Not stated"}
- Verbal PTP date: {call.verbal_ptp_date or "Not stated"}
- Commitment specificity: {call.commitment_specificity}
- Contradiction with WhatsApp chat: {call.contradiction_with_chat}
- Escalation flagged: {call.escalation_flag}
- Observations: {call.observations}
- Analyst note: {call.analyst_note or "None"}
- Claimed payment amount: {call.claimed_amount or "Not stated"}
- Claimed payment date: {call.payment_date or "Not stated"}
- Reference number: {call.reference_number or "Not stated"}
- Payment channel: {call.payment_channel or "Not stated"}

[OCR / Receipt Channel]
- Verification status: {ocr.verification_status.value}
- Extracted amount: {ocr.amount or "Not extracted"}
- Transaction date: {ocr.transaction_date or "Not extracted"}
- Reference number: {ocr.reference_number or "Not extracted"}
- Sender: {ocr.sender or "Not extracted"}
- Receiver: {ocr.receiver or "Not extracted"}
- Bank: {ocr.bank or "Not extracted"}
- OCR confidence: {ocr.confidence}
- Tampering signals: {ocr.tampering_signals}

STEP 3 — CROSS-CHANNEL VERIFICATION (MANDATORY)
Compare all available channel fields (WhatsApp vs Call vs OCR) for consistency:
- **Reference Number / UTR Verification**: You MUST compare the reference numbers quoted across all channels.
  - If a reference number/UTR is present in WhatsApp (e.g., '{chat.reference_number}') AND in Call transcript (e.g., '{call.reference_number}'), they MUST match exactly. If they differ (e.g., different characters, lengths, or numbers), this is a MISMATCH contradiction.
  - If a reference number/UTR is present in WhatsApp/Call AND in the OCR receipt (e.g., '{ocr.reference_number}'), they MUST match exactly. If they differ, this is a MISMATCH contradiction.
- **Amount Verification**: Compare the claimed amounts. If the WhatsApp amount, Call amount, and OCR receipt amount differ from each other or from the loan's outstanding amount ({loan.outstanding_amount}), this is an AMOUNT MISMATCH contradiction.
- **Verification Status Classification**:
  - If reference numbers match across WhatsApp and Call, and match the OCR receipt: set `verification_status` to 'VERIFIED'.
  - If there is any mismatch between the reference numbers or amounts across any of the channels: set `verification_status` to 'MISMATCH' and mark as a contradiction.
  - If references are consistent across WhatsApp/Call, but OCR receipt is missing: set `verification_status` to 'NO_PROOF'.
  - If references/amounts match partially but have minor non-critical discrepancies: set `verification_status` to 'PARTIAL_MATCH'.

STEP 4 — CLASSIFY BEHAVIOR, RISK, AND LEAD STATE
Choose from these allowed values only:
- behavior_profile: {", ".join(allowed_behaviors)}
- lead_state: {", ".join(allowed_states)}

STEP 5 — DETERMINE NEXT BEST ACTION
Choose from these allowed values only:
- action: {", ".join(allowed_actions)}
- priority: {", ".join(allowed_priorities)}

Decision rules:
- **Reference/Amount MISMATCH or Contradiction** → You MUST set `verification_status` to 'MISMATCH', `risk_level` to 'HIGH', list the mismatch under `contradictions`, and set `action` to 'AGENT_CALL' with `priority` 'HIGH' (or 'CRITICAL' if DPD is high). Do NOT set verification_status to 'VERIFIED' or 'NO_PROOF' if there are mismatches.
- Payment VERIFIED via OCR with matching reference → `action` is 'WAIT' or 'STOP_COLLECTIONS', `risk_level` is 'LOW'.
- Payment claimed but NO_PROOF → `action` is 'REQUEST_PAYMENT_PROOF', escalate to 'AGENT_CALL' if DPD is high.
- Tampered/fraudulent receipt signals → `action` is 'FIELD_VISIT', `priority` is 'CRITICAL'.
- Customer unreachable + no proof → `action` is 'VOICEBOT_CALL' or 'AGENT_CALL'.
- High DPD + evasive behavior → `action` is 'FIELD_VISIT' or 'SETTLEMENT_DISCUSSION'.

STEP 6 — COMPOSE THE OPERATIONS BRIEF EXECUTIVE SUMMARY
Write a detailed operations brief that addresses all major identifications and outcomes. It MUST contain exactly these 6 headers (use <h3> tags):
- <h3>1. Timeline</h3>: Summary of chat and call timelines.
- <h3>2. Customer Behavior Profile</h3>: Cooperative vs evasive behavior, tone, and credibility.
- <h3>3. Payment Verification</h3>: Status of reference numbers, payment channels, and amounts.
- <h3>4. Risk Signals</h3>: High DPD, fraud signals, tampered receipt, or contradictions.
- <h3>5. Recommended Action</h3>: Clear next best action and rationale.
- <h3>6. Expected Outcome</h3>: Expected outcome or target resolution state.

Format the brief in clean HTML (using <h3>, <p>, <ul>, <li>, and <strong> tags).

OUTPUT FORMAT:
Return a single JSON object. All list fields (contradictions, key_findings) MUST contain plain strings only — no nested objects, no dicts.

{{
  "behavior_profile": "Exactly one of: {', '.join(allowed_behaviors)}",
  "verification_status": "Exactly one of: VERIFIED, PARTIAL_MATCH, MISMATCH, NO_PROOF",
  "risk_level": "Exactly one of: LOW, MEDIUM, HIGH",
  "contradictions": ["plain string describing contradiction 1", "plain string describing contradiction 2"],
  "key_findings": ["plain string finding 1", "plain string finding 2"],
  "lead_state": "Exactly one of: {', '.join(allowed_states)}",
  "lead_confidence": 0.0,
  "action": "Exactly one of: {', '.join(allowed_actions)}",
  "priority": "Exactly one of: {', '.join(allowed_priorities)}",
  "summary": "The complete 6-section HTML-formatted brief."
}}

Output JSON only. No markdown, no explanation outside the JSON block."""

        return self.execute_with_validation(
            prompt=prompt,
            model_service=self.model_service,
            response_model=NBAFullOutput,
        )
