import base64
import json
import os
from typing import Optional, Tuple
from openai import OpenAI
from src.services.base import BaseLLM, BaseReasoningLLM, BaseVisionModel
from src.config import settings

class OpenAIFastLLM(BaseLLM):
    def __init__(self):
        api_key = settings.OPENAI_API_KEY or os.getenv("OPENAI_API_KEY")
        base_url = settings.OPENAI_BASE_URL or os.getenv("OPENAI_BASE_URL")
        self.client = OpenAI(api_key=api_key, base_url=base_url) if api_key else None
        self.model = settings.FAST_LLM_MODEL

    def generate(self, prompt: str, temperature: float = 0, response_format: str = "json") -> Tuple[str, int, int]:
        if not self.client:
            raise ValueError("OpenAI client not configured. Set OPENAI_API_KEY.")
        
        kwargs = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": temperature,
        }
        # Only set json response format for non-llama models to avoid schema support errors
        if response_format == "json" and "llama" not in self.model.lower():
            kwargs["response_format"] = {"type": "json_object"}
            
        response = self.client.chat.completions.create(**kwargs)
        content = response.choices[0].message.content or ""
        prompt_tokens = response.usage.prompt_tokens if response.usage else 0
        completion_tokens = response.usage.completion_tokens if response.usage else 0
        return content, prompt_tokens, completion_tokens

class OpenAIReasoningLLM(BaseReasoningLLM):
    def __init__(self):
        api_key = settings.OPENAI_API_KEY or os.getenv("OPENAI_API_KEY")
        base_url = settings.OPENAI_BASE_URL or os.getenv("OPENAI_BASE_URL")
        self.client = OpenAI(api_key=api_key, base_url=base_url) if api_key else None
        self.model = settings.REASONING_LLM_MODEL

    def generate(self, prompt: str, temperature: float = 0) -> Tuple[str, int, int]:
        if not self.client:
            raise ValueError("OpenAI client not configured. Set OPENAI_API_KEY.")
        
        kwargs = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
        }
        # o1 models do not support temperature setting
        if "o1" not in self.model.lower():
            kwargs["temperature"] = temperature
            
        response = self.client.chat.completions.create(**kwargs)
        content = response.choices[0].message.content or ""
        prompt_tokens = response.usage.prompt_tokens if response.usage else 0
        completion_tokens = response.usage.completion_tokens if response.usage else 0
        return content, prompt_tokens, completion_tokens

class OpenAIVisionModel(BaseVisionModel):
    def __init__(self):
        api_key = settings.OCR_API_KEY or settings.OPENAI_API_KEY or os.getenv("OPENAI_API_KEY")
        base_url = settings.OPENAI_BASE_URL or os.getenv("OPENAI_BASE_URL")
        self.client = OpenAI(api_key=api_key, base_url=base_url) if api_key else None
        self.model = settings.VISION_LLM_MODEL

    def analyze(self, image_b64: Optional[str] = None, image_bytes: Optional[bytes] = None) -> Tuple[str, int, int]:
        if not self.client:
            raise ValueError("OpenAI client not configured. Set OPENAI_API_KEY.")
        
        b64_content = ""
        if image_b64:
            b64_content = image_b64
        elif image_bytes:
            b64_content = base64.b64encode(image_bytes).decode("utf-8")
        else:
            # Fallback schema as requested if no proof is attached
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

        image_url = f"data:image/jpeg;base64,{b64_content}"
        prompt = (
            "You are a payment receipt OCR verifier. Analyze this receipt screenshot and extract fields. "
            "Output JSON with keys: amount, transaction_date, reference_number, sender, receiver, bank, "
            "confidence (float 0.0 to 1.0), tampering_signals (list of strings), verification_status. "
            "Verification status must be one of: VERIFIED, PARTIAL_MATCH, MISMATCH, NO_PROOF. "
            "Detect cropped screenshots, font mismatches, overlay artifacts, and double compression as tampering. "
            "Output JSON only, no markdown."
        )

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": image_url}}
                    ]
                }
            ],
            response_format={"type": "json_object"},
            temperature=0.2
        )
        content = response.choices[0].message.content or ""
        prompt_tokens = response.usage.prompt_tokens if response.usage else 0
        completion_tokens = response.usage.completion_tokens if response.usage else 0
        return content, prompt_tokens, completion_tokens
