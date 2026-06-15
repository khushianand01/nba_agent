import json
import time
import re
from typing import Optional, Tuple
from src.services.base import BaseLLM, BaseReasoningLLM, BaseVisionModel

class MockFastLLM(BaseLLM):
    def generate(self, prompt: str, temperature: float = 0, response_format: str = "json") -> Tuple[str, int, int]:
        # Latency simulation
        time.sleep(0.1)
        prompt_tokens = len(prompt) // 4

        # Helper to extract value from prompt using regex
        def extract_value(pattern, text, default=""):
            m = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
            return m.group(1).strip() if m else default

        # 1. Chat Analyzer
        if "debt recovery chat analyst" in prompt.lower():
            conv_match = re.search(r'Conversation:\s*(.*?)\s*Outstanding due:', prompt, re.DOTALL | re.IGNORECASE)
            conversation = conv_match.group(1).strip() if conv_match else ""
            
            due_match = re.search(r'Outstanding due:\s*([\d.]+)', prompt, re.IGNORECASE)
            due_amount = due_match.group(1).strip() if due_match else "5000"
            
            amount_match = re.search(r'\b(?:INR|rs\.?|)?\s*(\d{3,6})\b', conversation, re.IGNORECASE)
            claimed_amount = amount_match.group(1).strip() if amount_match else due_amount
            
            ref_match = re.search(r'\b(?:UPI|UTR|TXN|reference|ref)(?:\b|(?=\d))\s*(?:(?:reference|number|no|id|is|to|:|#|-)\s*)*([A-Za-z0-9]{6,16})\b', conversation, re.IGNORECASE)
            ref_num = ref_match.group(1).strip() if ref_match else ""
            if not ref_num:
                num_match = re.search(r'\b(\d{8,16})\b', conversation)
                ref_num = num_match.group(1).strip() if num_match else ""
                
            channel = "UPI"
            for ch in ["GPay", "PhonePe", "UPI", "bank", "netbanking", "cash", "transfer"]:
                if ch.lower() in conversation.lower():
                    channel = ch
                    if ch in ["bank", "transfer"]:
                        channel = "Bank Transfer"
                    break
            
            tone = "cooperative"
            if any(k in conversation.lower() for k in ["stalling", "wait", "later", "cannot", "tight"]):
                tone = "evasive"
            elif any(k in conversation.lower() for k in ["dispute", "wrong", "not mine", "never"]):
                tone = "disputing"
                
            # Dynamic date extraction
            claimed_payment_date = "2026-06-12"
            date_match = re.search(r'\b(\d{4}-\d{2}-\d{2})\b', conversation)
            if date_match:
                claimed_payment_date = date_match.group(1)
            else:
                date_match_2 = re.search(r'\b(\d{2}[-/]\d{2}[-/]\d{4})\b', conversation)
                if date_match_2:
                    parts = re.split(r'[-/]', date_match_2.group(1))
                    if len(parts) == 3:
                        if len(parts[2]) == 4:
                            claimed_payment_date = f"{parts[2]}-{parts[1]}-{parts[0]}"
                        elif len(parts[0]) == 4:
                            claimed_payment_date = f"{parts[0]}-{parts[1]}-{parts[2]}"
                elif "today" in conversation.lower():
                    claimed_payment_date = "2026-06-13"
                elif "yesterday" in conversation.lower():
                    claimed_payment_date = "2026-06-12"

            promise_to_pay_date = None
            if tone == "cooperative":
                ptp_match = re.search(r'(?:pay by|ptp|promise to pay on|will pay on)\s*(\d{4}-\d{2}-\d{2}|\d{2}[-/]\d{2}[-/]\d{4})', conversation, re.IGNORECASE)
                if ptp_match:
                    promise_to_pay_date = ptp_match.group(1)
                else:
                    promise_to_pay_date = "2026-06-12"

            data = {
                "claimed_amount": claimed_amount,
                "claimed_payment_date": claimed_payment_date,
                "promise_to_pay_date": promise_to_pay_date,
                "payment_channel": channel,
                "tone": tone,
                "debt_acknowledged": True if tone != "disputing" else False,
                "behavior_signals": ["stalling", "claiming payment made without receipt"] if tone == "evasive" else (["disputing ownership"] if tone == "disputing" else ["proactive", "polite"]),
                "credibility_score": 0.95 if tone == "cooperative" else (0.1 if tone == "disputing" else 0.3),
                "analyst_note": f"Customer claims payment of {claimed_amount} made via {channel}.",
                "key_statements": [conversation] if conversation else [],
                "reference_number": ref_num
            }
            resp_str = json.dumps(data)
            return resp_str, prompt_tokens, len(resp_str) // 4

        # 2. Call Analyzer
        if "debt recovery call analyst" in prompt.lower():
            transcript_match = re.search(r'Transcript:\s*(.*?)\s*Call date:', prompt, re.DOTALL | re.IGNORECASE)
            transcript = transcript_match.group(1).strip() if transcript_match else ""
            
            amount_match = re.search(r'\b(?:INR|rs\.?|)?\s*(\d{3,6})\b', transcript, re.IGNORECASE)
            claimed_amount = amount_match.group(1).strip() if amount_match else ""
            
            ref_match = re.search(r'\b(?:UPI|UTR|TXN|reference|ref)(?:\b|(?=\d))\s*(?:(?:reference|number|no|id|is|to|:|#|-)\s*)*([A-Za-z0-9]{6,16})\b', transcript, re.IGNORECASE)
            ref_num = ref_match.group(1).strip() if ref_match else ""
            if not ref_num:
                num_match = re.search(r'\b(\d{8,16})\b', transcript)
                ref_num = num_match.group(1).strip() if num_match else ""
                
            channel = "UPI"
            for ch in ["GPay", "PhonePe", "UPI", "bank", "netbanking", "cash", "transfer"]:
                if ch.lower() in transcript.lower():
                    channel = ch
                    if ch in ["bank", "transfer"]:
                        channel = "Bank Transfer"
                    break
            
            disposition = "Answered - Paid Claim" if claimed_amount else "Answered - Demanding Grace"
            sentiment = "cooperative"
            if any(k in transcript.lower() for k in ["stalling", "wait", "later", "cannot", "tight", "no"]):
                sentiment = "anxious"
            elif any(k in transcript.lower() for k in ["dispute", "wrong", "not mine", "never"]):
                sentiment = "angry"
                
            payment_date = ""
            if claimed_amount:
                payment_date = "2026-06-12"
                date_match = re.search(r'\b(\d{4}-\d{2}-\d{2})\b', transcript)
                if date_match:
                    payment_date = date_match.group(1)
                else:
                    date_match_2 = re.search(r'\b(\d{2}[-/]\d{2}[-/]\d{4})\b', transcript)
                    if date_match_2:
                        parts = re.split(r'[-/]', date_match_2.group(1))
                        if len(parts) == 3:
                            if len(parts[2]) == 4:
                                payment_date = f"{parts[2]}-{parts[1]}-{parts[0]}"
                            elif len(parts[0]) == 4:
                                payment_date = f"{parts[0]}-{parts[1]}-{parts[2]}"
                    elif "today" in transcript.lower():
                        payment_date = "2026-06-13"
                    elif "yesterday" in transcript.lower():
                        payment_date = "2026-06-12"

            has_contradiction = "contradiction" in prompt.lower()
            observations = ["confirmed transaction ref " + ref_num] if ref_num else ["needs time"]
            if has_contradiction:
                observations.append("contradicts WhatsApp claim")

            data = {
                "call_date": "2026-06-13",
                "disposition": disposition,
                "sentiment": sentiment,
                "sentiment_arc": "flat",
                "verbal_ptp_amount": claimed_amount or "0",
                "verbal_ptp_date": "2026-06-13" if claimed_amount else "",
                "commitment_specificity": "high" if claimed_amount else "none",
                "contradiction_with_chat": has_contradiction,
                "escalation_flag": True if (sentiment in ["anxious", "angry"] or has_contradiction) else False,
                "observations": observations,
                "analyst_note": f"Call confirms payment details: {claimed_amount} ref {ref_num}" if claimed_amount else "Customer requests time.",
                "claimed_amount": claimed_amount,
                "payment_date": payment_date,
                "reference_number": ref_num,
                "payment_channel": channel if claimed_amount else ""
            }
            resp_str = json.dumps(data)
            return resp_str, prompt_tokens, len(resp_str) // 4

        # 3. Collapsed NBA Agent (Fusion + Lead State + NBA + Summary)
        if "collections intelligence engine" in prompt.lower() or "senior collections intelligence analyst" in prompt.lower():
            # Extract WhatsApp Channel values from prompt
            chat_amount = extract_value(r'\[WhatsApp Channel\].*?claimed payment amount:\s*(.*?)\n', prompt, "Not stated")
            chat_ref = extract_value(r'\[WhatsApp Channel\].*?reference number:\s*(.*?)\n', prompt, "Not stated")
            
            # Extract Call Transcript Channel values from prompt
            call_amount = extract_value(r'\[Call Transcript Channel\].*?claimed payment amount:\s*(.*?)\n', prompt, "Not stated")
            call_ref = extract_value(r'\[Call Transcript Channel\].*?reference number:\s*(.*?)\n', prompt, "Not stated")
            
            # Extract OCR Channel values from prompt
            ocr_status = extract_value(r'\[OCR / Receipt Channel\].*?verification status:\s*(.*?)\n', prompt, "NO_PROOF")
            ocr_amount = extract_value(r'\[OCR / Receipt Channel\].*?extracted amount:\s*(.*?)\n', prompt, "Not extracted")
            ocr_ref = extract_value(r'\[OCR / Receipt Channel\].*?reference number:\s*(.*?)\n', prompt, "Not extracted")
            ocr_tamper = extract_value(r'\[OCR / Receipt Channel\].*?Tampering signals:\s*(.*?)\n', prompt, "[]")
            
            # Extract Loan Context values
            loan_id = extract_value(r'Loan ID:\s*(.*?)\n', prompt, "loan_101")
            outstanding = extract_value(r'Outstanding Amount:\s*(.*?)\n', prompt, "5000")
            dpd_str = extract_value(r'Days Past Due \(DPD\):\s*(.*?)\n', prompt, "12")
            bucket = extract_value(r'Bucket:\s*(.*?)\n', prompt, "B1")
            
            try:
                dpd = int(dpd_str)
            except ValueError:
                dpd = 12
            
            # Clean "Not stated", "Not extracted" values
            def clean_val(v):
                cleaned = v.strip()
                if cleaned.lower() in ["not stated", "not extracted", "none", "unknown", "-"]:
                    return ""
                return cleaned
            
            clean_chat_ref = clean_val(chat_ref)
            clean_call_ref = clean_val(call_ref)
            clean_ocr_ref = clean_val(ocr_ref)
            
            clean_chat_amount = clean_val(chat_amount)
            clean_call_amount = clean_val(call_amount)
            clean_ocr_amount = clean_val(ocr_amount)
            
            # Check for reference mismatch
            ref_mismatch = False
            refs = [r for r in [clean_chat_ref, clean_call_ref, clean_ocr_ref] if r]
            if len(set(refs)) > 1:
                ref_mismatch = True
                
            # Check for amount mismatch
            amount_mismatch = False
            amounts = [a for a in [clean_chat_amount, clean_call_amount, clean_ocr_amount] if a]
            if len(set(amounts)) > 1:
                amount_mismatch = True
                
            has_mismatch = ref_mismatch or amount_mismatch
            
            c_amount = clean_chat_amount or clean_call_amount or clean_ocr_amount or outstanding
            c_ref = clean_chat_ref or clean_call_ref or clean_ocr_ref
            
            # Apply Decision Logic
            verification_status = ocr_status
            contradictions = []
            key_findings = []
            
            # Determine tone/sentiment/behavior from prompt
            chat_tone = extract_value(r'Customer tone:\s*(.*?)\n', prompt, "Unknown")
            chat_signals = extract_value(r'Behavior signals:\s*(.*?)\n', prompt, "[]")
            call_sentiment = extract_value(r'Customer sentiment:\s*(.*?)\n', prompt, "Unknown")
            call_obs = extract_value(r'Observations:\s*(.*?)\n', prompt, "[]")
            
            is_evasive = any(k in chat_tone.lower() or k in call_sentiment.lower() or k in chat_signals.lower() or k in call_obs.lower() for k in ["evasive", "stalling", "anxious"])
            is_disputing = "disput" in chat_tone.lower() or "disput" in call_sentiment.lower() or "disput" in chat_signals.lower() or "disput" in call_obs.lower()
            
            is_tampered = ocr_status == "MISMATCH" or (ocr_tamper and ocr_tamper != "[]" and "none" not in ocr_tamper.lower())
            has_contradiction = "contradiction" in prompt.lower() or has_mismatch
            
            if ocr_status == "VERIFIED" and not has_mismatch:
                action = "WAIT"
                priority = "LOW"
                lead_state = "PAYMENT_VERIFIED"
                behavior_profile = "Cooperative & Paying"
                risk_level = "LOW"
                key_findings = [f"Payment verified via reference {c_ref}."]
            elif ocr_status == "MISMATCH" or is_tampered:
                action = "FIELD_VISIT"
                priority = "CRITICAL"
                lead_state = "HIGH_RISK_DEFAULT"
                behavior_profile = "Fraudulent Signals Detected"
                risk_level = "HIGH"
                contradictions = ["Receipt metadata or visuals appear tampered."]
                key_findings = ["Fraudulent receipt submitted."]
            elif has_contradiction:
                action = "AGENT_CALL"
                priority = "HIGH"
                lead_state = "PAYMENT_DISPUTE"
                behavior_profile = "Evasive/Stalling"
                risk_level = "HIGH"
                
                mismatches = []
                if ref_mismatch:
                    mismatches.append(f"reference numbers (chat: '{clean_chat_ref}', call: '{clean_call_ref}', OCR: '{clean_ocr_ref}')")
                if amount_mismatch:
                    mismatches.append(f"amounts (chat: '{clean_chat_amount}', call: '{clean_call_amount}', OCR: '{clean_ocr_amount}')")
                
                mismatch_desc = " and ".join(mismatches) if mismatches else "payment details"
                contradictions = [f"Contradiction found in {mismatch_desc} across channels."]
                key_findings = ["Cross-channel details mismatch."]
            elif is_disputing:
                action = "AGENT_CALL"
                priority = "HIGH"
                lead_state = "PAYMENT_DISPUTE"
                behavior_profile = "Actively Disputing"
                risk_level = "HIGH"
                key_findings = ["Customer actively disputing the debt."]
            elif is_evasive and dpd > 30:
                action = "FIELD_VISIT"
                priority = "HIGH"
                lead_state = "HIGH_RISK_DEFAULT"
                behavior_profile = "Evasive/Stalling"
                risk_level = "HIGH"
                key_findings = [f"High DPD ({dpd}) combined with evasive behavior signals."]
            elif clean_chat_amount or clean_call_amount:
                if dpd > 30:
                    action = "AGENT_CALL"
                    priority = "HIGH"
                    lead_state = "PAYMENT_CLAIMED"
                    behavior_profile = "Cooperative but Delayed" if not is_evasive else "Evasive/Stalling"
                    risk_level = "HIGH"
                    key_findings = [f"Payment of {c_amount} claimed with high DPD ({dpd}) but no proof provided. Escalated to agent call."]
                else:
                    action = "REQUEST_PAYMENT_PROOF"
                    priority = "MEDIUM"
                    lead_state = "PAYMENT_CLAIMED"
                    behavior_profile = "Cooperative but Delayed" if not is_evasive else "Evasive/Stalling"
                    risk_level = "MEDIUM"
                    key_findings = [f"Payment of {c_amount} claimed but no proof provided."]
            else:
                if dpd > 30:
                    action = "AGENT_CALL"
                    priority = "HIGH"
                    lead_state = "HIGH_RISK_DEFAULT"
                    behavior_profile = "Evasive/Stalling" if is_evasive else "Cooperative but Delayed"
                    risk_level = "HIGH"
                else:
                    action = "SEND_WHATSAPP"
                    priority = "MEDIUM"
                    lead_state = "CONTACTED"
                    behavior_profile = "Cooperative but Delayed" if not is_evasive else "Evasive/Stalling"
                    risk_level = "MEDIUM"

            # Helper to generate HTML-formatted Operations Brief
            def generate_brief():
                timeline = f"Customer has active loan outstanding of {c_amount} with {dpd} Days Past Due (DPD)."
                if clean_chat_ref or clean_call_ref:
                    timeline += f" Customer claims payment of {c_amount} made via reference {c_ref}."
                else:
                    timeline += " Customer contacted but payment proof is currently pending."

                behavior = f"Customer behavior classified as '{behavior_profile}' with a risk rating of {risk_level}."
                
                verification = f"Cross-channel payment verification status is {verification_status}."
                if verification_status == "VERIFIED":
                    verification += f" Payment of {c_amount} verified via transaction reference {c_ref}."
                elif verification_status == "NO_PROOF":
                    verification += f" Claimed payment of {c_amount} lacks physical receipt proof."
                else:
                    verification += f" Mismatches or anomalies found in transaction details."
                    
                risk = f"DPD level: {dpd}."
                if contradictions:
                    risk += " " + " ".join(contradictions)
                elif verification_status == "MISMATCH":
                    risk += " Mismatched receipt or tampering signals detected."
                else:
                    risk += " No active cross-channel contradictions identified."
                    
                rec_action = f"Execute action <strong>{action}</strong> with priority level <strong>{priority}</strong>."
                
                expected = f"Establish contact, secure proof of payment, and transition lead to state '{lead_state}'."
                if action == "WAIT":
                    expected = "Temporarily suspend collection activities; payment verification completed."
                elif action == "FIELD_VISIT":
                    expected = "On-site agent deployment to verify identity and recover dues or inspect receipts."
                    
                brief = f"""<h3>1. Timeline</h3>
<p>{timeline}</p>
<h3>2. Customer Behavior Profile</h3>
<p>{behavior}</p>
<h3>3. Payment Verification</h3>
<p>{verification}</p>
<h3>4. Risk Signals</h3>
<p>{risk}</p>
<h3>5. Recommended Action</h3>
<p>{rec_action}</p>
<h3>6. Expected Outcome</h3>
<p>{expected}</p>"""
                return brief

            summary = generate_brief()
                
            data = {
                "behavior_profile": behavior_profile,
                "verification_status": verification_status,
                "risk_level": risk_level,
                "contradictions": contradictions,
                "key_findings": key_findings,
                "lead_state": lead_state,
                "lead_confidence": 0.95 if action == "WAIT" else 0.75,
                "action": action,
                "priority": priority,
                "summary": summary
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
            data = {
                "timeline_summary": "Customer claims payment was completed, reference provided is consistent.",
                "behavior_profile": "Cooperative but Delayed",
                "verification_status": "NO_PROOF",
                "risk_level": "MEDIUM",
                "fraud_signals": [],
                "contradictions": [],
                "key_findings": ["Customer claims online transfer."]
            }
            resp_str = json.dumps(data)
            return resp_str, prompt_tokens, len(resp_str) // 4
            
        return "Reasoning result summary", prompt_tokens, 20

class MockVisionModel(BaseVisionModel):
    def analyze(self, image_b64: Optional[str] = None, image_bytes: Optional[bytes] = None) -> Tuple[str, int, int]:
        time.sleep(0.15)
        # Mock OCR output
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
