"""
Text-to-Speech module with local and optional cloud support.

Default: Local TTS using pyttsx3 (fully offline)
Optional: Cloud TTS if USE_CLOUD_TTS is enabled

Thread-safe and non-blocking for real-time performance.
"""

import asyncio
import logging
import threading
from pathlib import Path
from typing import Optional
from concurrent.futures import ThreadPoolExecutor

from .config import settings

logger = logging.getLogger("lip-backend")


class TTSEngine:
    """
    Thread-safe Text-to-Speech engine.

    Uses pyttsx3 for local TTS by default (works offline).
    Optionally supports cloud TTS providers.
    """

    def __init__(self):
        """Initialize TTS engine based on configuration."""
        self.enabled = settings.tts_enabled
        self.use_cloud = settings.use_cloud_tts
        self.executor = ThreadPoolExecutor(max_workers=2)
        self.lock = threading.Lock()
        self.engine = None

        if self.enabled and not self.use_cloud:
            self._init_local_engine()
        elif self.use_cloud:
            logger.info("Cloud TTS enabled (not implemented in this demo)")
            # TODO: Initialize cloud TTS client here

    def _init_local_engine(self):
        """Initialize local pyttsx3 engine."""
        try:
            import pyttsx3

            self.engine = pyttsx3.init()

            # Configure voice properties
            self.engine.setProperty('rate', settings.tts_rate)
            self.engine.setProperty('volume', settings.tts_volume)

            # Try to set a pleasant voice (platform-dependent)
            voices = self.engine.getProperty('voices')
            if voices:
                # Prefer female voice if available (often clearer)
                for voice in voices:
                    if 'female' in voice.name.lower() or 'zira' in voice.name.lower():
                        self.engine.setProperty('voice', voice.id)
                        break

            logger.info("Local TTS engine initialized (pyttsx3)")
            logger.info(f"TTS rate: {settings.tts_rate}, volume: {settings.tts_volume}")

        except Exception as e:
            logger.error(f"Failed to initialize TTS engine: {e}")
            self.enabled = False

    async def speak_async(self, text: str) -> bool:
        """
        Speak text asynchronously without blocking.

        Args:
            text: Text to speak

        Returns:
            True if successful, False otherwise
        """
        if not self.enabled or not text or len(text.strip()) == 0:
            return False

        try:
            # Run TTS in thread pool to avoid blocking
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                self.executor,
                self._speak_sync,
                text
            )
            return True

        except Exception as e:
            logger.error(f"TTS error: {e}")
            return False

    def _speak_sync(self, text: str) -> None:
        """
        Synchronous TTS call (runs in thread pool).

        Args:
            text: Text to speak
        """
        with self.lock:
            try:
                if self.use_cloud:
                    self._speak_cloud(text)
                else:
                    self._speak_local(text)
            except Exception as e:
                logger.error(f"Sync TTS error: {e}")

    def _speak_local(self, text: str) -> None:
        """
        Speak using local pyttsx3 engine.

        Args:
            text: Text to speak
        """
        if not self.engine:
            logger.warning("TTS engine not initialized")
            return

        try:
            logger.debug(f"Speaking: '{text}'")
            self.engine.say(text)
            self.engine.runAndWait()
        except Exception as e:
            logger.error(f"Local TTS error: {e}")

    def _speak_cloud(self, text: str) -> None:
        """
        Speak using cloud TTS (placeholder).

        Args:
            text: Text to speak

        TODO: Implement cloud TTS integration
        """
        logger.warning("Cloud TTS not implemented, using local fallback")
        self._speak_local(text)

    async def save_audio_mp3(
        self,
        text: str,
        output_path: str,
        create_dirs: bool = True
    ) -> Optional[str]:
        """
        Save spoken text to an MP3 file.

        This is useful for caching and serving audio over WebSocket.

        Args:
            text: Text to convert to speech
            output_path: Path to save MP3 file
            create_dirs: Create parent directories if needed

        Returns:
            Path to saved file or None if failed
        """
        if not self.enabled or not text:
            return None

        try:
            # Create directories if needed
            if create_dirs:
                Path(output_path).parent.mkdir(parents=True, exist_ok=True)

            # Run in thread pool
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                self.executor,
                self._save_audio_sync,
                text,
                output_path
            )

            if Path(output_path).exists():
                logger.info(f"Saved audio to {output_path}")
                return output_path
            else:
                logger.error(f"Failed to create audio file: {output_path}")
                return None

        except Exception as e:
            logger.error(f"Save audio error: {e}")
            return None

    def _save_audio_sync(self, text: str, output_path: str) -> None:
        """
        Synchronous audio saving (runs in thread pool).

        Args:
            text: Text to convert
            output_path: Output file path
        """
        with self.lock:
            try:
                if self.use_cloud:
                    self._save_audio_cloud(text, output_path)
                else:
                    self._save_audio_local(text, output_path)
            except Exception as e:
                logger.error(f"Sync save audio error: {e}")

    def _save_audio_local(self, text: str, output_path: str) -> None:
        """
        Save audio using local TTS engine.

        Note: pyttsx3 typically saves as WAV. For MP3, would need conversion
        using ffmpeg or pydub. This implementation saves as WAV.

        Args:
            text: Text to convert
            output_path: Output file path
        """
        if not self.engine:
            logger.warning("TTS engine not initialized")
            return

        try:
            # pyttsx3 save_to_file saves as WAV
            # Change extension to .wav if .mp3 was requested
            if output_path.endswith('.mp3'):
                output_path = output_path.replace('.mp3', '.wav')

            self.engine.save_to_file(text, output_path)
            self.engine.runAndWait()

            logger.debug(f"Saved audio to {output_path}")

        except Exception as e:
            logger.error(f"Local save audio error: {e}")

    def _save_audio_cloud(self, text: str, output_path: str) -> None:
        """
        Save audio using cloud TTS (placeholder).

        Args:
            text: Text to convert
            output_path: Output file path

        TODO: Implement cloud TTS audio saving
        """
        logger.warning("Cloud TTS save not implemented")

    def close(self):
        """Clean up TTS resources."""
        try:
            if self.engine:
                self.engine.stop()

            self.executor.shutdown(wait=True)
            logger.info("TTS engine closed")

        except Exception as e:
            logger.error(f"Error closing TTS engine: {e}")


# Global TTS engine instance (initialized in main.py)
_tts_engine: Optional[TTSEngine] = None


def get_tts_engine() -> TTSEngine:
    """
    Get the global TTS engine instance.

    Returns:
        TTSEngine instance
    """
    global _tts_engine

    if _tts_engine is None:
        _tts_engine = TTSEngine()

    return _tts_engine


def close_tts_engine():
    """Close the global TTS engine."""
    global _tts_engine

    if _tts_engine:
        _tts_engine.close()
        _tts_engine = None
