"""
Sliding window buffer for frame sequences.

This module implements a thread-safe sliding window buffer that accumulates
frame features and emits complete windows for inference.
"""

import asyncio
import logging
from typing import List, Optional, Tuple
from dataclasses import dataclass
import numpy as np

logger = logging.getLogger("lip-backend")


@dataclass
class FrameData:
    """Container for a single frame's features and metadata."""
    features: np.ndarray
    timestamp: float


@dataclass
class WindowData:
    """Container for a complete window of frames ready for inference."""
    frames: List[np.ndarray]  # List of feature vectors
    start_timestamp: float
    end_timestamp: float
    frame_count: int

    def to_array(self) -> np.ndarray:
        """Convert frame list to numpy array for model input."""
        return np.array(self.frames, dtype=np.float32)


class SequenceBuffer:
    """
    Thread-safe sliding window buffer for lip reading sequences.

    This buffer accumulates incoming frame features and emits complete windows
    when enough frames are collected according to the configured window and stride.

    The buffer uses a sliding window approach:
    - Window size: Number of frames to include in each inference window
    - Stride: Number of frames to advance between consecutive windows

    Example:
        window_frames=20, stride_frames=10
        Window 1: frames 0-19
        Window 2: frames 10-29
        Window 3: frames 20-39
    """

    def __init__(
        self,
        window_frames: int,
        stride_frames: int,
        max_size: int = 100
    ):
        """
        Initialize the sequence buffer.

        Args:
            window_frames: Number of frames per window
            stride_frames: Number of frames to advance between windows
            max_size: Maximum buffer size (prevents unbounded growth)
        """
        self.window_frames = window_frames
        self.stride_frames = stride_frames
        self.max_size = max_size

        self.buffer: List[FrameData] = []
        self.lock = asyncio.Lock()
        self.last_window_end_index = 0  # Track last emitted window

        logger.info(
            f"SequenceBuffer initialized: window={window_frames}, "
            f"stride={stride_frames}, max_size={max_size}"
        )

    async def append(self, features: np.ndarray, timestamp: float) -> None:
        """
        Add a new frame to the buffer.

        Args:
            features: Feature vector for the frame
            timestamp: Timestamp of the frame

        Raises:
            ValueError: If buffer is full
        """
        async with self.lock:
            if len(self.buffer) >= self.max_size:
                # Remove oldest frames to prevent unbounded growth
                frames_to_remove = self.stride_frames
                self.buffer = self.buffer[frames_to_remove:]
                self.last_window_end_index = max(0, self.last_window_end_index - frames_to_remove)
                logger.warning(
                    f"Buffer full, removed {frames_to_remove} oldest frames"
                )

            self.buffer.append(FrameData(features=features, timestamp=timestamp))

    async def pop_ready_window(self) -> Optional[WindowData]:
        """
        Extract a complete window if enough frames are available.

        This method checks if a new window can be formed based on the stride
        from the last emitted window. It uses a sliding window approach.

        Returns:
            WindowData if a window is ready, None otherwise
        """
        async with self.lock:
            buffer_size = len(self.buffer)

            # Check if we have enough frames for a new window
            next_window_start = self.last_window_end_index
            next_window_end = next_window_start + self.window_frames

            if buffer_size < next_window_end:
                # Not enough frames yet
                return None

            # Extract the window
            window_frames_data = self.buffer[next_window_start:next_window_end]

            if len(window_frames_data) < self.window_frames:
                return None

            # Prepare window data
            frames = [fd.features for fd in window_frames_data]
            start_ts = window_frames_data[0].timestamp
            end_ts = window_frames_data[-1].timestamp

            # Update the index for next window (advance by stride)
            self.last_window_end_index = next_window_start + self.stride_frames

            window = WindowData(
                frames=frames,
                start_timestamp=start_ts,
                end_timestamp=end_ts,
                frame_count=len(frames)
            )

            logger.debug(
                f"Window ready: {window.frame_count} frames, "
                f"time range: {start_ts:.2f}-{end_ts:.2f}s"
            )

            return window

    async def get_buffer_info(self) -> dict:
        """
        Get current buffer status information.

        Returns:
            Dictionary with buffer statistics
        """
        async with self.lock:
            return {
                "buffer_size": len(self.buffer),
                "window_frames": self.window_frames,
                "stride_frames": self.stride_frames,
                "max_size": self.max_size,
                "last_window_index": self.last_window_end_index,
                "can_emit_window": len(self.buffer) >= (
                    self.last_window_end_index + self.window_frames
                )
            }

    async def clear(self) -> None:
        """Clear the buffer and reset state."""
        async with self.lock:
            self.buffer.clear()
            self.last_window_end_index = 0
            logger.info("Buffer cleared")

    async def get_size(self) -> int:
        """Get current buffer size."""
        async with self.lock:
            return len(self.buffer)


class SimpleSequenceBuffer:
    """
    Simplified buffer that emits windows based on absolute frame count.

    This is an alternative to the sliding window buffer that's easier to reason about
    but may have gaps between windows.
    """

    def __init__(self, window_frames: int):
        """
        Initialize simple buffer.

        Args:
            window_frames: Number of frames per window
        """
        self.window_frames = window_frames
        self.buffer: List[FrameData] = []
        self.lock = asyncio.Lock()

        logger.info(f"SimpleSequenceBuffer initialized: window={window_frames}")

    async def append(self, features: np.ndarray, timestamp: float) -> None:
        """Add frame to buffer."""
        async with self.lock:
            self.buffer.append(FrameData(features=features, timestamp=timestamp))

    async def pop_ready_window(self) -> Optional[WindowData]:
        """Pop a complete window if available."""
        async with self.lock:
            if len(self.buffer) < self.window_frames:
                return None

            # Extract exactly window_frames frames
            window_frames_data = self.buffer[:self.window_frames]
            self.buffer = self.buffer[self.window_frames:]

            frames = [fd.features for fd in window_frames_data]
            start_ts = window_frames_data[0].timestamp
            end_ts = window_frames_data[-1].timestamp

            return WindowData(
                frames=frames,
                start_timestamp=start_ts,
                end_timestamp=end_ts,
                frame_count=len(frames)
            )

    async def clear(self) -> None:
        """Clear the buffer."""
        async with self.lock:
            self.buffer.clear()

    async def get_size(self) -> int:
        """Get current buffer size."""
        async with self.lock:
            return len(self.buffer)
