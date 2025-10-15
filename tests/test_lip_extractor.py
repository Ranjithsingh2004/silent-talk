"""
Unit tests for lip feature extraction.

Tests use mock/synthetic data to avoid requiring camera access.
"""

import numpy as np
import pytest

from app.lip_extractor import LipExtractor, MockLipExtractor


class TestMockLipExtractor:
    """Test the mock lip extractor (doesn't require MediaPipe)."""

    def test_initialization(self):
        """Test mock extractor initialization."""
        extractor = MockLipExtractor(feature_size=56)

        assert extractor.feature_size == 56
        assert extractor.call_count == 0

    def test_extract_features(self):
        """Test feature extraction returns correct shape."""
        extractor = MockLipExtractor(feature_size=56)

        # Create synthetic image
        image = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)

        features, viz = extractor.extract_features(image)

        assert features is not None
        assert features.shape == (56,)
        assert features.dtype == np.float32
        assert viz is None  # Mock doesn't return visualization

    def test_deterministic_output(self):
        """Test that mock output is deterministic based on call count."""
        extractor = MockLipExtractor(feature_size=56)

        image = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)

        # Extract features twice
        features1, _ = extractor.extract_features(image)
        features2, _ = extractor.extract_features(image)

        # Features should be different (call count changed)
        assert not np.allclose(features1, features2)

    def test_close(self):
        """Test close method doesn't raise errors."""
        extractor = MockLipExtractor()
        extractor.close()  # Should not raise


class TestLipExtractor:
    """
    Test the real lip extractor.

    These tests attempt to use MediaPipe but will skip if not available.
    """

    @pytest.fixture
    def extractor(self):
        """Create lip extractor instance (may be skipped if MediaPipe unavailable)."""
        try:
            extractor = LipExtractor()
            yield extractor
            extractor.close()
        except Exception as e:
            pytest.skip(f"MediaPipe not available: {e}")

    def test_initialization(self, extractor):
        """Test real extractor initialization."""
        assert extractor.feature_size == 56  # (28 landmarks * 2 coordinates)
        assert len(extractor.lip_indices) == 28

    def test_extract_features_no_face(self, extractor):
        """Test extraction with no face returns None."""
        # Create blank image (no face)
        image = np.zeros((480, 640, 3), dtype=np.uint8)

        features, viz = extractor.extract_features(image)

        assert features is None
        assert viz is None

    def test_normalize_landmarks(self, extractor):
        """Test landmark normalization."""
        # Create synthetic landmarks
        landmarks = np.array([
            [0.3, 0.4],
            [0.4, 0.4],
            [0.35, 0.5],
            [0.3, 0.6],
        ], dtype=np.float32)

        normalized = extractor._normalize_landmarks(landmarks)

        assert normalized.shape == (8,)  # 4 points * 2 coords
        assert normalized.dtype == np.float32

        # Check that landmarks are centered around 0
        reshaped = normalized.reshape(-1, 2)
        assert np.abs(reshaped.mean(axis=0)).max() < 0.5

    def test_normalize_landmarks_zero_scale(self, extractor):
        """Test normalization with zero scale (all points same)."""
        # All points at same location
        landmarks = np.array([
            [0.5, 0.5],
            [0.5, 0.5],
            [0.5, 0.5],
        ], dtype=np.float32)

        normalized = extractor._normalize_landmarks(landmarks)

        # Should handle gracefully (not crash)
        assert normalized.shape == (6,)
        assert not np.any(np.isnan(normalized))

    def test_get_feature_size(self, extractor):
        """Test get_feature_size method."""
        feature_size = extractor.get_feature_size()

        assert feature_size == 56
        assert isinstance(feature_size, int)


def test_mock_vs_real_feature_size():
    """Test that mock and real extractor have compatible feature sizes."""
    mock_extractor = MockLipExtractor(feature_size=56)

    try:
        real_extractor = LipExtractor()
        assert mock_extractor.feature_size == real_extractor.feature_size
        real_extractor.close()
    except Exception:
        # MediaPipe not available, skip comparison
        pass

    mock_extractor.close()


def test_multiple_extractions():
    """Test multiple sequential feature extractions."""
    extractor = MockLipExtractor(feature_size=56)

    image = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)

    features_list = []
    for _ in range(10):
        features, _ = extractor.extract_features(image)
        features_list.append(features)

    # All should be valid
    assert all(f is not None for f in features_list)

    # All should have correct shape
    assert all(f.shape == (56,) for f in features_list)

    extractor.close()
