"""
Configuration management using Pydantic Settings.
All settings can be overridden via environment variables.
"""

from typing import Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    # Application Settings
    app_host: str = Field(default="0.0.0.0", description="Host to bind to")
    app_port: int = Field(default=8000, description="Port to bind to")
    log_level: str = Field(default="INFO", description="Logging level")

    # Model Configuration
    lip_model_path: str = Field(
        default="models/lipread_model.h5",
        description="Path to the lip reading model file"
    )

    # Frame Processing Settings
    frame_rate: int = Field(
        default=25,
        ge=10,
        le=60,
        description="Expected frame rate for processing"
    )
    window_seconds: float = Field(
        default=0.8,
        ge=0.3,
        le=3.0,
        description="Window size in seconds for lip reading inference"
    )
    stride_seconds: float = Field(
        default=0.4,
        ge=0.1,
        le=2.0,
        description="Stride in seconds between consecutive windows"
    )

    # Claude/Anthropic LLM Settings (Optional)
    claude_api_key: Optional[str] = Field(
        default=None,
        description="Claude API key for transcript refinement (optional)"
    )
    claude_api_url: str = Field(
        default="https://api.anthropic.com/v1/messages",
        description="Claude API endpoint"
    )
    claude_model: str = Field(
        default="claude-3-haiku-20240307",
        description="Claude model to use"
    )
    claude_timeout: float = Field(
        default=5.0,
        description="Timeout for Claude API calls in seconds"
    )

    # Cloud TTS Settings (Optional)
    use_cloud_tts: bool = Field(
        default=False,
        description="Whether to use cloud TTS instead of local"
    )
    cloud_tts_key: Optional[str] = Field(
        default=None,
        description="Cloud TTS API key (optional)"
    )
    cloud_tts_provider: Optional[str] = Field(
        default=None,
        description="Cloud TTS provider name"
    )

    # Local TTS Settings
    tts_enabled: bool = Field(default=True, description="Enable TTS output")
    tts_rate: int = Field(default=150, ge=50, le=300, description="TTS speech rate")
    tts_volume: float = Field(default=0.9, ge=0.0, le=1.0, description="TTS volume")

    # Performance Settings
    max_concurrent_connections: int = Field(
        default=10,
        ge=1,
        le=100,
        description="Maximum concurrent WebSocket connections"
    )
    buffer_max_size: int = Field(
        default=100,
        ge=10,
        le=1000,
        description="Maximum buffer size for frame sequences"
    )

    # Audio Cache
    audio_cache_dir: str = Field(
        default="audio_cache",
        description="Directory for audio file cache"
    )
    audio_cache_enabled: bool = Field(
        default=False,
        description="Enable audio caching"
    )

    @property
    def window_frames(self) -> int:
        """Calculate expected frames per window."""
        return int(self.window_seconds * self.frame_rate)

    @property
    def stride_frames(self) -> int:
        """Calculate stride in frames."""
        return int(self.stride_seconds * self.frame_rate)

    @property
    def use_external_llm(self) -> bool:
        """Check if external LLM refinement is enabled."""
        return self.claude_api_key is not None and len(self.claude_api_key.strip()) > 0


# Global settings instance
settings = Settings()
