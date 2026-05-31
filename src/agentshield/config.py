from pathlib import Path
from typing import Literal, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    AGENTSHIELD_HOST: str = "127.0.0.1"
    AGENTSHIELD_PORT: int = 8340
    LOG_LEVEL: str = "info"

    AGENTSHIELD_POLICY_DIR: str = "./policies"

    LLM_PROVIDER: Literal["ollama", "groq", "gemini"] = "ollama"
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "qwen2.5-coder:7b"
    OLLAMA_EMBED_MODEL: str = "nomic-embed-text"

    GROQ_API_KEY: Optional[str] = None
    GEMINI_API_KEY: Optional[str] = None

    OPA_ENABLED: bool = False
    OPA_URL: str = "http://localhost:8181/v1/data/agentshield/tool_access"

    LANGFUSE_PUBLIC_KEY: Optional[str] = None
    LANGFUSE_SECRET_KEY: Optional[str] = None
    LANGFUSE_HOST: Optional[str] = None

    @property
    def policy_dir_path(self) -> Path:
        return Path(self.AGENTSHIELD_POLICY_DIR).resolve()

settings = Settings()
