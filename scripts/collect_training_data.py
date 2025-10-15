"""
Data collection script for lip reading model training.

IMPORTANT: This script is for collecting training data from CONSENTING participants only.
Always obtain explicit informed consent before recording.

Usage:
    python scripts/collect_training_data.py --output data/training --participant-id P001

Features:
- Explicit consent workflow with recorded acknowledgment
- Records webcam video and extracts lip landmarks
- Allows user to annotate spoken text for each recording
- Saves landmark sequences and transcripts for model training
- Includes metadata (timestamp, participant ID, consent record)
"""

import argparse
import json
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

import cv2
import numpy as np

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.lip_extractor import LipExtractor

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("data-collector")


class DataCollector:
    """Collect lip reading training data with consent management."""

    def __init__(self, output_dir: str, participant_id: str):
        """
        Initialize data collector.

        Args:
            output_dir: Directory to save collected data
            participant_id: Unique identifier for participant
        """
        self.output_dir = Path(output_dir)
        self.participant_id = participant_id
        self.participant_dir = self.output_dir / participant_id

        # Create directories
        self.participant_dir.mkdir(parents=True, exist_ok=True)
        (self.participant_dir / "videos").mkdir(exist_ok=True)
        (self.participant_dir / "landmarks").mkdir(exist_ok=True)

        # Initialize lip extractor
        self.extractor = LipExtractor()

        # Session metadata
        self.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.recordings = []

        logger.info(f"Data collector initialized for participant {participant_id}")
        logger.info(f"Session ID: {self.session_id}")

    def obtain_consent(self) -> bool:
        """
        Display consent form and obtain explicit consent.

        Returns:
            True if consent given, False otherwise
        """
        print("\n" + "=" * 70)
        print("INFORMED CONSENT FOR LIP READING DATA COLLECTION")
        print("=" * 70)
        print("\nPurpose:")
        print("  This data collection is for training a lip reading AI model for")
        print("  research and educational purposes.")
        print("\nWhat will be recorded:")
        print("  - Video of your face while speaking prompted phrases")
        print("  - Lip movement landmarks extracted from the video")
        print("  - Text transcripts of what you speak")
        print("\nData usage:")
        print("  - Data will be used solely for training lip reading models")
        print("  - Data will be stored securely and may be shared with researchers")
        print("  - You can request deletion of your data at any time")
        print("\nYour rights:")
        print("  - You can stop at any time without penalty")
        print("  - You can skip any phrase you're uncomfortable saying")
        print("  - You can review and delete recordings during this session")
        print("\nPrivacy:")
        print("  - Your participant ID will be anonymized in published results")
        print("  - Video files are for landmark extraction and may be deleted after")
        print("=" * 70)

        while True:
            response = input("\nDo you consent to participate? (yes/no): ").strip().lower()

            if response == 'yes':
                # Record consent
                consent_record = {
                    "participant_id": self.participant_id,
                    "session_id": self.session_id,
                    "timestamp": datetime.now().isoformat(),
                    "consent_given": True,
                    "consent_text": "Explicit verbal consent obtained"
                }

                consent_file = self.participant_dir / f"consent_{self.session_id}.json"
                with open(consent_file, 'w') as f:
                    json.dump(consent_record, f, indent=2)

                print("\n✓ Consent recorded. Thank you for participating!")
                logger.info(f"Consent obtained and recorded: {consent_file}")
                return True

            elif response == 'no':
                print("\nConsent declined. No data will be collected.")
                return False

            else:
                print("Please answer 'yes' or 'no'")

    def record_sequence(self, phrase: str, duration: int = 5) -> Optional[dict]:
        """
        Record a single sequence of lip movements.

        Args:
            phrase: The phrase participant should speak
            duration: Recording duration in seconds

        Returns:
            Recording metadata or None if failed
        """
        print(f"\n📹 Preparing to record: '{phrase}'")
        print(f"Duration: {duration} seconds")
        input("Press ENTER when ready to start recording...")

        # Open camera
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            logger.error("Failed to open camera")
            return None

        # Recording parameters
        fps = 25
        frame_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        frame_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

        # Output video file
        recording_id = f"{self.session_id}_{len(self.recordings):03d}"
        video_path = self.participant_dir / "videos" / f"{recording_id}.mp4"

        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(str(video_path), fourcc, fps, (frame_width, frame_height))

        # Collect landmarks
        landmarks_sequence = []
        frame_count = 0
        max_frames = fps * duration

        print("\n🔴 RECORDING... Speak now!")

        while frame_count < max_frames:
            ret, frame = cap.read()
            if not ret:
                break

            # Extract landmarks
            features, viz_frame = self.extractor.extract_features(
                frame,
                return_visualization=True
            )

            if features is not None:
                landmarks_sequence.append(features.tolist())

            # Save video frame
            out.write(frame)

            # Display with visualization
            display_frame = viz_frame if viz_frame is not None else frame
            cv2.putText(
                display_frame,
                f"Speaking: {phrase}",
                (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 0),
                2
            )
            cv2.putText(
                display_frame,
                f"Frame {frame_count}/{max_frames}",
                (10, 60),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (255, 255, 255),
                1
            )
            cv2.imshow('Recording', display_frame)

            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

            frame_count += 1

        # Cleanup
        cap.release()
        out.release()
        cv2.destroyAllWindows()

        print(f"✓ Recording complete! {frame_count} frames captured")
        print(f"  Landmarks extracted: {len(landmarks_sequence)} frames")

        # Save landmarks
        landmarks_path = self.participant_dir / "landmarks" / f"{recording_id}.npy"
        np.save(landmarks_path, np.array(landmarks_sequence))

        # Recording metadata
        metadata = {
            "recording_id": recording_id,
            "participant_id": self.participant_id,
            "session_id": self.session_id,
            "phrase": phrase,
            "timestamp": datetime.now().isoformat(),
            "duration": duration,
            "frames_captured": frame_count,
            "landmarks_extracted": len(landmarks_sequence),
            "video_path": str(video_path),
            "landmarks_path": str(landmarks_path),
            "fps": fps
        }

        return metadata

    def run_collection_session(self, phrases: list[str]):
        """
        Run a complete data collection session.

        Args:
            phrases: List of phrases to record
        """
        # Obtain consent
        if not self.obtain_consent():
            logger.info("Session terminated - consent not given")
            return

        print(f"\n📋 Session plan: {len(phrases)} phrases to record")
        print("You can skip any phrase by typing 'skip' when prompted")
        print("Type 'quit' at any time to end the session")

        for i, phrase in enumerate(phrases, 1):
            print(f"\n--- Phrase {i}/{len(phrases)} ---")

            action = input(f"Record '{phrase}'? (yes/skip/quit): ").strip().lower()

            if action == 'quit':
                print("\nSession ended by participant")
                break
            elif action == 'skip':
                print("Skipped")
                continue

            # Record
            metadata = self.record_sequence(phrase, duration=5)

            if metadata:
                self.recordings.append(metadata)
                print(f"✓ Recording saved: {metadata['recording_id']}")

        # Save session summary
        self.save_session_summary()

        print(f"\n✅ Session complete!")
        print(f"Total recordings: {len(self.recordings)}")
        print(f"Data saved to: {self.participant_dir}")

    def save_session_summary(self):
        """Save session summary with all recordings."""
        summary = {
            "participant_id": self.participant_id,
            "session_id": self.session_id,
            "timestamp": datetime.now().isoformat(),
            "total_recordings": len(self.recordings),
            "recordings": self.recordings
        }

        summary_path = self.participant_dir / f"session_{self.session_id}.json"
        with open(summary_path, 'w') as f:
            json.dump(summary, f, indent=2)

        logger.info(f"Session summary saved: {summary_path}")

    def cleanup(self):
        """Clean up resources."""
        self.extractor.close()


# Sample phrases for recording (modify as needed)
DEFAULT_PHRASES = [
    "hello world",
    "how are you",
    "good morning",
    "thank you",
    "please help me",
    "what is your name",
    "I need assistance",
    "can you hear me",
    "this is a test",
    "machine learning is amazing"
]


def main():
    parser = argparse.ArgumentParser(
        description="Collect lip reading training data with consent"
    )
    parser.add_argument(
        "--output",
        default="data/training",
        help="Output directory for collected data"
    )
    parser.add_argument(
        "--participant-id",
        required=True,
        help="Unique participant identifier (e.g., P001)"
    )
    parser.add_argument(
        "--phrases",
        nargs="+",
        help="Custom phrases to record (overrides default)"
    )

    args = parser.parse_args()

    phrases = args.phrases if args.phrases else DEFAULT_PHRASES

    collector = DataCollector(args.output, args.participant_id)

    try:
        collector.run_collection_session(phrases)
    except KeyboardInterrupt:
        print("\n\nSession interrupted by user")
    finally:
        collector.cleanup()


if __name__ == "__main__":
    main()
