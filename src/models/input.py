from pydantic import BaseModel, Field
from typing import List, Optional

class LoanContext(BaseModel):
    loan_id: str = Field(..., description="Unique identifier for the loan")
    outstanding_amount: float = Field(..., description="Total outstanding dues")
    dpd: int = Field(..., description="Days Past Due (DPD)")
    bucket: str = Field(..., description="Aging bucket of the loan (e.g. B1, B2, B3)")

class WhatsAppData(BaseModel):
    wa_text: str = Field(..., description="WhatsApp conversation history transcript")
    wa_amount: Optional[float] = Field(None, description="Payment amount claimed by customer in WhatsApp")
    wa_due: Optional[float] = Field(None, description="Outstanding due communicated in WhatsApp")
    wa_claimed_date: Optional[str] = Field(None, description="Date when payment was claimed to have been made")
    wa_ptp_date: Optional[str] = Field(None, description="Promise-to-Pay (PTP) date agreed in WhatsApp")
    wa_tone: Optional[str] = Field(None, description="Tone of the customer (e.g. polite, aggressive, evasive)")
    wa_channel: Optional[str] = Field(None, description="Payment channel mentioned (e.g. UPI, NetBanking, Link)")
    wa_signals: List[str] = Field(default_factory=list, description="Behavioral signals identified from chat logs")

class CallData(BaseModel):
    call_text: str = Field(..., description="Audio call transcript text")
    call_date: str = Field(..., description="Date of the call")
    call_duration: int = Field(..., description="Duration of the call in seconds")
    call_agent: str = Field(..., description="ID of the recovery agent who handled the call")
    call_disposition: Optional[str] = Field(None, description="Call outcome status (e.g. PTP, Answered, Switched Off)")
    call_sentiment: Optional[str] = Field(None, description="Overall caller sentiment (e.g. angry, cooperative, nervous)")
    call_ptp_amount: Optional[float] = Field(None, description="Promise-to-Pay amount committed over call")
    call_signals: List[str] = Field(default_factory=list, description="Behavioral observations and notes from call handler")

class PipelineRequest(BaseModel):
    loan_context: LoanContext
    whatsapp_data: WhatsAppData
    call_data: CallData
    # Note: OCR Image can be provided as a base64 encoded string or via FastAPI file upload
    ocr_image_b64: Optional[str] = Field(None, description="Base64 encoded receipt image/screenshot (optional)")
    ocr_image_url: Optional[str] = Field(None, description="Direct URL of the receipt image (optional)")
    model_provider: Optional[str] = Field("mock", description="Override model provider ('mock' or 'openai'/'gemini')")
