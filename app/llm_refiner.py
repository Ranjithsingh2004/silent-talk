"""
Optional transcript refinement using external LLM or local heuristics.

This module provides transcript post-processing to improve readability:
- Local mode: Basic punctuation and capitalization heuristics
- External LLM mode: Use Claude/Anthropic API for intelligent refinement

External API usage is OPTIONAL and controlled by CLAUDE_API_KEY environment variable.
"""

import asyncio
import logging
import re
from typing import Optional

import httpx

from .config import settings

logger = logging.getLogger("lip-backend")


class TranscriptRefiner:
    """
    Refine raw lip reading transcripts to improve readability.

    Two modes:
    1. Local heuristics (default, no external API)
    2. External LLM (Claude API, requires API key)
    """

    def __init__(self):
        """Initialize the refiner with configuration."""
        self.use_external_llm = settings.use_external_llm
        self.timeout = settings.claude_timeout

        if self.use_external_llm:
            logger.info("TranscriptRefiner initialized with external LLM (Claude)")
        else:
            logger.info("TranscriptRefiner initialized with local heuristics only")

    async def refine(self, raw_transcript: str, confidence: float = 0.0) -> str:
        """
        Refine a raw transcript.

        Args:
            raw_transcript: Raw output from lip reading model
            confidence: Model confidence score (used for decision making)

        Returns:
            Refined transcript with proper punctuation and capitalization
        """
        if not raw_transcript or len(raw_transcript.strip()) == 0:
            return ""

        # Use external LLM if enabled and confidence is reasonable
        if self.use_external_llm and confidence > 0.3:
            try:
                refined = await self._refine_with_llm(raw_transcript)
                if refined:
                    return refined
                # Fallback to local if LLM fails
                logger.warning("LLM refinement failed, using local heuristics")
            except Exception as e:
                logger.error(f"LLM refinement error: {e}")
                # Fallback to local

        # Use local heuristics
        return self._refine_local(raw_transcript)

    def _refine_local(self, text: str) -> str:
        """
        Apply local punctuation and capitalization heuristics.

        This is a simple rule-based approach that doesn't require external APIs.

        Args:
            text: Raw transcript

        Returns:
            Refined transcript
        """
        # Strip and normalize whitespace
        text = text.strip()
        text = re.sub(r'\s+', ' ', text)

        if not text:
            return ""

        # Capitalize first letter
        text = text[0].upper() + text[1:] if len(text) > 1 else text.upper()

        # Add period at end if missing
        if not text[-1] in '.!?':
            text += '.'

        # Capitalize after sentence-ending punctuation
        text = re.sub(r'([.!?])\s+([a-z])', lambda m: m.group(1) + ' ' + m.group(2).upper(), text)

        # Common word capitalization (I, I'm, I've, etc.)
        text = re.sub(r'\bi\b', 'I', text)
        text = re.sub(r"\bi'm\b", "I'm", text, flags=re.IGNORECASE)
        text = re.sub(r"\bi've\b", "I've", text, flags=re.IGNORECASE)
        text = re.sub(r"\bi'll\b", "I'll", text, flags=re.IGNORECASE)

        # Add commas before common conjunctions in longer sentences
        if len(text.split()) > 8:
            text = re.sub(r'\s+(and|but|or)\s+', r', \1 ', text, count=1)

        logger.debug(f"Local refinement: '{text}'")
        return text

    async def _refine_with_llm(self, text: str) -> Optional[str]:
        """
        Refine transcript using Claude API.

        This makes an external API call to Anthropic's Claude API.
        Only used if CLAUDE_API_KEY is set in environment.

        Args:
            text: Raw transcript

        Returns:
            Refined transcript or None if request fails
        """
        if not settings.claude_api_key:
            return None

        prompt = f"""You are helping to refine transcripts from a lip reading system.
The raw transcript may have missing punctuation, incorrect capitalization, or minor errors.

Please refine the following transcript by:
1. Adding appropriate punctuation
2. Fixing capitalization
3. Correcting obvious word errors (homophones, common mistakes)
4. Keeping the meaning and words as close to the original as possible

Raw transcript: {text}

Return ONLY the refined transcript, nothing else."""

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                # NOTE: This is an example of how to call the Claude API
                # The actual API response format may vary based on the SDK version
                response = await client.post(
                    settings.claude_api_url,
                    headers={
                        "x-api-key": settings.claude_api_key,
                        "anthropic-version": "2023-06-01",
                        "content-type": "application/json"
                    },
                    json={
                        "model": settings.claude_model,
                        "max_tokens": 256,
                        "messages": [
                            {
                                "role": "user",
                                "content": prompt
                            }
                        ]
                    }
                )

                if response.status_code == 200:
                    result = response.json()
                    # Extract the refined text from the response
                    # Response format: {"content": [{"text": "..."}]}
                    refined_text = result.get("content", [{}])[0].get("text", "").strip()

                    if refined_text:
                        logger.debug(f"LLM refinement: '{refined_text}'")
                        return refined_text
                else:
                    logger.error(f"Claude API error: {response.status_code} - {response.text}")
                    return None

        except asyncio.TimeoutError:
            logger.error("Claude API request timed out")
            return None
        except Exception as e:
            logger.error(f"Claude API request failed: {e}")
            return None


# Alternative implementation using the official Anthropic SDK
class TranscriptRefinerSDK(TranscriptRefiner):
    """
    Alternative refiner implementation using the official Anthropic SDK.

    This is preferred if you have the anthropic package installed.
    """

    def __init__(self):
        """Initialize with Anthropic SDK client."""
        super().__init__()

        if self.use_external_llm:
            try:
                from anthropic import AsyncAnthropic

                self.client = AsyncAnthropic(
                    api_key=settings.claude_api_key,
                    timeout=self.timeout
                )
                logger.info("Using Anthropic SDK for LLM refinement")
            except ImportError:
                logger.warning("Anthropic SDK not installed, falling back to httpx")
                self.client = None

    async def _refine_with_llm(self, text: str) -> Optional[str]:
        """Refine using Anthropic SDK."""
        if not self.client:
            # Fallback to parent implementation
            return await super()._refine_with_llm(text)

        try:
            message = await self.client.messages.create(
                model=settings.claude_model,
                max_tokens=256,
                messages=[{
                    "role": "user",
                    "content": f"""Refine this lip reading transcript by adding punctuation and fixing capitalization. Keep words as close to original as possible.

Raw: {text}

Refined:"""
                }]
            )

            refined_text = message.content[0].text.strip()

            if refined_text:
                logger.debug(f"LLM refinement (SDK): '{refined_text}'")
                return refined_text

            return None

        except Exception as e:
            logger.error(f"Anthropic SDK error: {e}")
            return None


# Factory function to create the appropriate refiner
def create_refiner() -> TranscriptRefiner:
    """
    Create a transcript refiner instance.

    Tries to use the SDK implementation if available, otherwise uses httpx.

    Returns:
        TranscriptRefiner instance
    """
    if settings.use_external_llm:
        try:
            from anthropic import AsyncAnthropic
            return TranscriptRefinerSDK()
        except ImportError:
            logger.info("Anthropic SDK not available, using httpx implementation")

    return TranscriptRefiner()
