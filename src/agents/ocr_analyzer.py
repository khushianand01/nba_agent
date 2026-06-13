from typing import Optional, Tuple
from src.agents.base_agent import BaseAgent
from src.models.output import OCRAnalyzerOutput, AgentTelemetry, OCRVerificationStatus
from src.services.base import BaseVisionModel

class OCRAnalyzer(BaseAgent):
    def __init__(self, model_service: BaseVisionModel):
        super().__init__("OCRAnalyzer")
        self.model_service = model_service

    def analyze(self, image_b64: Optional[str] = None) -> Tuple[OCRAnalyzerOutput, AgentTelemetry]:
        # If no image proof is provided, return schema with NO_PROOF immediately without LLM invocation.
        if not image_b64:
            telemetry = AgentTelemetry(
                agent_name=self.agent_name,
                latency_ms=0,
                retry_count=0,
                raw_response='{"verification_status": "NO_PROOF"}'
            )
            return OCRAnalyzerOutput(verification_status=OCRVerificationStatus.NO_PROOF), telemetry

        # Invoke VLM
        return self.execute_with_validation(
            prompt="",
            model_service=self.model_service,
            response_model=OCRAnalyzerOutput,
            image_b64=image_b64
        )
