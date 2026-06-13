import json
import logging
import time
import re
from typing import Type, TypeVar, Tuple, Optional, Any
from pydantic import BaseModel
from src.models.output import AgentTelemetry
from src.services.base import BaseLLM, BaseReasoningLLM, BaseVisionModel

T = TypeVar("T", bound=BaseModel)

logger = logging.getLogger("NBAEngine")

class BaseAgent:
    def __init__(self, agent_name: str):
        self.agent_name = agent_name

    def clean_json_str(self, raw_response: str) -> str:
        """
        Cleans markdown wrappers and extra text surrounding the JSON payload.
        """
        cleaned = raw_response.strip()
        
        # Remove markdown fences if present
        if cleaned.startswith("```json"):
            cleaned = cleaned[7:]
        elif cleaned.startswith("```"):
            cleaned = cleaned[3:]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
            
        cleaned = cleaned.strip()
        
        # Extract matching curly braces just in case there's conversational prefix/suffix
        brace_match = re.search(r"(\{.*})", cleaned, re.DOTALL)
        if brace_match:
            cleaned = brace_match.group(1)
            
        return cleaned

    def _is_config_error(self, error: Exception) -> bool:
        """
        Returns True if the error is a configuration/setup error (e.g. missing API key)
        that should NOT be retried.
        """
        msg = str(error).lower()
        return any(kw in msg for kw in [
            "not configured",
            "openai_api_key",
            "api key",
            "authentication",
            "unauthorized",
        ])

    def execute_with_validation(
        self,
        prompt: str,
        model_service: Any,  # Can be BaseLLM, BaseReasoningLLM, or BaseVisionModel
        response_model: Type[T],
        temperature: float = 0.0,
        image_b64: Optional[str] = None
    ) -> Tuple[T, AgentTelemetry]:

        telemetry = AgentTelemetry(
            agent_name=self.agent_name,
            latency_ms=0,
            retry_count=0,
            raw_response=""
        )

        start_time = time.time()
        raw_response = ""
        prompt_tokens = 0
        completion_tokens = 0
        parsed_obj = None

        def _call_model():
            if isinstance(model_service, BaseVisionModel):
                return model_service.analyze(image_b64=image_b64)
            elif isinstance(model_service, BaseLLM):
                return model_service.generate(prompt=prompt, temperature=temperature, response_format="json")
            else:  # BaseReasoningLLM
                return model_service.generate(prompt=prompt, temperature=temperature)

        def _parse(raw: str) -> T:
            cleaned = self.clean_json_str(raw)
            parsed_json = json.loads(cleaned, strict=False)
            parsed_json = self.coerce_types(parsed_json, response_model)
            return response_model.model_validate(parsed_json)

        # ── First attempt ───────────────────────────────────────────────────
        try:
            raw_response, prompt_tokens, completion_tokens = _call_model()
            telemetry.raw_response = raw_response
            telemetry.prompt_tokens = prompt_tokens
            telemetry.completion_tokens = completion_tokens
            telemetry.total_tokens = prompt_tokens + completion_tokens
            parsed_obj = _parse(raw_response)

        except Exception as e:
            # Configuration errors (missing API key, bad auth) — fail immediately, no retry
            if self._is_config_error(e):
                telemetry.latency_ms = round((time.time() - start_time) * 1000, 2)
                telemetry.errors.append(str(e))
                logger.error(f"[{self.agent_name}] Configuration error — aborting: {e}")
                raise RuntimeError(
                    f"[{self.agent_name}] LLM service not configured. "
                    f"Please set OPENAI_API_KEY in your .env file. Details: {e}"
                )

            # Transient errors (JSON parse, model output issues) — retry once
            error_msg = f"First attempt failed: {str(e)}"
            telemetry.errors.append(error_msg)
            telemetry.retry_count = 1
            logger.warning(f"[{self.agent_name}] Attempt 1 failed, retrying once. Error: {e}")

            # ── Retry ───────────────────────────────────────────────────────
            try:
                raw_response, p_tok, c_tok = _call_model()
                telemetry.raw_response = raw_response
                telemetry.prompt_tokens = p_tok
                telemetry.completion_tokens = c_tok
                telemetry.total_tokens = p_tok + c_tok
                parsed_obj = _parse(raw_response)

            except Exception as retry_e:
                final_error = f"Retry failed: {str(retry_e)}"
                telemetry.errors.append(final_error)
                telemetry.latency_ms = round((time.time() - start_time) * 1000, 2)
                logger.error(f"[{self.agent_name}] Retry also failed: {retry_e}")
                # Raise so the orchestrator returns a proper HTTP 500 — no silent empty output
                raise RuntimeError(
                    f"[{self.agent_name}] Pipeline failed after 1 retry. "
                    f"Last error: {retry_e}"
                )

        telemetry.latency_ms = round((time.time() - start_time) * 1000, 2)
        return parsed_obj, telemetry

    def coerce_types(self, parsed_json: dict, response_model: Type[BaseModel]) -> dict:
        """
        Coerces numeric values (int, float) to strings for fields that expect a string,
        preventing strict Pydantic v2 validation errors on LLM output type mismatches.
        """
        if not isinstance(parsed_json, dict):
            return parsed_json
        for field_name, field_info in response_model.model_fields.items():
            if field_name in parsed_json:
                val = parsed_json[field_name]
                if isinstance(val, (int, float)) and not isinstance(val, bool):
                    annot_str = str(field_info.annotation).lower()
                    if "str" in annot_str:
                        parsed_json[field_name] = str(val)
        return parsed_json

    # get_fallback_schema removed intentionally.
    # Agents now raise RuntimeError on failure so the API returns a proper
    # HTTP 500 with a clear error message instead of silent empty outputs.
