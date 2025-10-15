"""
Unit tests for sequence buffer.

Tests the sliding window buffer logic.
"""

import asyncio
import numpy as np
import pytest

from app.sequence_buffer import SequenceBuffer, SimpleSequenceBuffer, WindowData


@pytest.mark.asyncio
class TestSequenceBuffer:
    """Test the sliding window sequence buffer."""

    async def test_initialization(self):
        """Test buffer initialization."""
        buffer = SequenceBuffer(window_frames=20, stride_frames=10, max_size=100)

        assert buffer.window_frames == 20
        assert buffer.stride_frames == 10
        assert buffer.max_size == 100
        assert await buffer.get_size() == 0

    async def test_append_single_frame(self):
        """Test appending a single frame."""
        buffer = SequenceBuffer(window_frames=20, stride_frames=10)

        features = np.random.randn(56).astype(np.float32)
        timestamp = 1.0

        await buffer.append(features, timestamp)

        assert await buffer.get_size() == 1

    async def test_window_not_ready(self):
        """Test that window is not ready with insufficient frames."""
        buffer = SequenceBuffer(window_frames=20, stride_frames=10)

        # Add only 10 frames (need 20)
        for i in range(10):
            features = np.random.randn(56).astype(np.float32)
            await buffer.append(features, float(i))

        window = await buffer.pop_ready_window()

        assert window is None

    async def test_window_ready(self):
        """Test that window is ready with sufficient frames."""
        buffer = SequenceBuffer(window_frames=20, stride_frames=10)

        # Add 20 frames
        for i in range(20):
            features = np.random.randn(56).astype(np.float32)
            await buffer.append(features, float(i))

        window = await buffer.pop_ready_window()

        assert window is not None
        assert isinstance(window, WindowData)
        assert window.frame_count == 20
        assert len(window.frames) == 20
        assert window.start_timestamp == 0.0
        assert window.end_timestamp == 19.0

    async def test_sliding_window(self):
        """Test sliding window with stride."""
        buffer = SequenceBuffer(window_frames=20, stride_frames=10)

        # Add 30 frames
        for i in range(30):
            features = np.random.randn(56).astype(np.float32)
            await buffer.append(features, float(i))

        # First window: frames 0-19
        window1 = await buffer.pop_ready_window()
        assert window1 is not None
        assert window1.start_timestamp == 0.0
        assert window1.end_timestamp == 19.0

        # Second window: frames 10-29 (stride of 10)
        window2 = await buffer.pop_ready_window()
        assert window2 is not None
        assert window2.start_timestamp == 10.0
        assert window2.end_timestamp == 29.0

        # No third window yet
        window3 = await buffer.pop_ready_window()
        assert window3 is None

    async def test_to_array(self):
        """Test WindowData.to_array() conversion."""
        buffer = SequenceBuffer(window_frames=5, stride_frames=5)

        for i in range(5):
            features = np.ones(56, dtype=np.float32) * i
            await buffer.append(features, float(i))

        window = await buffer.pop_ready_window()

        array = window.to_array()

        assert isinstance(array, np.ndarray)
        assert array.shape == (5, 56)
        assert array.dtype == np.float32

    async def test_buffer_overflow(self):
        """Test buffer overflow handling."""
        buffer = SequenceBuffer(window_frames=10, stride_frames=5, max_size=20)

        # Add more frames than max_size
        for i in range(25):
            features = np.random.randn(56).astype(np.float32)
            await buffer.append(features, float(i))

        # Buffer should not exceed max_size by much (may trim old frames)
        size = await buffer.get_size()
        assert size <= 20 + 5  # Some tolerance for stride

    async def test_clear(self):
        """Test buffer clear."""
        buffer = SequenceBuffer(window_frames=20, stride_frames=10)

        # Add frames
        for i in range(15):
            features = np.random.randn(56).astype(np.float32)
            await buffer.append(features, float(i))

        assert await buffer.get_size() > 0

        # Clear
        await buffer.clear()

        assert await buffer.get_size() == 0

    async def test_get_buffer_info(self):
        """Test buffer info retrieval."""
        buffer = SequenceBuffer(window_frames=20, stride_frames=10)

        info = await buffer.get_buffer_info()

        assert "buffer_size" in info
        assert "window_frames" in info
        assert "stride_frames" in info
        assert "max_size" in info
        assert "can_emit_window" in info

        assert info["window_frames"] == 20
        assert info["stride_frames"] == 10

    async def test_concurrent_operations(self):
        """Test thread safety with concurrent operations."""
        buffer = SequenceBuffer(window_frames=10, stride_frames=5)

        async def add_frames():
            for i in range(20):
                features = np.random.randn(56).astype(np.float32)
                await buffer.append(features, float(i))
                await asyncio.sleep(0.001)

        async def pop_windows():
            windows = []
            for _ in range(5):
                await asyncio.sleep(0.005)
                window = await buffer.pop_ready_window()
                if window:
                    windows.append(window)
            return windows

        # Run concurrently
        add_task = asyncio.create_task(add_frames())
        pop_task = asyncio.create_task(pop_windows())

        await add_task
        windows = await pop_task

        # Should have extracted some windows
        assert len(windows) >= 1


@pytest.mark.asyncio
class TestSimpleSequenceBuffer:
    """Test the simple sequence buffer."""

    async def test_initialization(self):
        """Test simple buffer initialization."""
        buffer = SimpleSequenceBuffer(window_frames=20)

        assert buffer.window_frames == 20
        assert await buffer.get_size() == 0

    async def test_pop_complete_window(self):
        """Test popping a complete window."""
        buffer = SimpleSequenceBuffer(window_frames=10)

        # Add 10 frames
        for i in range(10):
            features = np.random.randn(56).astype(np.float32)
            await buffer.append(features, float(i))

        window = await buffer.pop_ready_window()

        assert window is not None
        assert window.frame_count == 10

        # Buffer should be empty now
        assert await buffer.get_size() == 0

    async def test_no_overlap(self):
        """Test that simple buffer doesn't overlap windows."""
        buffer = SimpleSequenceBuffer(window_frames=5)

        # Add 10 frames
        for i in range(10):
            features = np.ones(56, dtype=np.float32) * i
            await buffer.append(features, float(i))

        # First window: frames 0-4
        window1 = await buffer.pop_ready_window()
        assert window1.start_timestamp == 0.0
        assert window1.end_timestamp == 4.0

        # Second window: frames 5-9 (no overlap)
        window2 = await buffer.pop_ready_window()
        assert window2.start_timestamp == 5.0
        assert window2.end_timestamp == 9.0

        # No more windows
        window3 = await buffer.pop_ready_window()
        assert window3 is None


def test_window_data_creation():
    """Test WindowData dataclass creation."""
    frames = [np.random.randn(56).astype(np.float32) for _ in range(5)]

    window = WindowData(
        frames=frames,
        start_timestamp=0.0,
        end_timestamp=1.0,
        frame_count=5
    )

    assert window.frame_count == 5
    assert len(window.frames) == 5
    assert window.start_timestamp == 0.0
    assert window.end_timestamp == 1.0

    # Test to_array
    array = window.to_array()
    assert array.shape == (5, 56)
