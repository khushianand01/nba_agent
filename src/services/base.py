from abc import ABC, abstractmethod
from typing import Optional, Tuple

class BaseLLM(ABC):
    @abstractmethod
    def generate(self, prompt: str, temperature: float = 0, response_format: str = "json") -> Tuple[str, int, int]:
        """
        Generate response using Fast LLM.
        Returns:
            Tuple[response_text, prompt_tokens_used, completion_tokens_used]
        """
        pass

class BaseReasoningLLM(ABC):
    @abstractmethod
    def generate(self, prompt: str, temperature: float = 0) -> Tuple[str, int, int]:
        """
        Generate response using Reasoning LLM.
        Returns:
            Tuple[response_text, prompt_tokens_used, completion_tokens_used]
        """
        pass

class BaseVisionModel(ABC):
    @abstractmethod
    def analyze(self, image_b64: Optional[str] = None, image_bytes: Optional[bytes] = None) -> Tuple[str, int, int]:
        """
        Analyze screenshot/receipt using Vision Language Model.
        Returns:
            Tuple[response_text, prompt_tokens_used, completion_tokens_used]
        """
        pass
