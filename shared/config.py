"""
Configuration settings for the MSO Data RAG system.
Loads environment variables and provides configuration to all modules.
"""

import os
from typing import Optional, List
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    # Database
    local_database_url: str = "postgresql://mso_user:mso_password@localhost:5432/mso_data"
    cloud_database_url: Optional[str] = None
    database_env: str = "local"  # "local" or "cloud"

    # OpenAI API
    openai_api_key: Optional[str] = None
    openai_embedding_model: str = "text-embedding-3-small"
    openai_chat_model: str = "gpt-4o-mini"

    # Anthropic API
    anthropic_api_key: Optional[str] = None

    # Web Scraping
    user_agent: str = "MissoulaDataBot/1.0 (+https://yoursite.com/bot)"
    download_delay: int = 3
    concurrent_requests: int = 1
    autothrottle_enabled: bool = True
    autothrottle_start_delay: int = 2
    autothrottle_max_delay: int = 10

    # API Server
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    environment: str = "development"
    cors_origins: List[str] = ["http://localhost:3000", "http://localhost:8000"]

    # Logging
    log_level: str = "INFO"
    log_file: str = "logs/app.log"

    # RAG Configuration
    rag_context_chunks: int = 5
    rag_temperature: float = 0.3
    rag_max_tokens: int = 500

    # Document Processing
    chunk_size: int = 1000
    chunk_overlap: int = 200

    # Embedding Configuration
    embedding_batch_size: int = 100
    embedding_dimension: int = 1536

    class Config:
        env_file = ".env"
        case_sensitive = False

    @property
    def database_url(self) -> str:
        """Get the active database URL based on environment setting."""
        if self.database_env == "cloud" and self.cloud_database_url:
            return self.cloud_database_url
        return self.local_database_url


# Global settings instance
settings = Settings()
