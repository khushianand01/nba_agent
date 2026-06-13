import asyncio
import logging
import time
from typing import Optional
from src.models.input import PipelineRequest
from src.models.output import (
    PipelineResponse,
    PipelineMetrics,
    AgentTelemetry
)
from src.services.llm_factory import get_fast_llm, get_reasoning_llm, get_vision_model
from src.agents.chat_analyzer import ChatAnalyzer
from src.agents.call_analyzer import CallAnalyzer
from src.agents.ocr_analyzer import OCRAnalyzer
from src.agents.fusion_agent import FusionAgent
from src.agents.lead_state_agent import LeadStateAgent
from src.agents.nba_agent import NBAAgent
from src.agents.summary_agent import SummaryAgent
from src.config import settings

logger = logging.getLogger("NBAEngine")

class NBAOrchestrator:
    def __init__(self):
        # Instantiate services using factory
        self.fast_llm = get_fast_llm()
        self.reasoning_llm = get_reasoning_llm()
        self.vision_model = get_vision_model()
        
        # Instantiate agents
        self.chat_agent = ChatAnalyzer(self.fast_llm)
        self.call_agent = CallAnalyzer(self.fast_llm)
        self.ocr_agent = OCRAnalyzer(self.vision_model)
        self.fusion_agent = FusionAgent(self.reasoning_llm)
        self.lead_state_agent = LeadStateAgent(self.fast_llm)
        self.nba_agent = NBAAgent(self.fast_llm)
        self.summary_agent = SummaryAgent(self.fast_llm)

    async def run_pipeline(self, request: PipelineRequest) -> PipelineResponse:
        start_time = time.time()
        telemetry_map = {}
        
        provider = request.model_provider or settings.MODEL_PROVIDER
        logger.info(f"Starting NBA Pipeline for loan_id: {request.loan_context.loan_id} using provider: {provider}")
        
        # Dynamically fetch service models for this execution (thread-safe, stateless)
        fast_llm = get_fast_llm(provider)
        reasoning_llm = get_reasoning_llm(provider)
        vision_model = get_vision_model(provider)
        
        # Dynamically bind agents to resolved model wrappers
        chat_agent = ChatAnalyzer(fast_llm)
        call_agent = CallAnalyzer(fast_llm)
        ocr_agent = OCRAnalyzer(vision_model)
        fusion_agent = FusionAgent(reasoning_llm)
        lead_state_agent = LeadStateAgent(fast_llm)
        nba_agent = NBAAgent(fast_llm)
        summary_agent = SummaryAgent(fast_llm)

        # Handle OCR receipt URL download if provided
        image_b64 = request.ocr_image_b64
        if not image_b64 and request.ocr_image_url:
            logger.info(f"Attempting to download receipt proof from URL: {request.ocr_image_url}")
            try:
                import httpx
                import base64
                with httpx.Client(timeout=15.0) as client:
                    resp = client.get(request.ocr_image_url)
                    if resp.status_code == 200:
                        image_b64 = base64.b64encode(resp.content).decode("utf-8")
                        logger.info("Successfully downloaded receipt image and encoded to base64.")
                    else:
                        logger.error(f"Image download failed with status code: {resp.status_code}")
            except Exception as e:
                logger.error(f"Failed to retrieve image from ocr_image_url: {e}")
        
        # -------------------------------------------------------------
        # Phase 1: Parallel Extraction
        # -------------------------------------------------------------
        # asyncio.to_thread runs synchronous blocking methods concurrently in separate threadpools
        chat_task = asyncio.to_thread(chat_agent.analyze, request.whatsapp_data)
        call_task = asyncio.to_thread(call_agent.analyze, request.call_data)
        ocr_task = asyncio.to_thread(ocr_agent.analyze, image_b64)
        
        chat_res, call_res, ocr_res = await asyncio.gather(chat_task, call_task, ocr_task)
        
        chat_out, chat_telemetry = chat_res
        call_out, call_telemetry = call_res
        ocr_out, ocr_telemetry = ocr_res
        
        telemetry_map["ChatAnalyzer"] = chat_telemetry
        telemetry_map["CallAnalyzer"] = call_telemetry
        telemetry_map["OCRAnalyzer"] = ocr_telemetry
        
        logger.info("Phase 1: Concurrent WhatsApp, Call, OCR Extraction completed.")
        
        # -------------------------------------------------------------
        # Phase 2: Sequential Reasoning
        # -------------------------------------------------------------
        
        # Step 4: Fusion Agent
        logger.info("Executing Agent 4: Fusion Agent...")
        fusion_out, fusion_telemetry = await asyncio.to_thread(
            fusion_agent.analyze,
            request.loan_context,
            chat_out,
            call_out,
            ocr_out
        )
        telemetry_map["FusionAgent"] = fusion_telemetry
        
        # Step 5: Lead State Agent
        logger.info("Executing Agent 5: Lead State Agent...")
        state_out, state_telemetry = await asyncio.to_thread(
            lead_state_agent.analyze,
            fusion_out,
            request.loan_context.loan_id
        )
        telemetry_map["LeadStateAgent"] = state_telemetry
        
        # Step 6: Next Best Action Agent
        logger.info("Executing Agent 6: NBA Agent...")
        nba_out, nba_telemetry = await asyncio.to_thread(
            nba_agent.analyze,
            request.loan_context,
            fusion_out,
            state_out
        )
        telemetry_map["NBAAgent"] = nba_telemetry
        
        # Step 7: Summary Agent
        logger.info("Executing Agent 7: Summary Agent...")
        summary_out, summary_telemetry = await asyncio.to_thread(
            summary_agent.analyze_brief,
            request.loan_context,
            fusion_out,
            state_out,
            nba_out
        )
        telemetry_map["SummaryAgent"] = summary_telemetry
        
        # -------------------------------------------------------------
        # Compute E2E Metrics & Telemetry
        # -------------------------------------------------------------
        total_latency_ms = round((time.time() - start_time) * 1000, 2)
        total_tokens = sum(t.total_tokens for t in telemetry_map.values())
        
        warning_msg = None
        if total_tokens > settings.TOKEN_WARNING_LIMIT:
            warning_msg = f"Token warning: total tokens {total_tokens} exceeded threshold limit of {settings.TOKEN_WARNING_LIMIT}."
            logger.warning(warning_msg)
            
        metrics = PipelineMetrics(
            total_latency_ms=total_latency_ms,
            total_tokens=total_tokens,
            warning=warning_msg,
            telemetry=telemetry_map
        )
        
        logger.info(f"NBA Pipeline execution completed in {total_latency_ms}ms with {total_tokens} tokens used.")
        
        return PipelineResponse(
            loan_id=request.loan_context.loan_id,
            chat_analysis=chat_out,
            call_analysis=call_out,
            ocr_analysis=ocr_out,
            fusion=fusion_out,
            lead_state=state_out,
            nba=nba_out,
            summary=summary_out,
            metrics=metrics
        )
