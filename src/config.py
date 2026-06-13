import os
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    # Model Provider Settings
    # Supported: "openai", "gemini", "mock"
    MODEL_PROVIDER: str = "openai"
    
    # API Keys & Custom Base URLs
    # Set these in your .env file — do NOT hardcode keys here
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_BASE_URL: Optional[str] = "https://integrate.api.nvidia.com/v1"
    GEMINI_API_KEY: Optional[str] = None
    OCR_API_KEY: Optional[str] = None
    
    # Model Names (NVIDIA NIM endpoints)
    FAST_LLM_MODEL: str = "meta/llama-3.1-8b-instruct"
    REASONING_LLM_MODEL: str = "meta/llama-3.1-8b-instruct"
    VISION_LLM_MODEL: str = "google/gemma-3n-e2b-it"
    
    # Server configuration
    HOST: str = "0.0.0.0"
    PORT: int = 8088
    
    # Token Warning Threshold
    TOKEN_WARNING_LIMIT: int = 15000
    
    # Logging Level
    LOG_LEVEL: str = "INFO"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()
