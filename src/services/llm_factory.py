from src.config import settings
from src.services.base import BaseLLM, BaseReasoningLLM, BaseVisionModel

def get_fast_llm(provider: str = None) -> BaseLLM:
    prov = (provider or settings.MODEL_PROVIDER).lower()
    if prov == "mock":
        from src.services.mock_provider import MockFastLLM
        return MockFastLLM()
    elif prov == "gemini":
        from src.services.gemini_provider import GeminiFastLLM
        return GeminiFastLLM()
    else:
        from src.services.openai_provider import OpenAIFastLLM
        return OpenAIFastLLM()

def get_reasoning_llm(provider: str = None) -> BaseReasoningLLM:
    prov = (provider or settings.MODEL_PROVIDER).lower()
    if prov == "gemini":
        from src.services.gemini_provider import GeminiReasoningLLM
        return GeminiReasoningLLM()
    else:
        from src.services.openai_provider import OpenAIReasoningLLM
        return OpenAIReasoningLLM()

def get_vision_model(provider: str = None) -> BaseVisionModel:
    prov = (provider or settings.MODEL_PROVIDER).lower()
    if prov == "mock":
        from src.services.mock_provider import MockVisionModel
        return MockVisionModel()
    elif prov == "gemini":
        from src.services.gemini_provider import GeminiVisionModel
        return GeminiVisionModel()
    else:
        from src.services.openai_provider import OpenAIVisionModel
        return OpenAIVisionModel()
