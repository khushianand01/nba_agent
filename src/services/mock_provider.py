import json
import time
from typing import Optional, Tuple
from src.services.base import BaseLLM, BaseReasoningLLM, BaseVisionModel

class MockFastLLM(BaseLLM):
    def generate(self, prompt: str, temperature: float = 0, response_format: str = "json") -> Tuple[str, int, int]:
        # Latency simulation
        time.sleep(0.1)
        prompt_tokens = len(prompt) // 4
        
        # Analyze prompt for scenario hints
        # 1. Chat Analyzer
        if "debt recovery chat analyst" in prompt.lower():
            if "loan_102" in prompt or "contradiction" in prompt.lower() or "dispute" in prompt.lower():
                data = {
                    "claimed_amount": "5000",
                    "claimed_payment_date": "2026-06-12",
                    "promise_to_pay_date": None,
                    "payment_channel": "GPay",
                    "tone": "evasive",
                    "debt_acknowledged": True,
                    "behavior_signals": ["stalling", "claiming payment made without receipt"],
                    "credibility_score": 0.3,
                    "analyst_note": "Customer claims payment made via WhatsApp but is highly evasive on details.",
                    "key_statements": ["I already sent the 5000 yesterday", "Check your system"]
                }
            elif "loan_103" in prompt or "tampered" in prompt.lower() or "suspicious" in prompt.lower():
                data = {
                    "claimed_amount": "12000",
                    "claimed_payment_date": "2026-06-13",
                    "promise_to_pay_date": None,
                    "payment_channel": "PhonePe",
                    "tone": "cooperative",
                    "debt_acknowledged": True,
                    "behavior_signals": ["high anxiety", "insistence on immediate clearance"],
                    "credibility_score": 0.4,
                    "analyst_note": "Receipt sent looks questionable. Metadata might be altered.",
                    "key_statements": ["I have cleared the full dues", "Please update status immediately"]
                }
            elif "loan_104" in prompt or "missing" in prompt.lower():
                data = {
                    "claimed_amount": "8000",
                    "claimed_payment_date": "2026-06-11",
                    "promise_to_pay_date": None,
                    "payment_channel": "NetBanking",
                    "tone": "avoidant",
                    "debt_acknowledged": True,
                    "behavior_signals": ["broken promise", "unresponsive"],
                    "credibility_score": 0.2,
                    "analyst_note": "Customer claims online transfer but refuses to send screenshot.",
                    "key_statements": ["I transferred it", "Will send receipt later"]
                }
            else: # Cooperative loan_101
                data = {
                    "claimed_amount": "5000",
                    "claimed_payment_date": "2026-06-12",
                    "promise_to_pay_date": "2026-06-12",
                    "payment_channel": "UPI",
                    "tone": "cooperative",
                    "debt_acknowledged": True,
                    "behavior_signals": ["proactive", "polite"],
                    "credibility_score": 0.95,
                    "analyst_note": "Highly cooperative client, payment reference provided.",
                    "key_statements": ["I have made the payment of 5000", "Here is the reference UPI1298471"]
                }
            resp_str = json.dumps(data)
            return resp_str, prompt_tokens, len(resp_str) // 4

        # 2. Call Analyzer
        if "debt recovery call analyst" in prompt.lower():
            if "loan_102" in prompt or "contradiction" in prompt.lower() or "dispute" in prompt.lower():
                data = {
                    "call_date": "2026-06-13",
                    "disposition": "Answered - Demanding Grace",
                    "sentiment": "anxious",
                    "sentiment_arc": "cooperative-to-anxious",
                    "verbal_ptp_amount": "0",
                    "verbal_ptp_date": "",
                    "commitment_specificity": "none",
                    "contradiction_with_chat": True,
                    "escalation_flag": True,
                    "observations": ["admits he has not paid yet", "needs 10 more days", "contradicts WhatsApp claim"],
                    "analyst_note": "Direct contradiction: WhatsApp claimed paid, Call admits money is tight and needs time."
                }
            elif "loan_103" in prompt or "tampered" in prompt.lower():
                data = {
                    "call_date": "2026-06-13",
                    "disposition": "Answered - Paid Claim",
                    "sentiment": "defensive",
                    "sentiment_arc": "flat",
                    "verbal_ptp_amount": "12000",
                    "verbal_ptp_date": "2026-06-13",
                    "commitment_specificity": "high",
                    "contradiction_with_chat": False,
                    "escalation_flag": False,
                    "observations": ["claims UPI transfer completed", "aggressively demands account clearance"],
                    "analyst_note": "Call matches WhatsApp payment claim, but customer exhibits high defensiveness."
                }
            elif "loan_104" in prompt or "missing" in prompt.lower():
                data = {
                    "call_date": "2026-06-13",
                    "disposition": "No Contact - Switch Off",
                    "sentiment": "unknown",
                    "sentiment_arc": "flat",
                    "verbal_ptp_amount": "",
                    "verbal_ptp_date": "",
                    "commitment_specificity": "none",
                    "contradiction_with_chat": False,
                    "escalation_flag": False,
                    "observations": ["phone unreachable", "previous broken promise"],
                    "analyst_note": "No call connection established."
                }
            else: # Cooperative
                data = {
                    "call_date": "2026-06-13",
                    "disposition": "Answered - Paid Claim Verification",
                    "sentiment": "cooperative",
                    "sentiment_arc": "flat",
                    "verbal_ptp_amount": "5000",
                    "verbal_ptp_date": "2026-06-12",
                    "commitment_specificity": "high",
                    "contradiction_with_chat": False,
                    "escalation_flag": False,
                    "observations": ["confirmed transaction ref UPI1298471", "willingly shared details"],
                    "analyst_note": "Call confirms payment made matching WhatsApp claims."
                }
            resp_str = json.dumps(data)
            return resp_str, prompt_tokens, len(resp_str) // 4

        # 3. Lead State Agent
        if "collections risk classification analyst" in prompt.lower():
            if "loan_101" in prompt:
                data = {"state": "PAYMENT_VERIFIED", "confidence": 0.95}
            elif "loan_102" in prompt:
                data = {"state": "PAYMENT_DISPUTE", "confidence": 0.85}
            elif "loan_103" in prompt:
                data = {"state": "HIGH_RISK_DEFAULT", "confidence": 0.90}
            elif "loan_104" in prompt:
                data = {"state": "PAYMENT_CLAIMED", "confidence": 0.75}
            else:
                data = {"state": "CONTACTED", "confidence": 0.70}
            resp_str = json.dumps(data)
            return resp_str, prompt_tokens, len(resp_str) // 4

        # 4. Next Best Action Agent
        if "collections strategy engine" in prompt.lower():
            if "PAYMENT_VERIFIED" in prompt:
                data = {
                    "action": "WAIT",
                    "priority": "LOW",
                    "confidence": 0.98,
                    "reasoning": ["Payment has been successfully verified via OCR and receipt matching.", "Account is resolved."]
                }
            elif "PAYMENT_DISPUTE" in prompt or "contradict" in prompt.lower():
                data = {
                    "action": "AGENT_CALL",
                    "priority": "HIGH",
                    "confidence": 0.88,
                    "reasoning": ["Contradiction detected: WhatsApp says paid, Call says unpaid.", "Agent needs to call to resolve dispute."]
                }
            elif "HIGH_RISK_DEFAULT" in prompt or "tamper" in prompt.lower():
                data = {
                    "action": "FIELD_VISIT",
                    "priority": "CRITICAL",
                    "confidence": 0.92,
                    "reasoning": ["Potential fraudulent payment receipt uploaded.", "Customer exhibits high default/evasion signals.", "Field visit initiated to verify credentials."]
                }
            elif "PAYMENT_CLAIMED" in prompt:
                data = {
                    "action": "REQUEST_PAYMENT_PROOF",
                    "priority": "MEDIUM",
                    "confidence": 0.85,
                    "reasoning": ["Payment claimed but no proof is attached.", "Automated outreach to request payment proof receipt screenshot."]
                }
            else:
                data = {
                    "action": "SEND_WHATSAPP",
                    "priority": "MEDIUM",
                    "confidence": 0.80,
                    "reasoning": ["Follow up on standard payment schedules."]
                }
            resp_str = json.dumps(data)
            return resp_str, prompt_tokens, len(resp_str) // 4

        # 5. Summary Agent
        if "collections operations writer" in prompt.lower() or "summary_text" in prompt.lower():
            data = {
                "summary_text": "### 1. Timeline\n- 2026-06-12: Customer claimed payment of 5000.\n- 2026-06-13: Call verified transaction ref UPI1298471.\n\n### 2. Customer Behavior Profile\n- Cooperative & Paying.\n\n### 3. Payment Verification\n- VERIFIED.\n\n### 4. Risk Signals\n- None. Risk is LOW.\n\n### 5. Recommended Action\n- WAIT.\n\n### 6. Expected Outcome\n- System will reconcile payment in the next billing cycle."
            }
            resp_str = json.dumps(data)
            return resp_str, prompt_tokens, len(resp_str) // 4

        # Fallback
        resp_str = "{}"
        return resp_str, prompt_tokens, 5

class MockReasoningLLM(BaseReasoningLLM):
    def generate(self, prompt: str, temperature: float = 0) -> Tuple[str, int, int]:
        time.sleep(0.2)
        prompt_tokens = len(prompt) // 4
        
        # 1. Fusion Agent
        if "fusion" in prompt.lower() or "combine whatsapp" in prompt.lower():
            if "loan_102" in prompt:
                data = {
                    "timeline_summary": "On 2026-06-12, customer claimed payment of 5000 in WA. On 2026-06-13, customer answered agent call stating he actually has not paid and needs 10 days.",
                    "behavior_profile": "Evasive/Stalling",
                    "verification_status": "NO_PROOF",
                    "risk_level": "HIGH",
                    "fraud_signals": [],
                    "contradictions": [
                        "WhatsApp claimed payment completed of 5000 on 2026-06-12",
                        "Call transcript on 2026-06-13 admits payment has NOT been made and needs grace period"
                    ],
                    "key_findings": [
                        "Customer is stalling and making false payment claims on WhatsApp.",
                        "Call agent flagged escalation due to verbal admission."
                    ]
                }
            elif "loan_103" in prompt:
                data = {
                    "timeline_summary": "On 2026-06-13, customer claimed payment of 12000 on WA and call, sending a receipt image. However, image analysis flags metadata/visual tampering.",
                    "behavior_profile": "Fraudulent Signals Detected",
                    "verification_status": "MISMATCH",
                    "risk_level": "HIGH",
                    "fraud_signals": ["UPI Receipt metadata manipulation", "Suspicious overlay font"],
                    "contradictions": [
                        "Receipt amount/reference is mismatching bank record logs or exhibits visual alterations"
                    ],
                    "key_findings": [
                        "Customer submitted a fake or edited UPI receipt screenshot.",
                        "Risk level pushed to maximum due to tampering."
                    ]
                }
            elif "loan_104" in prompt:
                data = {
                    "timeline_summary": "Customer claims payment made of 8000 via NetBanking on 2026-06-11, but provides no receipt. Subsequent call went unanswered (switched off).",
                    "behavior_profile": "Evasive/Stalling",
                    "verification_status": "NO_PROOF",
                    "risk_level": "HIGH",
                    "fraud_signals": [],
                    "contradictions": ["Claimed payment but refused to share screenshot, phone now switched off"],
                    "key_findings": [
                        "No verification proof received.",
                        "Customer is unreachable."
                    ]
                }
            else: # Cooperative
                data = {
                    "timeline_summary": "On 2026-06-12, customer paid 5000, sending receipt. On 2026-06-13, call confirmed payment. OCR verified transaction details.",
                    "behavior_profile": "Cooperative & Paying",
                    "verification_status": "VERIFIED",
                    "risk_level": "LOW",
                    "fraud_signals": [],
                    "contradictions": [],
                    "key_findings": [
                        "UPI Transaction reference matches SBI records.",
                        "Customer is cooperative and resolved outstanding amount."
                    ]
                }
            resp_str = json.dumps(data)
            return resp_str, prompt_tokens, len(resp_str) // 4
            
        return "Reasoning result summary", prompt_tokens, 20

class MockVisionModel(BaseVisionModel):
    def analyze(self, image_b64: Optional[str] = None, image_bytes: Optional[bytes] = None) -> Tuple[str, int, int]:
        time.sleep(0.15)
        # Mock OCR output
        # If image was not sent at all, return NO_PROOF
        if image_b64 is None and image_bytes is None:
            data = {
                "amount": "",
                "transaction_date": "",
                "reference_number": "",
                "sender": "",
                "receiver": "",
                "bank": "",
                "confidence": 0.0,
                "tampering_signals": [],
                "verification_status": "NO_PROOF"
            }
            resp_str = json.dumps(data)
            return resp_str, 50, len(resp_str) // 4

        # Check for scenarios based on some internal triggers or just return VERIFIED as a default, and MISMATCH for tampered.
        # Let's inspect if base64 contains specific test flags or assume default cooperative.
        # If base64 has "TAMPERED" string inside it, return a tampered OCR response!
        is_tampered = False
        if image_b64 and "TAMPERED" in image_b64:
            is_tampered = True

        if is_tampered:
            data = {
                "amount": "12000",
                "transaction_date": "13-06-2026",
                "reference_number": "TXN99887711",
                "sender": "Ramesh Kumar",
                "receiver": "Fintech Corp",
                "bank": "HDFC Bank",
                "confidence": 0.45,
                "tampering_signals": ["Font mismatch on UPI reference", "Duplicate image artifacts around logo"],
                "verification_status": "MISMATCH"
            }
        else:
            data = {
                "amount": "5000",
                "transaction_date": "12-06-2026",
                "reference_number": "UPI1298471",
                "sender": "Khushi Anand",
                "receiver": "Fintech Corp",
                "bank": "SBI Bank",
                "confidence": 0.99,
                "tampering_signals": [],
                "verification_status": "VERIFIED"
            }
        resp_str = json.dumps(data)
        return resp_str, 500, len(resp_str) // 4
