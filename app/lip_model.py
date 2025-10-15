"""
Lip reading model wrapper with support for multiple formats.

This module provides a unified interface for lip reading inference,
supporting Keras/TensorFlow (.h5), TFLite (.tflite), and ONNX (.onnx) models.

TODO: Replace the stub model with a real trained model.

To train a real lipreading model:
1. Download a dataset like LRS3 or LRW:
   - LRS3: https://www.robots.ox.ac.uk/~vgg/data/lip_reading/lrs3.html
   - LRW: https://www.robots.ox.ac.uk/~vgg/data/lip_reading/lrw1.html

2. Preprocess the data to extract lip landmarks using MediaPipe

3. Train a sequence model (LSTM/GRU/Transformer) with CTC loss:
   - Input: Sequence of lip feature vectors (shape: [batch, time, features])
   - Output: Character probabilities or word predictions

4. Convert to TFLite or ONNX for faster inference:
   - TFLite: Use convert_to_tflite() function below
   - ONNX: Use tf2onnx converter

5. Place the model file in the path specified by LIP_MODEL_PATH config
"""

import logging
import os
from typing import Tuple, Optional
from pathlib import Path

import numpy as np

logger = logging.getLogger("lip-backend")


class LipReadingModel:
    """
    Wrapper for lip reading inference models.

    Supports multiple model formats:
    - Keras/TensorFlow (.h5)
    - TensorFlow Lite (.tflite)
    - ONNX (.onnx)
    - Stub mode (no model file)
    """

    def __init__(self, model_path: Optional[str] = None):
        """
        Initialize the model wrapper.

        Args:
            model_path: Path to model file. If None or file doesn't exist,
                       uses stub mode with placeholder predictions.
        """
        self.model_path = model_path
        self.model = None
        self.model_type = None
        self.interpreter = None  # For TFLite
        self.session = None  # For ONNX

        if model_path and os.path.exists(model_path):
            self._load_model(model_path)
        else:
            logger.warning(
                f"Model file not found at '{model_path}'. "
                "Using stub mode with placeholder predictions."
            )
            self.model_type = "stub"

    def _load_model(self, model_path: str) -> None:
        """
        Load the model based on file extension.

        Args:
            model_path: Path to the model file
        """
        path = Path(model_path)
        extension = path.suffix.lower()

        try:
            if extension == ".h5":
                self._load_keras_model(model_path)
            elif extension == ".tflite":
                self._load_tflite_model(model_path)
            elif extension == ".onnx":
                self._load_onnx_model(model_path)
            else:
                logger.error(f"Unsupported model format: {extension}")
                self.model_type = "stub"
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            self.model_type = "stub"

    def _load_keras_model(self, model_path: str) -> None:
        """Load Keras/TensorFlow model from .h5 file."""
        try:
            import tensorflow as tf

            self.model = tf.keras.models.load_model(model_path)
            self.model_type = "keras"
            logger.info(f"Loaded Keras model from {model_path}")
            logger.info(f"Model input shape: {self.model.input_shape}")
            logger.info(f"Model output shape: {self.model.output_shape}")
        except ImportError:
            logger.error("TensorFlow not installed. Cannot load Keras model.")
            self.model_type = "stub"
        except Exception as e:
            logger.error(f"Error loading Keras model: {e}")
            self.model_type = "stub"

    def _load_tflite_model(self, model_path: str) -> None:
        """Load TensorFlow Lite model from .tflite file."""
        try:
            import tensorflow as tf

            self.interpreter = tf.lite.Interpreter(model_path=model_path)
            self.interpreter.allocate_tensors()

            # Get input and output details
            self.input_details = self.interpreter.get_input_details()
            self.output_details = self.interpreter.get_output_details()

            self.model_type = "tflite"
            logger.info(f"Loaded TFLite model from {model_path}")
            logger.info(f"Input shape: {self.input_details[0]['shape']}")
            logger.info(f"Output shape: {self.output_details[0]['shape']}")
        except ImportError:
            logger.error("TensorFlow Lite not available. Cannot load TFLite model.")
            self.model_type = "stub"
        except Exception as e:
            logger.error(f"Error loading TFLite model: {e}")
            self.model_type = "stub"

    def _load_onnx_model(self, model_path: str) -> None:
        """Load ONNX model from .onnx file."""
        try:
            import onnxruntime as ort

            self.session = ort.InferenceSession(
                model_path,
                providers=['CPUExecutionProvider']
            )
            self.model_type = "onnx"

            # Get input/output info
            input_name = self.session.get_inputs()[0].name
            input_shape = self.session.get_inputs()[0].shape

            logger.info(f"Loaded ONNX model from {model_path}")
            logger.info(f"Input name: {input_name}, shape: {input_shape}")
        except ImportError:
            logger.error("ONNX Runtime not installed. Cannot load ONNX model.")
            self.model_type = "stub"
        except Exception as e:
            logger.error(f"Error loading ONNX model: {e}")
            self.model_type = "stub"

    def predict(self, sequence: np.ndarray) -> Tuple[str, float]:
        """
        Perform inference on a sequence of lip features.

        Args:
            sequence: Array of shape (time_steps, feature_dim) or
                     (batch_size, time_steps, feature_dim)

        Returns:
            Tuple of (transcript, confidence):
                - transcript: Predicted text string
                - confidence: Confidence score [0, 1]
        """
        # Ensure batch dimension
        if sequence.ndim == 2:
            sequence = np.expand_dims(sequence, axis=0)

        if self.model_type == "keras":
            return self._predict_keras(sequence)
        elif self.model_type == "tflite":
            return self._predict_tflite(sequence)
        elif self.model_type == "onnx":
            return self._predict_onnx(sequence)
        else:
            return self._predict_stub(sequence)

    def _predict_keras(self, sequence: np.ndarray) -> Tuple[str, float]:
        """Keras model inference."""
        try:
            predictions = self.model.predict(sequence, verbose=0)

            # TODO: Decode predictions based on your model's output format
            # This is a placeholder for CTC decoding or character mapping

            # Example: If output is character probabilities
            # predicted_indices = np.argmax(predictions, axis=-1)
            # transcript = decode_ctc(predicted_indices, char_map)

            transcript = "keras model output"
            confidence = float(np.mean(predictions))

            return transcript, confidence
        except Exception as e:
            logger.error(f"Keras prediction error: {e}")
            return self._predict_stub(sequence)

    def _predict_tflite(self, sequence: np.ndarray) -> Tuple[str, float]:
        """TFLite model inference."""
        try:
            # Set input tensor
            self.interpreter.set_tensor(
                self.input_details[0]['index'],
                sequence.astype(np.float32)
            )

            # Run inference
            self.interpreter.invoke()

            # Get output tensor
            predictions = self.interpreter.get_tensor(self.output_details[0]['index'])

            # TODO: Decode predictions
            transcript = "tflite model output"
            confidence = float(np.mean(predictions))

            return transcript, confidence
        except Exception as e:
            logger.error(f"TFLite prediction error: {e}")
            return self._predict_stub(sequence)

    def _predict_onnx(self, sequence: np.ndarray) -> Tuple[str, float]:
        """ONNX model inference."""
        try:
            input_name = self.session.get_inputs()[0].name
            output_name = self.session.get_outputs()[0].name

            predictions = self.session.run(
                [output_name],
                {input_name: sequence.astype(np.float32)}
            )[0]

            # TODO: Decode predictions
            transcript = "onnx model output"
            confidence = float(np.mean(predictions))

            return transcript, confidence
        except Exception as e:
            logger.error(f"ONNX prediction error: {e}")
            return self._predict_stub(sequence)

    def _predict_stub(self, sequence: np.ndarray) -> Tuple[str, float]:
        """
        Stub prediction for demo/testing.

        Returns deterministic placeholder text based on sequence properties.
        """
        # Generate deterministic placeholder based on sequence statistics
        mean_val = float(np.mean(sequence))
        std_val = float(np.std(sequence))

        # Simple deterministic mapping to words
        word_pool = [
            "hello", "world", "test", "demo", "speech",
            "recognition", "system", "working", "correctly", "now"
        ]

        # Use sequence statistics to select words deterministically
        word_idx = int(abs(mean_val * 100)) % len(word_pool)
        num_words = max(2, int(abs(std_val * 10)) % 5)

        words = [word_pool[(word_idx + i) % len(word_pool)] for i in range(num_words)]
        transcript = " ".join(words)

        confidence = min(0.95, max(0.6, 0.8 + std_val * 0.1))

        logger.debug(f"Stub prediction: '{transcript}' (confidence: {confidence:.2f})")

        return transcript, confidence


def convert_to_tflite(
    keras_model_path: str,
    output_path: str,
    quantize: bool = True
) -> None:
    """
    Convert a Keras model to TensorFlow Lite format for faster inference.

    This function is a helper for model optimization. Use it after training
    your lip reading model to create a more efficient inference version.

    Args:
        keras_model_path: Path to the .h5 Keras model
        output_path: Path to save the .tflite model
        quantize: Whether to apply dynamic range quantization

    Example:
        >>> convert_to_tflite("models/lipread.h5", "models/lipread.tflite")
    """
    try:
        import tensorflow as tf

        # Load the Keras model
        model = tf.keras.models.load_model(keras_model_path)

        # Create converter
        converter = tf.lite.TFLiteConverter.from_keras_model(model)

        # Apply optimizations
        if quantize:
            converter.optimizations = [tf.lite.Optimize.DEFAULT]
            logger.info("Applying dynamic range quantization")

        # Convert
        tflite_model = converter.convert()

        # Save
        with open(output_path, "wb") as f:
            f.write(tflite_model)

        logger.info(f"TFLite model saved to {output_path}")

        # Compare sizes
        original_size = os.path.getsize(keras_model_path) / (1024 * 1024)
        tflite_size = os.path.getsize(output_path) / (1024 * 1024)

        logger.info(f"Original size: {original_size:.2f} MB")
        logger.info(f"TFLite size: {tflite_size:.2f} MB")
        logger.info(f"Size reduction: {(1 - tflite_size/original_size)*100:.1f}%")

    except Exception as e:
        logger.error(f"TFLite conversion failed: {e}")
        raise


def convert_to_onnx(
    keras_model_path: str,
    output_path: str,
    opset_version: int = 13
) -> None:
    """
    Convert a Keras model to ONNX format.

    Requires tf2onnx package: pip install tf2onnx

    Args:
        keras_model_path: Path to the .h5 Keras model
        output_path: Path to save the .onnx model
        opset_version: ONNX opset version

    Example:
        >>> convert_to_onnx("models/lipread.h5", "models/lipread.onnx")
    """
    try:
        import tensorflow as tf
        import tf2onnx

        # Load the Keras model
        model = tf.keras.models.load_model(keras_model_path)

        # Convert to ONNX
        model_proto, _ = tf2onnx.convert.from_keras(
            model,
            opset=opset_version,
            output_path=output_path
        )

        logger.info(f"ONNX model saved to {output_path}")

    except ImportError:
        logger.error("tf2onnx not installed. Install with: pip install tf2onnx")
        raise
    except Exception as e:
        logger.error(f"ONNX conversion failed: {e}")
        raise
