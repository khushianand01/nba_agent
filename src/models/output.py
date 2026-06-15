from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from enum import Enum

# Agent 3: OCR Enums & Schema
class OCRVerificationStatus(str, Enum):
    VERIFIED = "VERIFIED"
    PARTIAL_MATCH = "PARTIAL_MATCH"
    MISMATCH = "MISMATCH"
    NO_PROOF = "NO_PROOF"

class OCRAnalyzerOutput(BaseModel):
    amount: Optional[str] = ""
    transaction_date: Optional[str] = ""
    reference_number: Optional[str] = ""
    sender: Optional[str] = ""
    receiver: Optional[str] = ""
    bank: Optional[str] = ""
    confidence: float = 0.0
    tampering_signals: List[str] = Field(default_factory=list)
    verification_status: OCRVerificationStatus = OCRVerificationStatus.NO_PROOF

# Agent 1: Chat Analyzer Schema
class ChatAnalyzerOutput(BaseModel):
    claimed_amount: Optional[str] = ""
    claimed_payment_date: Optional[str] = ""
    promise_to_pay_date: Optional[str] = None
    payment_channel: Optional[str] = ""
    tone: Optional[str] = ""
    debt_acknowledged: bool = False
    behavior_signals: List[str] = Field(default_factory=list)
    credibility_score: float = 0.0
    analyst_note: Optional[str] = ""
    key_statements: List[str] = Field(default_factory=list)
    reference_number: Optional[str] = ""


# Agent 2: Call Analyzer Schema
class CallAnalyzerOutput(BaseModel):
    call_date: Optional[str] = ""
    disposition: Optional[str] = ""
    sentiment: Optional[str] = ""
    sentiment_arc: str = "flat"
    verbal_ptp_amount: Optional[str] = ""
    verbal_ptp_date: Optional[str] = ""
    commitment_specificity: str = "none"
    contradiction_with_chat: bool = False
    escalation_flag: bool = False
    observations: List[str] = Field(default_factory=list)
    analyst_note: Optional[str] = ""
    claimed_amount: Optional[str] = ""
    payment_date: Optional[str] = ""
    reference_number: Optional[str] = ""
    payment_channel: Optional[str] = ""


# Agent 4: Fusion Agent Enums & Schema
class RiskLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"

class BehaviorProfile(str, Enum):
    COOPERATIVE_PAYING = "Cooperative & Paying"
    COOPERATIVE_DELAYED = "Cooperative but Delayed"
    EVASIVE_STALLING = "Evasive/Stalling"
    ACTIVELY_DISPUTING = "Actively Disputing"
    HIGH_DEFAULT_RISK = "High Default Risk"
    FRAUDULENT_SIGNALS = "Fraudulent Signals Detected"

class FusionAgentOutput(BaseModel):
    timeline_summary: str = ""
    behavior_profile: BehaviorProfile = BehaviorProfile.COOPERATIVE_DELAYED
    verification_status: str = ""
    risk_level: RiskLevel = RiskLevel.MEDIUM
    fraud_signals: List[str] = Field(default_factory=list)
    contradictions: List[str] = Field(default_factory=list)
    key_findings: List[str] = Field(default_factory=list)

# Agent 5: Lead State Agent Enums & Schema
class LeadState(str, Enum):
    NO_CONTACT = "NO_CONTACT"
    CONTACTED = "CONTACTED"
    PROMISE_TO_PAY = "PROMISE_TO_PAY"
    BROKEN_PTP = "BROKEN_PTP"
    PAYMENT_CLAIMED = "PAYMENT_CLAIMED"
    PAYMENT_VERIFIED = "PAYMENT_VERIFIED"
    PAYMENT_DISPUTE = "PAYMENT_DISPUTE"
    PARTIAL_PAYMENT = "PARTIAL_PAYMENT"
    SETTLEMENT_INTERESTED = "SETTLEMENT_INTERESTED"
    HIGH_RISK_DEFAULT = "HIGH_RISK_DEFAULT"

class LeadStateAgentOutput(BaseModel):
    state: LeadState = LeadState.NO_CONTACT
    confidence: float = 0.0

# Agent 6: Next Best Action Agent Enums & Schema
class NBAAction(str, Enum):
    WAIT = "WAIT"
    SEND_WHATSAPP = "SEND_WHATSAPP"
    SEND_PAYMENT_LINK = "SEND_PAYMENT_LINK"
    VOICEBOT_CALL = "VOICEBOT_CALL"
    AGENT_CALL = "AGENT_CALL"
    REQUEST_PAYMENT_PROOF = "REQUEST_PAYMENT_PROOF"
    FIELD_VISIT = "FIELD_VISIT"
    SETTLEMENT_DISCUSSION = "SETTLEMENT_DISCUSSION"
    STOP_COLLECTIONS = "STOP_COLLECTIONS"

class NBAPriority(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

class NBAAgentOutput(BaseModel):
    action: NBAAction = NBAAction.WAIT
    priority: NBAPriority = NBAPriority.MEDIUM
    confidence: float = 0.0
    reasoning: List[str] = Field(default_factory=list)

# Collapsed Agent: Fusion + Lead State + NBA + Summary in one call
class NBAFullOutput(BaseModel):
    # Fusion fields
    behavior_profile: BehaviorProfile = BehaviorProfile.COOPERATIVE_DELAYED
    verification_status: str = "NO_PROOF"
    risk_level: RiskLevel = RiskLevel.MEDIUM
    contradictions: List[str] = Field(default_factory=list)
    key_findings: List[str] = Field(default_factory=list)
    # Lead state fields
    lead_state: LeadState = LeadState.NO_CONTACT
    lead_confidence: float = 0.0
    # NBA fields
    action: NBAAction = NBAAction.WAIT
    priority: NBAPriority = NBAPriority.MEDIUM
    # One-sentence summary
    summary: str = ""

# Agent 7: Summary Agent Schema (kept for compatibility)
class SummaryAgentOutput(BaseModel):
    summary_text: str = Field("", description="One-sentence collections summary.")

# E2E Pipeline Observability Metrics & Unified Response
class AgentTelemetry(BaseModel):
    agent_name: str
    latency_ms: float
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    errors: List[str] = Field(default_factory=list)
    retry_count: int = 0
    raw_response: str = ""

class PipelineMetrics(BaseModel):
    total_latency_ms: float
    total_tokens: int = 0
    warning: Optional[str] = None
    telemetry: Dict[str, AgentTelemetry] = Field(default_factory=dict)

class PipelineResponse(BaseModel):
    loan_id: str
    chat_analysis: Optional[ChatAnalyzerOutput] = None
    call_analysis: Optional[CallAnalyzerOutput] = None
    ocr_analysis: Optional[OCRAnalyzerOutput] = None
    nba_full: Optional[NBAFullOutput] = None
    metrics: PipelineMetrics

    @property
    def fusion(self) -> Any:
        return self.nba_full

    @property
    def lead_state(self) -> Any:
        from collections import namedtuple
        StateWrapper = namedtuple("StateWrapper", ["state"])
        return StateWrapper(state=self.nba_full.lead_state if self.nba_full else None)

    @property
    def nba(self) -> Any:
        return self.nba_full

    @property
    def summary(self) -> Any:
        from collections import namedtuple
        SummaryWrapper = namedtuple("SummaryWrapper", ["summary_text"])
        return SummaryWrapper(summary_text=self.nba_full.summary if self.nba_full else "")
