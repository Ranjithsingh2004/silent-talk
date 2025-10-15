"""
Unit tests for lip reading model wrapper.

Tests the model stub functionality (doesn't require trained model).
"""

import numpy as np
import pytest

from app.lip_model import LipReadingModel


class TestLipReadingModelStub:
    """Test the model stub (no model file required)."""

    def test_initialization_no_model(self):
        """Test initialization with no model file."""
        model = LipReadingModel(model_path=None)

        assert model.model_type == "stub"
        assert model.model is None

    def test_initialization_nonexistent_path(self):
        """Test initialization with nonexistent path."""
        model = LipReadingModel(model_path="/nonexistent/model.h5")

        assert model.model_type == "stub"

    def test_predict_2d_input(self):
        """Test prediction with 2D input (time, features)."""
        model = LipReadingModel(model_path=None)

        # Create sequence: 20 frames, 56 features each
        sequence = np.random.randn(20, 56).astype(np.float32)

        transcript, confidence = model.predict(sequence)

        assert isinstance(transcript, str)
        assert len(transcript) > 0
        assert isinstance(confidence, float)
        assert 0.0 <= confidence <= 1.0

    def test_predict_3d_input(self):
        """Test prediction with 3D input (batch, time, features)."""
        model = LipReadingModel(model_path=None)

        # Create batch: 1 batch, 20 frames, 56 features
        sequence = np.random.randn(1, 20, 56).astype(np.float32)

        transcript, confidence = model.predict(sequence)

        assert isinstance(transcript, str)
        assert len(transcript) > 0
        assert isinstance(confidence, float)

    def test_stub_deterministic(self):
        """Test that stub predictions are deterministic for same input."""
        model = LipReadingModel(model_path=None)

        # Same input should give same output
        sequence = np.random.randn(20, 56).astype(np.float32)

        transcript1, confidence1 = model.predict(sequence)
        transcript2, confidence2 = model.predict(sequence)

        assert transcript1 == transcript2
        assert confidence1 == confidence2

    def test_stub_varies_with_input(self):
        """Test that stub predictions vary with different inputs."""
        model = LipReadingModel(model_path=None)

        # Different inputs should give different outputs
        sequence1 = np.zeros((20, 56), dtype=np.float32)
        sequence2 = np.ones((20, 56), dtype=np.float32)

        transcript1, confidence1 = model.predict(sequence1)
        transcript2, confidence2 = model.predict(sequence2)

        # At least one should differ
        assert transcript1 != transcript2 or confidence1 != confidence2

    def test_stub_reasonable_confidence(self):
        """Test that stub confidence is in reasonable range."""
        model = LipReadingModel(model_path=None)

        sequence = np.random.randn(20, 56).astype(np.float32)
        _, confidence = model.predict(sequence)

        # Confidence should be in reasonable range (not too low/high)
        assert 0.5 <= confidence <= 0.95

    def test_multiple_predictions(self):
        """Test multiple sequential predictions."""
        model = LipReadingModel(model_path=None)

        transcripts = []
        confidences = []

        for _ in range(10):
            sequence = np.random.randn(20, 56).astype(np.float32)
            transcript, confidence = model.predict(sequence)
            transcripts.append(transcript)
            confidences.append(confidence)

        # All should be valid
        assert all(isinstance(t, str) and len(t) > 0 for t in transcripts)
        assert all(isinstance(c, float) and 0 <= c <= 1 for c in confidences)

    def test_varying_sequence_lengths(self):
        """Test predictions with different sequence lengths."""
        model = LipReadingModel(model_path=None)

        for length in [10, 20, 30, 50]:
            sequence = np.random.randn(length, 56).astype(np.float32)
            transcript, confidence = model.predict(sequence)

            assert isinstance(transcript, str)
            assert len(transcript) > 0
            assert 0.0 <= confidence <= 1.0


class TestModelTypeDetection:
    """Test model type detection from file extension."""

    def test_h5_detection(self):
        """Test that .h5 files are detected as Keras models."""
        # Note: This will fall back to stub if file doesn't exist
        model = LipReadingModel(model_path="test_model.h5")

        # Should attempt to load as Keras (but will be stub if not found)
        assert model.model_type == "stub"  # No real file

    def test_tflite_detection(self):
        """Test that .tflite files are detected."""
        model = LipReadingModel(model_path="test_model.tflite")

        assert model.model_type == "stub"  # No real file

    def test_onnx_detection(self):
        """Test that .onnx files are detected."""
        model = LipReadingModel(model_path="test_model.onnx")

        assert model.model_type == "stub"  # No real file


def test_predict_stub_output_format():
    """Test the format of stub predictions."""
    model = LipReadingModel(model_path=None)

    sequence = np.random.randn(20, 56).astype(np.float32)
    transcript, confidence = model.predict(sequence)

    # Transcript should be lowercase words separated by spaces
    words = transcript.split()
    assert len(words) >= 2
    assert all(word.islower() for word in words)

    # Confidence should be float in [0, 1]
    assert isinstance(confidence, float)
    assert 0.0 <= confidence <= 1.0


def test_batch_processing():
    """Test prediction with batch of sequences."""
    model = LipReadingModel(model_path=None)

    # Batch of 4 sequences
    batch = np.random.randn(4, 20, 56).astype(np.float32)

    # Model processes first sequence in batch
    transcript, confidence = model.predict(batch)

    assert isinstance(transcript, str)
    assert isinstance(confidence, float)


def test_empty_sequence():
    """Test prediction with empty/minimal sequence."""
    model = LipReadingModel(model_path=None)

    # Very short sequence
    sequence = np.random.randn(1, 56).astype(np.float32)

    transcript, confidence = model.predict(sequence)

    # Should still return valid output
    assert isinstance(transcript, str)
    assert isinstance(confidence, float)


@pytest.mark.parametrize("feature_dim", [28, 56, 112])
def test_different_feature_dimensions(feature_dim):
    """Test model with different feature dimensions."""
    model = LipReadingModel(model_path=None)

    sequence = np.random.randn(20, feature_dim).astype(np.float32)
    transcript, confidence = model.predict(sequence)

    # Should work with any feature dimension
    assert isinstance(transcript, str)
    assert isinstance(confidence, float)
