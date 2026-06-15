import asyncio
import logging
import time
from src.models.input import PipelineRequest
from src.models.output import (
    PipelineResponse,
    PipelineMetrics,
)
from src.services.llm_factory import get_fast_llm, get_vision_model
from src.agents.chat_analyzer import ChatAnalyzer
from src.agents.call_analyzer import CallAnalyzer
from src.agents.ocr_analyzer import OCRAnalyzer
from src.agents.nba_collapsed_agent import NBACollapsedAgent
from src.config import settings

logger = logging.getLogger("NBAEngine")


class NBAOrchestrator:
    def __init__(self):
        fast_llm = get_fast_llm()
        vision_model = get_vision_model()
        self.chat_agent = ChatAnalyzer(fast_llm)
        self.call_agent = CallAnalyzer(fast_llm)
        self.ocr_agent = OCRAnalyzer(vision_model)
        self.collapsed_agent = NBACollapsedAgent(fast_llm)

    async def run_pipeline(self, request: PipelineRequest) -> PipelineResponse:
        start_time = time.time()
        telemetry_map = {}

        provider = request.model_provider or settings.MODEL_PROVIDER
        logger.info(f"Starting NBA Pipeline for loan_id={request.loan_context.loan_id} provider={provider}")

        fast_llm = get_fast_llm(provider)
        vision_model = get_vision_model(provider)

        chat_agent = ChatAnalyzer(fast_llm)
        call_agent = CallAnalyzer(fast_llm)
        ocr_agent = OCRAnalyzer(vision_model)
        collapsed_agent = NBACollapsedAgent(fast_llm)

        # Download receipt image if URL provided
        image_b64 = request.ocr_image_b64
        if not image_b64 and request.ocr_image_url:
            logger.info(f"Downloading receipt from: {request.ocr_image_url}")
            try:
                import httpx, base64
                with httpx.Client(timeout=10.0) as client:
                    resp = client.get(request.ocr_image_url)
                    if resp.status_code == 200:
                        image_b64 = base64.b64encode(resp.content).decode("utf-8")
            except Exception as e:
                logger.error(f"Image download failed: {e}")

        # ---------------------------------------------------------------
        # Phase 1: Parallel extraction — Chat + Call + OCR concurrently
        # ---------------------------------------------------------------
        chat_res, call_res, ocr_res = await asyncio.gather(
            asyncio.to_thread(chat_agent.analyze, request.whatsapp_data),
            asyncio.to_thread(call_agent.analyze, request.call_data),
            asyncio.to_thread(ocr_agent.analyze, image_b64),
        )

        chat_out, chat_telemetry = chat_res
        call_out, call_telemetry = call_res
        ocr_out, ocr_telemetry = ocr_res

        telemetry_map["ChatAnalyzer"] = chat_telemetry
        telemetry_map["CallAnalyzer"] = call_telemetry
        telemetry_map["OCRAnalyzer"] = ocr_telemetry
        logger.info("Phase 1 complete: Chat, Call, OCR extracted in parallel.")

        # ---------------------------------------------------------------
        # Phase 2: Single collapsed call — Fusion + Lead State + NBA + Summary
        # ---------------------------------------------------------------
        logger.info("Phase 2: Running collapsed NBA agent (fusion+state+action+summary)...")
        nba_full_out, nba_telemetry = await asyncio.to_thread(
            collapsed_agent.analyze,
            request.loan_context,
            chat_out,
            call_out,
            ocr_out,
        )
        telemetry_map["NBACollapsedAgent"] = nba_telemetry

        # ---------------------------------------------------------------
        # Metrics
        # ---------------------------------------------------------------
        total_latency_ms = round((time.time() - start_time) * 1000, 2)
        total_tokens = sum(t.total_tokens for t in telemetry_map.values())

        warning_msg = None
        if total_tokens > settings.TOKEN_WARNING_LIMIT:
            warning_msg = f"Token warning: {total_tokens} exceeded {settings.TOKEN_WARNING_LIMIT}."
            logger.warning(warning_msg)

        metrics = PipelineMetrics(
            total_latency_ms=total_latency_ms,
            total_tokens=total_tokens,
            warning=warning_msg,
            telemetry=telemetry_map,
        )

        logger.info(f"Pipeline done in {total_latency_ms}ms | {total_tokens} tokens | action={nba_full_out.action.value} | summary: {nba_full_out.summary}")

        return PipelineResponse(
            loan_id=request.loan_context.loan_id,
            chat_analysis=chat_out,
            call_analysis=call_out,
            ocr_analysis=ocr_out,
            nba_full=nba_full_out,
            metrics=metrics,
        )
