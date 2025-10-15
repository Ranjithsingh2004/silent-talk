"""
Lip feature extraction using MediaPipe FaceMesh.

This module extracts normalized lip landmark features from video frames.
Lip landmarks are normalized relative to the lip bounding box and flattened
into a fixed-length feature vector for model input.
"""

import logging
from typing import Optional, Tuple
import numpy as np
import cv2

try:
    import mediapipe as mp
    MEDIAPIPE_AVAILABLE = True
except ImportError:
    MEDIAPIPE_AVAILABLE = False
    mp = None

try:
    import face_alignment
    FACE_ALIGNMENT_AVAILABLE = True
except ImportError:
    FACE_ALIGNMENT_AVAILABLE = False
    face_alignment = None

logger = logging.getLogger("lip-backend")


class LipExtractor:
    """
    Extract lip landmarks from video frames using MediaPipe FaceMesh.

    MediaPipe FaceMesh provides 468 facial landmarks. This extractor focuses
    on the lip region landmarks and normalizes them for consistent model input.

    Lip landmark indices (from MediaPipe FaceMesh):
    - Outer lip: [61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291, 185]
    - Inner lip: [78, 191, 80, 81, 82, 13, 312, 311, 310, 415, 308, 324]
    - Additional key points: [0, 267, 269, 270, 409, 291, 375, 321, 405, 314, 17, 84, 181, 91, 146, 61, 185]

    Total landmarks used: 20 outer + inner lip points → 40 coordinates (x, y)
    """

    # MediaPipe lip landmark indices
    OUTER_LIP_INDICES = [61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291, 185]
    INNER_LIP_INDICES = [78, 191, 80, 81, 82, 13, 312, 311, 310, 415, 308, 324]

    # Additional landmarks for better context (corners and key points)
    ADDITIONAL_LIP_INDICES = [39, 37, 267, 269]  # Lip corners

    def __init__(
        self,
        min_detection_confidence: float = 0.5,
        min_tracking_confidence: float = 0.5,
        static_image_mode: bool = False
    ):
        """
        Initialize the lip extractor with MediaPipe FaceMesh.

        Args:
            min_detection_confidence: Minimum confidence for face detection
            min_tracking_confidence: Minimum confidence for landmark tracking
            static_image_mode: Whether to treat each frame as independent
        """
        if not MEDIAPIPE_AVAILABLE:
            raise ImportError("MediaPipe not available. Use MockLipExtractor instead.")

        self.mp_face_mesh = mp.solutions.face_mesh
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            static_image_mode=static_image_mode,
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=min_detection_confidence,
            min_tracking_confidence=min_tracking_confidence
        )

        # Combine all lip landmark indices
        self.lip_indices = (
            self.OUTER_LIP_INDICES +
            self.INNER_LIP_INDICES +
            self.ADDITIONAL_LIP_INDICES
        )

        # Feature vector size: len(lip_indices) * 2 (x, y coordinates)
        self.feature_size = len(self.lip_indices) * 2

        logger.info(
            f"LipExtractor initialized with {len(self.lip_indices)} landmarks, "
            f"feature size: {self.feature_size}"
        )

    def extract_features(
        self,
        image: np.ndarray,
        return_visualization: bool = False
    ) -> Tuple[Optional[np.ndarray], Optional[np.ndarray]]:
        """
        Extract normalized lip features from a single frame.

        Args:
            image: Input image as numpy array (BGR format from OpenCV)
            return_visualization: If True, return annotated image

        Returns:
            Tuple of (features, visualization):
                - features: Normalized lip feature vector (float32), shape (feature_size,)
                           Returns None if no face detected
                - visualization: Annotated image (optional), None if not requested
        """
        # Convert BGR to RGB for MediaPipe
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

        # Process the image
        results = self.face_mesh.process(image_rgb)

        if not results.multi_face_landmarks:
            logger.debug("No face detected in frame")
            return None, None

        # Get the first face landmarks
        face_landmarks = results.multi_face_landmarks[0]

        # Extract lip landmarks
        h, w = image.shape[:2]
        lip_points = []

        for idx in self.lip_indices:
            landmark = face_landmarks.landmark[idx]
            lip_points.append([landmark.x, landmark.y])

        lip_points = np.array(lip_points, dtype=np.float32)

        # Normalize landmarks relative to lip bounding box
        normalized_features = self._normalize_landmarks(lip_points)

        # Prepare visualization if requested
        visualization = None
        if return_visualization:
            visualization = self._draw_lip_landmarks(image.copy(), lip_points, w, h)

        return normalized_features, visualization

    def _normalize_landmarks(self, landmarks: np.ndarray) -> np.ndarray:
        """
        Normalize landmarks relative to their bounding box.

        This makes the features translation and scale invariant.

        Args:
            landmarks: Array of shape (N, 2) with x, y coordinates in [0, 1]

        Returns:
            Normalized and flattened feature vector of shape (N*2,)
        """
        # Calculate bounding box
        min_x, min_y = landmarks.min(axis=0)
        max_x, max_y = landmarks.max(axis=0)

        # Calculate center and scale
        center_x = (min_x + max_x) / 2
        center_y = (min_y + max_y) / 2
        scale = max(max_x - min_x, max_y - min_y)

        # Avoid division by zero
        if scale < 1e-6:
            scale = 1.0

        # Normalize: center at origin and scale to [-1, 1]
        normalized = landmarks.copy()
        normalized[:, 0] = (normalized[:, 0] - center_x) / scale
        normalized[:, 1] = (normalized[:, 1] - center_y) / scale

        # Flatten to 1D vector
        return normalized.flatten().astype(np.float32)

    def _draw_lip_landmarks(
        self,
        image: np.ndarray,
        lip_points: np.ndarray,
        width: int,
        height: int
    ) -> np.ndarray:
        """
        Draw lip landmarks on the image for visualization.

        Args:
            image: Original image
            lip_points: Lip landmark points (normalized coordinates)
            width: Image width
            height: Image height

        Returns:
            Annotated image
        """
        # Convert normalized coordinates to pixel coordinates
        pixel_points = lip_points.copy()
        pixel_points[:, 0] *= width
        pixel_points[:, 1] *= height
        pixel_points = pixel_points.astype(np.int32)

        # Draw outer lip
        outer_points = pixel_points[:len(self.OUTER_LIP_INDICES)]
        cv2.polylines(image, [outer_points], True, (0, 255, 0), 2)

        # Draw inner lip
        start_idx = len(self.OUTER_LIP_INDICES)
        end_idx = start_idx + len(self.INNER_LIP_INDICES)
        inner_points = pixel_points[start_idx:end_idx]
        cv2.polylines(image, [inner_points], True, (0, 255, 255), 2)

        # Draw all points
        for point in pixel_points:
            cv2.circle(image, tuple(point), 2, (255, 0, 0), -1)

        return image

    def get_feature_size(self) -> int:
        """Return the size of the feature vector."""
        return self.feature_size

    def close(self):
        """Release MediaPipe resources."""
        if hasattr(self, 'face_mesh') and self.face_mesh:
            self.face_mesh.close()
            logger.info("LipExtractor closed")


class RealLipExtractor:
    """
    Real lip extractor using face-alignment library (works on Python 3.13).

    Uses 68 facial landmarks from dlib-style detection.
    Lip landmarks indices (0-67):
    - Outer lip: 48-59 (12 points)
    - Inner lip: 60-67 (8 points)
    Total: 20 lip landmarks → 40 features (x, y)
    """

    # Lip landmark indices for 68-point face model
    OUTER_LIP_INDICES = list(range(48, 60))  # 48-59
    INNER_LIP_INDICES = list(range(60, 68))  # 60-67

    def __init__(self, device='cpu'):
        """
        Initialize face-alignment based lip extractor.

        Args:
            device: 'cpu' or 'cuda' for GPU acceleration
        """
        if not FACE_ALIGNMENT_AVAILABLE:
            raise ImportError("face-alignment not available. Install with: pip install face-alignment")

        logger.info(f"Initializing RealLipExtractor with face-alignment on {device}...")
        self.fa = face_alignment.FaceAlignment(
            face_alignment.LandmarksType.TWO_D,
            device=device,
            flip_input=False
        )

        self.lip_indices = self.OUTER_LIP_INDICES + self.INNER_LIP_INDICES
        self.feature_size = len(self.lip_indices) * 2

        logger.info(
            f"RealLipExtractor initialized with {len(self.lip_indices)} landmarks, "
            f"feature size: {self.feature_size}"
        )

    def extract_features(
        self,
        image: np.ndarray,
        return_visualization: bool = False
    ) -> Tuple[Optional[np.ndarray], Optional[np.ndarray]]:
        """
        Extract lip features from image using face-alignment.

        Args:
            image: BGR image from OpenCV
            return_visualization: If True, return annotated image

        Returns:
            Tuple of (features, visualization)
        """
        try:
            # Convert BGR to RGB
            image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

            # Detect landmarks
            landmarks = self.fa.get_landmarks(image_rgb)

            if landmarks is None or len(landmarks) == 0:
                logger.debug("No face detected in frame")
                return None, None

            # Get first face
            face_landmarks = landmarks[0]  # Shape: (68, 2)

            # Extract lip landmarks
            lip_points = face_landmarks[self.lip_indices]  # Shape: (20, 2)

            # Normalize landmarks
            h, w = image.shape[:2]
            normalized_lip = lip_points.copy()
            normalized_lip[:, 0] /= w  # Normalize x to [0, 1]
            normalized_lip[:, 1] /= h  # Normalize y to [0, 1]

            # Further normalize relative to bounding box
            normalized_features = self._normalize_landmarks(normalized_lip)

            # Visualization
            visualization = None
            if return_visualization:
                visualization = self._draw_lip_landmarks(image.copy(), lip_points)

            return normalized_features, visualization

        except Exception as e:
            logger.error(f"Error in lip extraction: {e}")
            return None, None

    def _normalize_landmarks(self, landmarks: np.ndarray) -> np.ndarray:
        """
        Normalize landmarks relative to lip bounding box.

        Args:
            landmarks: Array of shape (N, 2) with normalized x, y coordinates

        Returns:
            Flattened normalized features
        """
        # Calculate bounding box
        min_x, min_y = landmarks.min(axis=0)
        max_x, max_y = landmarks.max(axis=0)

        # Calculate center and scale
        center_x = (min_x + max_x) / 2
        center_y = (min_y + max_y) / 2
        scale = max(max_x - min_x, max_y - min_y)

        # Avoid division by zero
        if scale < 1e-6:
            scale = 1.0

        # Normalize: center at origin and scale to [-1, 1]
        normalized = landmarks.copy()
        normalized[:, 0] = (normalized[:, 0] - center_x) / scale
        normalized[:, 1] = (normalized[:, 1] - center_y) / scale

        return normalized.flatten().astype(np.float32)

    def _draw_lip_landmarks(self, image: np.ndarray, lip_points: np.ndarray) -> np.ndarray:
        """
        Draw lip landmarks on image.

        Args:
            image: Original image
            lip_points: Lip landmark points in pixel coordinates

        Returns:
            Annotated image
        """
        lip_points = lip_points.astype(np.int32)

        # Draw outer lip
        outer_points = lip_points[:len(self.OUTER_LIP_INDICES)]
        cv2.polylines(image, [outer_points], True, (0, 255, 0), 2)

        # Draw inner lip
        inner_points = lip_points[len(self.OUTER_LIP_INDICES):]
        cv2.polylines(image, [inner_points], True, (0, 255, 255), 2)

        # Draw points
        for point in lip_points:
            cv2.circle(image, tuple(point), 2, (255, 0, 0), -1)

        return image

    def get_feature_size(self) -> int:
        """Return feature vector size."""
        return self.feature_size

    def close(self):
        """Cleanup resources."""
        logger.info("RealLipExtractor closed")


class MockLipExtractor(LipExtractor):
    """
    Mock lip extractor for testing purposes.
    Returns deterministic feature vectors without requiring MediaPipe or camera.
    """

    def __init__(self, feature_size: int = 56):
        """
        Initialize mock extractor.

        Args:
            feature_size: Size of the feature vector to return
        """
        # Skip MediaPipe initialization
        self.feature_size = feature_size
        self.call_count = 0
        logger.info(f"MockLipExtractor initialized with feature size: {feature_size}")

    def extract_features(
        self,
        image: np.ndarray,
        return_visualization: bool = False
    ) -> Tuple[Optional[np.ndarray], Optional[np.ndarray]]:
        """
        Return deterministic mock features.

        Args:
            image: Input image (shape used for validation only)
            return_visualization: Ignored in mock

        Returns:
            Tuple of (features, None)
        """
        self.call_count += 1

        # Create deterministic features based on call count
        # This simulates varying lip movements
        phase = self.call_count * 0.1
        features = np.sin(np.linspace(0, 2 * np.pi, self.feature_size) + phase)

        return features.astype(np.float32), None

    def close(self):
        """No-op for mock."""
        logger.info("MockLipExtractor closed")
