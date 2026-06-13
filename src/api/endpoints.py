import base64
import json
import logging
from typing import Optional
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, status
from src.models.input import PipelineRequest, LoanContext, WhatsAppData, CallData
from src.models.output import PipelineResponse
from src.pipeline.orchestrator import NBAOrchestrator

logger = logging.getLogger("NBAEngine")
router = APIRouter(prefix="/api/v1/nba", tags=["nba"])

# Instantiated pipeline orchestrator
orchestrator = NBAOrchestrator()

@router.get("/health", status_code=status.HTTP_200_OK)
def health_check():
    """
    Returns API health status.
    """
    return {
        "status": "healthy",
        "timestamp": "2026-06-13T12:33:16+05:30",
        "version": "1.0.0"
    }

@router.post("/analyze", response_model=PipelineResponse, status_code=status.HTTP_200_OK)
async def analyze_lead(request: PipelineRequest):
    """
    Execute full Collections NBA pipeline using a JSON request body.
    Image proof is passed as an optional base64 encoded string in the JSON payload.
    """
    try:
        response = await orchestrator.run_pipeline(request)
        return response
    except Exception as e:
        logger.error(f"E2E Pipeline execution failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Pipeline failed: {str(e)}"
        )

@router.post("/analyze/multipart", response_model=PipelineResponse, status_code=status.HTTP_200_OK)
async def analyze_lead_multipart(
    loan_context: str = Form(..., description="JSON string representation of LoanContext"),
    whatsapp_data: str = Form(..., description="JSON string representation of WhatsAppData"),
    call_data: str = Form(..., description="JSON string representation of CallData"),
    ocr_image: Optional[UploadFile] = File(None, description="Physical screenshot receipt image file")
):
    """
    Execute full Collections NBA pipeline using multipart form-data.
    This accepts structured context parameters as JSON strings and receipt screenshots as file uploads.
    """
    try:
        # Parse nested models from JSON strings
        try:
            loan_obj = LoanContext.model_validate_json(loan_context)
            wa_obj = WhatsAppData.model_validate_json(whatsapp_data)
            call_obj = CallData.model_validate_json(call_data)
        except Exception as parse_err:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Malformed input fields JSON. Error: {str(parse_err)}"
            )

        # Process uploaded image if present
        image_b64 = None
        if ocr_image:
            img_bytes = await ocr_image.read()
            if img_bytes:
                image_b64 = base64.b64encode(img_bytes).decode("utf-8")

        pipeline_req = PipelineRequest(
            loan_context=loan_obj,
            whatsapp_data=wa_obj,
            call_data=call_obj,
            ocr_image_b64=image_b64
        )

        response = await orchestrator.run_pipeline(pipeline_req)
        return response

    except HTTPException as http_ex:
        raise http_ex
    except Exception as e:
        logger.error(f"E2E Multipart pipeline failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Pipeline failed: {str(e)}"
        )
