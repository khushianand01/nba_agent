import asyncio
import json
from src.models.input import PipelineRequest, LoanContext, WhatsAppData, CallData
from src.pipeline.orchestrator import NBAOrchestrator

# Pre-defined Evaluation Cases
EVAL_CASES = [
    {
        "name": "Case 1: Cooperative payment verified (Receipt matches)",
        "request": PipelineRequest(
            loan_context=LoanContext(
                loan_id="loan_101",
                outstanding_amount=5000.0,
                dpd=12,
                bucket="B1"
            ),
            whatsapp_data=WhatsAppData(
                wa_text="Khushi: I have made the payment of 5000. Here is reference UPI1298471.",
                wa_amount=5000.0,
                wa_due=5000.0,
                wa_tone="cooperative",
                wa_channel="UPI",
                wa_signals=["proactive"]
            ),
            call_data=CallData(
                call_text="Agent: Did you pay? Customer: Yes, confirmed reference UPI1298471, shared screenshot.",
                call_date="2026-06-13",
                call_duration=35,
                call_agent="AGT001",
                call_disposition="Answered - Paid Claim Verification",
                call_sentiment="cooperative",
                call_signals=["cooperative"]
            ),
            ocr_image_b64="VALID_SBI_UPI_SCREENSHOT_DATA"
        )
    },
    {
        "name": "Case 2: Contradictory behavior (Chat claims paid, Call admits no money)",
        "request": PipelineRequest(
            loan_context=LoanContext(
                loan_id="loan_102",
                outstanding_amount=10000.0,
                dpd=45,
                bucket="B2"
            ),
            whatsapp_data=WhatsAppData(
                wa_text="Customer: I already transferred the 5000 yesterday, update system.",
                wa_amount=5000.0,
                wa_due=5000.0,
                wa_tone="evasive",
                wa_channel="GPay",
                wa_signals=["stalling"]
            ),
            call_data=CallData(
                call_text="Agent: We did not get payment. Customer: Honestly, I have not paid yet. I need 10 days.",
                call_date="2026-06-13",
                call_duration=90,
                call_agent="AGT009",
                call_disposition="Answered - Demanding Grace",
                call_sentiment="anxious",
                call_signals=["contradiction", "stalling"]
            ),
            ocr_image_b64=None
        )
    },
    {
        "name": "Case 3: Suspicious receipt (VLM flags metadata/overlay tampering)",
        "request": PipelineRequest(
            loan_context=LoanContext(
                loan_id="loan_103",
                outstanding_amount=12000.0,
                dpd=95,
                bucket="B3"
            ),
            whatsapp_data=WhatsAppData(
                wa_text="Customer: Sent the screenshot. Check payment of 12000.",
                wa_amount=12000.0,
                wa_due=12000.0,
                wa_tone="demanding",
                wa_channel="PhonePe",
                wa_signals=["anxiety"]
            ),
            call_data=CallData(
                call_text="Agent: Can we confirm reference? Customer: I have cleared the dues. Please check receipt.",
                call_date="2026-06-13",
                call_duration=50,
                call_agent="AGT003",
                call_disposition="Answered - Paid Claim",
                call_sentiment="defensive",
                call_signals=["tampered"]
            ),
            ocr_image_b64="TAMPERED_RECEIPT_SCREENSHOT_DATA" # Trigger keyword for mock tampering
        )
    },
    {
        "name": "Case 4: Missing proof (Payment claimed on WhatsApp, no receipt, phone switched off)",
        "request": PipelineRequest(
            loan_context=LoanContext(
                loan_id="loan_104",
                outstanding_amount=8000.0,
                dpd=60,
                bucket="B2"
            ),
            whatsapp_data=WhatsAppData(
                wa_text="Customer: I transferred 8000. Will send proof later.",
                wa_amount=8000.0,
                wa_due=8000.0,
                wa_tone="avoidant",
                wa_channel="NetBanking",
                wa_signals=["avoidant"]
            ),
            call_data=CallData(
                call_text="[System Log: Number switched off. Verification failed.]",
                call_date="2026-06-13",
                call_duration=0,
                call_agent="SYSTEM_DIALER",
                call_disposition="No Contact - Switched Off",
                call_sentiment="neutral",
                call_signals=["missing"]
            ),
            ocr_image_b64=None
        )
    }
]

async def run_evaluation():
    orchestrator = NBAOrchestrator()
    print("=" * 80)
    print("COLLECTIONS NBA ENGINE - EVALUATION FRAMEWORK RUNNER")
    print("=" * 80)
    
    for case in EVAL_CASES:
        name = case["name"]
        req = case["request"]
        print(f"\n[RUNNING] {name}")
        print(f"Loan ID: {req.loan_context.loan_id} | Due: {req.loan_context.outstanding_amount} | DPD: {req.loan_context.dpd}")
        
        try:
            res = await orchestrator.run_pipeline(req)
            
            print(f" -> Behavior Profile:   {res.fusion.behavior_profile.value}")
            print(f" -> OCR Verification:   {res.ocr_analysis.verification_status.value}")
            print(f" -> Lead State:         {res.lead_state.state.value}")
            print(f" -> Recommended NBA:    {res.nba.action.value} (Priority: {res.nba.priority.value})")
            print(f" -> Latency:            {res.metrics.total_latency_ms} ms")
            print(f" -> Tokens Consumed:    {res.metrics.total_tokens}")
            print("-" * 50)
            print("Executive Brief Summary:")
            print(res.summary.summary_text)
            print("-" * 80)
            
        except Exception as e:
            print(f" [ERROR] Case execution failed: {e}")
            
    print("\nEvaluation successfully completed.")

if __name__ == "__main__":
    asyncio.run(run_evaluation())
