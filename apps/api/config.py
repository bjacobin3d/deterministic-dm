"""
Application configuration using pydantic-settings.

Loads configuration from environment variables with sensible defaults
for local development.
"""

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # LLM Provider Configuration
    llm_provider: Literal["openai", "groq", "mock"] = Field(
        default="openai",
        description="LLM provider to use (openai, groq, or mock)",
    )

    # OpenAI Configuration
    openai_api_key: str = Field(default="", description="OpenAI API key")
    openai_model: str = Field(default="gpt-4o", description="OpenAI model to use")

    # Groq Configuration
    groq_api_key: str = Field(default="", description="Groq API key")
    groq_model: str = Field(
        default="llama-3.1-8b-instant",
        description="Groq model to use",
    )

    # Database Configuration
    database_url: str = Field(
        default="sqlite+aiosqlite:///./data/game.db",
        description="Database connection URL",
    )

    # Application Settings
    app_env: Literal["development", "staging", "production"] = Field(
        default="development",
        description="Application environment",
    )
    debug: bool = Field(default=True, description="Debug mode")
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = Field(
        default="INFO",
        description="Logging level",
    )

    # Game Settings
    default_campaign: str = Field(
        default="isle_of_echoes",
        description="Default campaign to load",
    )
    run_seed_override: int | None = Field(
        default=None,
        description="Override seed for testing deterministic runs",
    )

    @field_validator("run_seed_override", mode="before")
    @classmethod
    def empty_string_to_none(cls, v: str | int | None) -> int | None:
        """Convert empty strings to None for optional int fields."""
        if v == "" or v is None:
            return None
        return int(v)

    # Server Configuration
    api_host: str = Field(default="0.0.0.0", description="API host")
    api_port: int = Field(default=8000, description="API port")
    cors_origins: list[str] = Field(
        default=["http://localhost:3000"],
        description="Allowed CORS origins",
    )

    @property
    def is_development(self) -> bool:
        """Check if running in development mode."""
        return self.app_env == "development"

    @property
    def is_production(self) -> bool:
        """Check if running in production mode."""
        return self.app_env == "production"

    @property
    def is_sqlite(self) -> bool:
        """Check if using SQLite database."""
        return self.database_url.startswith("sqlite")


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
