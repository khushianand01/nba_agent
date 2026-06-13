import base64
import json
import os
from typing import Optional, Tuple
import httpx
from src.services.base import BaseLLM, BaseReasoningLLM, BaseVisionModel
from src.config import settings

class GeminiFastLLM(BaseLLM):
    def __init__(self):
        self.api_key = settings.GEMINI_API_KEY or os.getenv("GEMINI_API_KEY")
        self.model = settings.FAST_LLM_MODEL or "gemini-1.5-flash"

    def generate(self, prompt: str, temperature: float = 0, response_format: str = "json") -> Tuple[str, int, int]:
        if not self.api_key:
            raise ValueError("Gemini API Key not set. Config GEMINI_API_KEY.")
            
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={self.api_key}"
        
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": temperature
            }
        }
        if response_format == "json":
            payload["generationConfig"]["responseMimeType"] = "application/json"
            
        with httpx.Client(timeout=30.0) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            res_data = resp.json()
            
            try:
                content = res_data["candidates"][0]["content"]["parts"][0]["text"]
            except (KeyError, IndexError):
                content = "{}"
            
            # Estimate token usage (Gemini response provides usageMetadata sometimes)
            usage = res_data.get("usageMetadata", {})
            prompt_tokens = usage.get("promptTokenCount", len(prompt) // 4)
            completion_tokens = usage.get("candidatesTokenCount", len(content) // 4)
            
            return content, prompt_tokens, completion_tokens

class GeminiReasoningLLM(BaseReasoningLLM):
    def __init__(self):
        self.api_key = settings.GEMINI_API_KEY or os.getenv("GEMINI_API_KEY")
        self.model = settings.REASONING_LLM_MODEL or "gemini-1.5-pro"

    def generate(self, prompt: str, temperature: float = 0) -> Tuple[str, int, int]:
        if not self.api_key:
            raise ValueError("Gemini API Key not set. Config GEMINI_API_KEY.")
            
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={self.api_key}"
        
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": temperature
            }
        }
        
        with httpx.Client(timeout=30.0) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            res_data = resp.json()
            
            try:
                content = res_data["candidates"][0]["content"]["parts"][0]["text"]
            except (KeyError, IndexError):
                content = ""
                
            usage = res_data.get("usageMetadata", {})
            prompt_tokens = usage.get("promptTokenCount", len(prompt) // 4)
            completion_tokens = usage.get("candidatesTokenCount", len(content) // 4)
            
            return content, prompt_tokens, completion_tokens

class GeminiVisionModel(BaseVisionModel):
    def __init__(self):
        self.api_key = settings.GEMINI_API_KEY or os.getenv("GEMINI_API_KEY")
        self.model = settings.VISION_LLM_MODEL or "gemini-1.5-flash"

    def analyze(self, image_b64: Optional[str] = None, image_bytes: Optional[bytes] = None) -> Tuple[str, int, int]:
        if not self.api_key:
            raise ValueError("Gemini API Key not set. Config GEMINI_API_KEY.")
            
        if not image_b64 and not image_bytes:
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
            return json.dumps(data), 0, 0
            
        b64_content = ""
        if image_b64:
            b64_content = image_b64
        elif image_bytes:
            b64_content = base64.b64encode(image_bytes).decode("utf-8")
            
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={self.api_key}"
        
        prompt = (
            "You are a payment receipt OCR verifier. Analyze this receipt screenshot and extract fields. "
            "Output JSON with keys: amount, transaction_date, reference_number, sender, receiver, bank, "
            "confidence (float 0.0 to 1.0), tampering_signals (list of strings), verification_status. "
            "Verification status must be one of: VERIFIED, PARTIAL_MATCH, MISMATCH, NO_PROOF. "
            "Detect cropped screenshots, font mismatches, overlay artifacts, and double compression as tampering. "
            "Output JSON only, no markdown."
        )

        payload = {
            "contents": [
                {
                    "parts": [
                        {"text": prompt},
                        {
                            "inlineData": {
                                "mimeType": "image/jpeg",
                                "data": b64_content
                            }
                        }
                    ]
                }
            ],
            "generationConfig": {
                "responseMimeType": "application/json",
                "temperature": 0.0
            }
        }
        
        with httpx.Client(timeout=45.0) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            res_data = resp.json()
            
            try:
                content = res_data["candidates"][0]["content"]["parts"][0]["text"]
            except (KeyError, IndexError):
                content = "{}"
                
            usage = res_data.get("usageMetadata", {})
            prompt_tokens = usage.get("promptTokenCount", 1000)
            completion_tokens = usage.get("candidatesTokenCount", len(content) // 4)
            
            return content, prompt_tokens, completion_tokens
