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

    def execute_with_validation(
        self,
        prompt: str,
        model_service: Any, # Can be BaseLLM, BaseReasoningLLM, or BaseVisionModel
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
        error_msg = ""
        
        # Determine execution method
        try:
            if isinstance(model_service, BaseVisionModel):
                raw_response, prompt_tokens, completion_tokens = model_service.analyze(image_b64=image_b64)
            elif isinstance(model_service, BaseLLM):
                raw_response, prompt_tokens, completion_tokens = model_service.generate(
                    prompt=prompt, temperature=temperature, response_format="json"
                )
            else: # BaseReasoningLLM or generic
                raw_response, prompt_tokens, completion_tokens = model_service.generate(
                    prompt=prompt, temperature=temperature
                )
                
            telemetry.raw_response = raw_response
            telemetry.prompt_tokens = prompt_tokens
            telemetry.completion_tokens = completion_tokens
            telemetry.total_tokens = prompt_tokens + completion_tokens
            
            cleaned = self.clean_json_str(raw_response)
            parsed_json = json.loads(cleaned, strict=False)
            parsed_json = self.coerce_types(parsed_json, response_model)
            parsed_obj = response_model.model_validate(parsed_json)
            
        except Exception as e:
            error_msg = f"First attempt failed: {str(e)}"
            telemetry.errors.append(error_msg)
            logger.warning(f"[{self.agent_name}] Validation failed. Retrying... Error: {e}")
            
            # Retry once
            telemetry.retry_count = 1
            try:
                if isinstance(model_service, BaseVisionModel):
                    raw_response, p_tok, c_tok = model_service.analyze(image_b64=image_b64)
                elif isinstance(model_service, BaseLLM):
                    raw_response, p_tok, c_tok = model_service.generate(
                        prompt=prompt, temperature=temperature, response_format="json"
                    )
                else:
                    raw_response, p_tok, c_tok = model_service.generate(
                        prompt=prompt, temperature=temperature
                    )
                    
                telemetry.raw_response = raw_response
                telemetry.prompt_tokens = p_tok
                telemetry.completion_tokens = c_tok
                telemetry.total_tokens = p_tok + c_tok
                
                cleaned = self.clean_json_str(raw_response)
                parsed_json = json.loads(cleaned, strict=False)
                parsed_json = self.coerce_types(parsed_json, response_model)
                parsed_obj = response_model.model_validate(parsed_json)
                
            except Exception as retry_e:
                final_error = f"Retry attempt failed: {str(retry_e)}"
                telemetry.errors.append(final_error)
                logger.error(f"[{self.agent_name}] Retry failed. Deploying fallback schema. Error: {retry_e}")
                # Use fallback schema
                parsed_obj = self.get_fallback_schema(response_model)
                
        telemetry.latency_ms = round((time.time() - start_time) * 1000, 2)
        return parsed_obj, telemetry

    def coerce_types(self, parsed_json: dict, response_model: Type[BaseModel]) -> dict:
        """
        Coerces type mismatches from LLM output to match Pydantic schema:
        - Numeric values to strings where string is expected
        - List items that are dicts to strings (e.g. key_findings, contradictions)
        """
        if not isinstance(parsed_json, dict):
            return parsed_json
        for field_name, field_info in response_model.model_fields.items():
            if field_name not in parsed_json:
                continue
            val = parsed_json[field_name]
            annot_str = str(field_info.annotation).lower()
            # Scalar: coerce number → str
            if isinstance(val, (int, float)) and not isinstance(val, bool):
                if "str" in annot_str:
                    parsed_json[field_name] = str(val)
            # List: flatten any dict items → str
            elif isinstance(val, list) and "list[str]" in annot_str:
                coerced = []
                for item in val:
                    if isinstance(item, dict):
                        # Prefer common text keys, else join all values
                        text = (
                            item.get("finding")
                            or item.get("text")
                            or item.get("description")
                            or item.get("note")
                            or "; ".join(str(v) for v in item.values() if v)
                        )
                        coerced.append(str(text))
                    else:
                        coerced.append(str(item) if not isinstance(item, str) else item)
                parsed_json[field_name] = coerced
        return parsed_json

    def get_fallback_schema(self, response_model: Type[T]) -> T:
        """
        Instantiates the target response model with empty/default attributes.
        """
        # Pydantic v2 validation with empty dict allows filling defaults
        try:
            return response_model.model_validate({})
        except Exception:
            # Fallback to field-by-field initialization if dict validation errors out
            fields = {}
            for field_name, field_info in response_model.model_fields.items():
                if field_info.default is not None:
                    fields[field_name] = field_info.default
                elif field_info.default_factory is not None:
                    fields[field_name] = field_info.default_factory()
                else:
                    # Provide generic stubs for required fields
                    annotation = field_info.annotation
                    if annotation == str:
                        fields[field_name] = ""
                    elif annotation == int or annotation == float:
                        fields[field_name] = 0
                    elif annotation == bool:
                        fields[field_name] = False
                    elif annotation == list:
                        fields[field_name] = []
                    elif annotation == dict:
                        fields[field_name] = {}
                    else:
                        fields[field_name] = None
            return response_model.model_construct(**fields)
