import pytest
from src.models.input import PipelineRequest, LoanContext, WhatsAppData, CallData
from src.models.output import PipelineResponse, LeadState, NBAAction, NBAPriority
from src.pipeline.orchestrator import NBAOrchestrator
from src.services.base import BaseLLM
from src.agents.chat_analyzer import ChatAnalyzer
from src.models.output import ChatAnalyzerOutput

class MalformedLLM(BaseLLM):
    """
    Mock LLM that consistently returns malformed/unparseable JSON to force retries and fallback.
    """
    def __init__(self):
        self.call_count = 0

    def generate(self, prompt: str, temperature: float = 0, response_format: str = "json") -> tuple[str, int, int]:
        self.call_count += 1
        return "MALFORMED_NON_JSON_RESPONSE", 0, 0

@pytest.mark.asyncio
async def test_orchestrator_e2e_cooperative():
    orchestrator = NBAOrchestrator()
    
    # Configure cooperative case (loan_101)
    req = PipelineRequest(
        loan_context=LoanContext(
            loan_id="loan_101",
            outstanding_amount=5000.0,
            dpd=12,
            bucket="B1"
        ),
        whatsapp_data=WhatsAppData(
            wa_text="Customer paid 5000 yesterday.",
            wa_amount=5000.0,
            wa_due=5000.0,
            wa_tone="cooperative",
            wa_signals=["cooperative"]
        ),
        call_data=CallData(
            call_text="Customer confirmed they sent payment.",
            call_date="2026-06-13",
            call_duration=25,
            call_agent="AGT10",
            call_disposition="PTP Verified",
            call_sentiment="cooperative",
            call_signals=["cooperative"]
        ),
        ocr_image_b64="VALID_RECEIPT_B64"
    )
    
    response = await orchestrator.run_pipeline(req)
    
    assert isinstance(response, PipelineResponse)
    assert response.loan_id == "loan_101"
    assert response.chat_analysis.claimed_amount == "5000"
    assert response.ocr_analysis.verification_status == "VERIFIED"
    assert response.fusion.behavior_profile.value == "Cooperative & Paying"
    assert response.lead_state.state == LeadState.PAYMENT_VERIFIED
    assert response.nba.action == NBAAction.WAIT
    assert response.nba.priority == NBAPriority.LOW
    assert response.metrics.total_latency_ms > 0
    assert "Timeline" in response.summary.summary_text

@pytest.mark.asyncio
async def test_orchestrator_e2e_contradiction():
    orchestrator = NBAOrchestrator()
    
    # Configure contradiction case (loan_102)
    req = PipelineRequest(
        loan_context=LoanContext(
            loan_id="loan_102",
            outstanding_amount=10000.0,
            dpd=45,
            bucket="B2"
        ),
        whatsapp_data=WhatsAppData(
            wa_text="Claiming payment made.",
            wa_amount=5000.0,
            wa_due=5000.0,
            wa_tone="evasive",
            wa_signals=["evasive"]
        ),
        call_data=CallData(
            call_text="Customer admits they cannot pay today.",
            call_date="2026-06-13",
            call_duration=120,
            call_agent="AGT12",
            call_disposition="Evasive",
            call_sentiment="anxious",
            call_signals=["contradiction"]
        ),
        ocr_image_b64=None
    )
    
    response = await orchestrator.run_pipeline(req)
    
    assert response.loan_id == "loan_102"
    assert response.fusion.behavior_profile.value == "Evasive/Stalling"
    assert response.lead_state.state == LeadState.PAYMENT_DISPUTE
    assert response.nba.action == NBAAction.AGENT_CALL
    assert response.nba.priority == NBAPriority.HIGH

def test_agent_retry_and_fallback():
    # Setup chat analyzer with a malfunctioning model
    malformed_llm = MalformedLLM()
    agent = ChatAnalyzer(malformed_llm)
    
    wa_data = WhatsAppData(
        wa_text="Hello, here is my payment status",
        wa_amount=500.0
    )
    
    # Run
    output, telemetry = agent.analyze(wa_data)
    
    # Assertions
    # Model should be called twice (initial attempt + 1 retry)
    assert malformed_llm.call_count == 2
    assert telemetry.retry_count == 1
    assert len(telemetry.errors) == 2 # 1 error for initial, 1 error for retry
    
    # Verify fallback schema was deployed correctly
    assert isinstance(output, ChatAnalyzerOutput)
    assert output.claimed_amount == "" # Default value
    assert output.debt_acknowledged is False # Default value
    assert output.behavior_signals == [] # Default value
