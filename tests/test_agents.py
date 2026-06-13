import pytest
from src.models.input import LoanContext, WhatsAppData, CallData
from src.models.output import (
    ChatAnalyzerOutput,
    CallAnalyzerOutput,
    OCRAnalyzerOutput,
    OCRVerificationStatus
)
from src.services.mock_provider import MockFastLLM, MockVisionModel
from src.agents.chat_analyzer import ChatAnalyzer
from src.agents.call_analyzer import CallAnalyzer
from src.agents.ocr_analyzer import OCRAnalyzer

def test_chat_analyzer_cooperative():
    # Setup
    fast_llm = MockFastLLM()
    analyzer = ChatAnalyzer(fast_llm)
    
    wa_data = WhatsAppData(
        wa_text="Khushi: I have made the payment of 5000. Here is reference UPI1298471.",
        wa_amount=5000.0,
        wa_due=5000.0,
        wa_claimed_date="2026-06-12",
        wa_ptp_date="2026-06-12",
        wa_tone="cooperative",
        wa_channel="UPI",
        wa_signals=["proactive"]
    )
    
    # Run
    output, telemetry = analyzer.analyze(wa_data)
    
    # Assert
    assert isinstance(output, ChatAnalyzerOutput)
    assert output.tone == "cooperative"
    assert output.claimed_amount == "5000"
    assert output.debt_acknowledged is True
    assert telemetry.agent_name == "ChatAnalyzer"
    assert telemetry.latency_ms > 0
    assert telemetry.retry_count == 0

def test_call_analyzer_contradiction():
    fast_llm = MockFastLLM()
    analyzer = CallAnalyzer(fast_llm)
    
    call_data = CallData(
        call_text="Agent: Did you pay? Customer: No I did not pay yet, I need more time.",
        call_date="2026-06-13",
        call_duration=45,
        call_agent="AGT009",
        call_disposition="Answered",
        call_sentiment="anxious",
        call_signals=["loan_102", "contradiction"] # keyword triggers contradiction mock scenario
    )
    
    output, telemetry = analyzer.analyze(call_data)
    
    assert isinstance(output, CallAnalyzerOutput)
    assert output.contradiction_with_chat is True
    assert output.escalation_flag is True
    assert "contradicts WhatsApp claim" in output.observations

def test_ocr_analyzer_tampered():
    vision_model = MockVisionModel()
    analyzer = OCRAnalyzer(vision_model)
    
    # Trigger tampered scenario with mock keyword in base64 string
    output, telemetry = analyzer.analyze(image_b64="TAMPERED_SCREENSHOT_DATA")
    
    assert isinstance(output, OCRAnalyzerOutput)
    assert output.verification_status == OCRVerificationStatus.MISMATCH
    assert output.confidence < 0.5
    assert len(output.tampering_signals) > 0

def test_ocr_analyzer_absent():
    vision_model = MockVisionModel()
    analyzer = OCRAnalyzer(vision_model)
    
    output, telemetry = analyzer.analyze(image_b64=None)
    
    assert isinstance(output, OCRAnalyzerOutput)
    assert output.verification_status == OCRVerificationStatus.NO_PROOF
    assert output.confidence == 0.0
