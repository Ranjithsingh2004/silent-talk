"""
FastAPI main application for real-time lip reading.

This is the entry point for the lip reading backend service.
Provides WebSocket endpoint for real-time processing and REST endpoints
for health checks and metrics.
"""

import asyncio
import base64
import io
import logging
import time
from contextlib import asynccontextmanager
from typing import Dict, Optional

import numpy as np
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image
from pythonjsonlogger import jsonlogger

from .config import settings
try:
    from .lip_extractor import LipExtractor
except ImportError:
    # MediaPipe not available, use mock
    from .lip_extractor import MockLipExtractor as LipExtractor
from .lip_model import LipReadingModel
from .llm_refiner import create_refiner
from .sequence_buffer import SequenceBuffer
try:
    from .tts import get_tts_engine, close_tts_engine
except Exception:
    # TTS not available
    get_tts_engine = lambda: None
    close_tts_engine = lambda: None

# Configure logging
logger = logging.getLogger("lip-backend")
logger.setLevel(settings.log_level)

# JSON formatter for structured logging
logHandler = logging.StreamHandler()
formatter = jsonlogger.JsonFormatter(
    fmt='%(asctime)s %(name)s %(levelname)s %(message)s'
)
logHandler.setFormatter(formatter)
logger.addHandler(logHandler)

# Global resources
lip_extractor: Optional[LipExtractor] = None
lip_model: Optional[LipReadingModel] = None
transcript_refiner = None
tts_engine = None

# Metrics tracking
metrics = {
    "total_connections": 0,
    "active_connections": 0,
    "frames_processed": 0,
    "transcripts_generated": 0,
    "errors": 0,
    "start_time": time.time()
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager for startup and shutdown.

    Initializes and cleans up resources like MediaPipe, models, and TTS.
    """
    global lip_extractor, lip_model, transcript_refiner, tts_engine

    logger.info("Starting Lip Reading Backend...")
    logger.info(f"Configuration: {settings.model_dump()}")

    # Initialize lip extractor
    try:
        # Try RealLipExtractor first (face-alignment based)
        from .lip_extractor import RealLipExtractor
        lip_extractor = RealLipExtractor(device='cpu')
        logger.info("RealLipExtractor initialized (face-alignment)")
    except Exception as e:
        logger.warning(f"RealLipExtractor not available: {e}")
        try:
            # Fallback to MediaPipe-based extractor
            lip_extractor = LipExtractor()
            logger.info("LipExtractor initialized (MediaPipe)")
        except Exception as e2:
            logger.error(f"MediaPipe extractor not available: {e2}")
            # Final fallback to Mock
            try:
                from .lip_extractor import MockLipExtractor
                lip_extractor = MockLipExtractor()
                logger.info("Using MockLipExtractor as fallback")
            except Exception as mock_error:
                logger.error(f"Failed to initialize MockLipExtractor: {mock_error}")
                lip_extractor = None

    # Initialize lip reading model
    try:
        lip_model = LipReadingModel(settings.lip_model_path)
        logger.info("Lip reading model loaded")
    except Exception as e:
        logger.error(f"Failed to load model: {e}")
        lip_model = None

    # Initialize transcript refiner
    try:
        transcript_refiner = create_refiner()
        logger.info("Transcript refiner initialized")
    except Exception as e:
        logger.error(f"Failed to initialize refiner: {e}")
        transcript_refiner = None

    # Initialize TTS engine
    try:
        tts_engine = get_tts_engine()
        logger.info("TTS engine initialized")
    except Exception as e:
        logger.error(f"Failed to initialize TTS: {e}")
        tts_engine = None

    logger.info("Application startup complete")

    yield  # Application runs here

    # Shutdown
    logger.info("Shutting down application...")

    if lip_extractor:
        lip_extractor.close()

    if tts_engine:
        close_tts_engine()

    logger.info("Application shutdown complete")


# Create FastAPI application
app = FastAPI(
    title="Lip Reading Backend",
    description="Real-time lip movement to text conversion with ethical defaults",
    version="1.0.0",
    lifespan=lifespan
)

# Mount static files for sample client
try:
    app.mount("/client", StaticFiles(directory="sample_client", html=True), name="client")
except Exception as e:
    logger.warning(f"Could not mount sample_client directory: {e}")


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "service": "Lip Reading Backend",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "health": "/health",
            "metrics": "/metrics",
            "websocket": "/ws/lip",
            "sample_client": "/client/index.html",
            "protocol_docs": "/docs"
        }
    }


@app.get("/health")
async def health_check():
    """
    Health check endpoint.

    Returns service health status and component availability.
    """
    health_status = {
        "status": "healthy",
        "timestamp": time.time(),
        "components": {
            "lip_extractor": lip_extractor is not None,
            "lip_model": lip_model is not None,
            "transcript_refiner": transcript_refiner is not None,
            "tts_engine": tts_engine is not None and tts_engine.enabled
        },
        "config": {
            "frame_rate": settings.frame_rate,
            "window_seconds": settings.window_seconds,
            "stride_seconds": settings.stride_seconds,
            "external_llm": settings.use_external_llm,
            "cloud_tts": settings.use_cloud_tts
        }
    }

    # Set status to degraded if critical components missing
    if not lip_extractor or not lip_model:
        health_status["status"] = "degraded"

    return health_status


@app.get("/metrics")
async def get_metrics():
    """
    Get service metrics.

    Returns operational metrics and statistics.
    """
    uptime = time.time() - metrics["start_time"]

    return {
        "uptime_seconds": uptime,
        "total_connections": metrics["total_connections"],
        "active_connections": metrics["active_connections"],
        "frames_processed": metrics["frames_processed"],
        "transcripts_generated": metrics["transcripts_generated"],
        "errors": metrics["errors"],
        "frames_per_second": metrics["frames_processed"] / uptime if uptime > 0 else 0,
        "transcripts_per_minute": (metrics["transcripts_generated"] / uptime * 60) if uptime > 0 else 0
    }


@app.websocket("/ws/lip")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for real-time lip reading.

    Accepts video frames, extracts lip features, performs inference,
    and returns transcripts with optional TTS.

    Protocol: See app/ws_protocol.md for details
    """
    await websocket.accept()

    # Update metrics
    metrics["total_connections"] += 1
    metrics["active_connections"] += 1

    # Session state
    session_id = f"session_{metrics['total_connections']}"
    logger.info(f"New WebSocket connection: {session_id}")

    # Create sequence buffer for this session
    buffer = SequenceBuffer(
        window_frames=settings.window_frames,
        stride_frames=settings.stride_frames,
        max_size=settings.buffer_max_size
    )

    # Session config (can be updated by client)
    session_config = {
        "enable_tts": settings.tts_enabled,
        "enable_audio_cache": settings.audio_cache_enabled,
        "processing_active": True
    }

    # Session statistics
    session_stats = {
        "frames_received": 0,
        "transcripts_sent": 0,
        "errors": 0
    }

    try:
        while True:
            # Receive message from client
            data = await websocket.receive_text()

            try:
                import json
                message = json.loads(data)
                msg_type = message.get("type")

                if msg_type == "frame":
                    # Process video frame
                    await handle_frame_message(
                        websocket, message, buffer,
                        session_config, session_stats, session_id
                    )

                elif msg_type == "features":
                    # Process pre-computed features
                    await handle_features_message(
                        websocket, message, buffer,
                        session_config, session_stats, session_id
                    )

                elif msg_type == "control":
                    # Handle control commands
                    await handle_control_message(
                        websocket, message, buffer,
                        session_config, session_stats
                    )

                elif msg_type == "config":
                    # Update session configuration
                    await handle_config_message(
                        websocket, message, session_config
                    )

                else:
                    await send_error(
                        websocket,
                        f"Unknown message type: {msg_type}",
                        recoverable=True
                    )

            except json.JSONDecodeError as e:
                await send_error(
                    websocket,
                    "Invalid JSON",
                    details=str(e),
                    recoverable=True
                )
                session_stats["errors"] += 1

            except Exception as e:
                logger.error(f"Error processing message: {e}", exc_info=True)
                await send_error(
                    websocket,
                    "Processing error",
                    details=str(e),
                    recoverable=True
                )
                session_stats["errors"] += 1

    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected: {session_id}")
    except Exception as e:
        logger.error(f"WebSocket error: {e}", exc_info=True)
    finally:
        metrics["active_connections"] -= 1
        logger.info(
            f"Session {session_id} ended. "
            f"Frames: {session_stats['frames_received']}, "
            f"Transcripts: {session_stats['transcripts_sent']}, "
            f"Errors: {session_stats['errors']}"
        )


async def handle_frame_message(
    websocket: WebSocket,
    message: dict,
    buffer: SequenceBuffer,
    session_config: dict,
    session_stats: dict,
    session_id: str
):
    """
    Process a frame message from the client.

    Extracts lip features and adds to buffer, then checks for ready windows.
    """
    if not session_config["processing_active"]:
        return

    start_time = time.time()

    # Extract frame data
    frame_data = message.get("data")
    timestamp = message.get("timestamp", time.time())

    if not frame_data:
        await send_error(websocket, "Missing frame data", recoverable=True)
        return

    # Decode base64 image
    try:
        image_bytes = base64.b64decode(frame_data)
        image = Image.open(io.BytesIO(image_bytes))
        image_np = np.array(image)

        # Convert RGB to BGR for OpenCV (if needed)
        if len(image_np.shape) == 3 and image_np.shape[2] == 3:
            image_np = image_np[:, :, ::-1]

    except Exception as e:
        await send_error(
            websocket,
            "Failed to decode image",
            details=str(e),
            recoverable=True
        )
        session_stats["errors"] += 1
        return

    # Extract lip features
    if not lip_extractor:
        await send_error(websocket, "Lip extractor not available", recoverable=False)
        return

    features, _ = lip_extractor.extract_features(image_np)

    if features is None:
        # No face detected - this is not necessarily an error
        logger.debug("No face detected in frame")
        return

    # Add features to buffer
    await buffer.append(features, timestamp)

    session_stats["frames_received"] += 1
    metrics["frames_processed"] += 1

    # Check if window is ready for inference
    window = await buffer.pop_ready_window()

    if window:
        await process_window(
            websocket, window, session_config,
            session_stats, start_time
        )


async def handle_features_message(
    websocket: WebSocket,
    message: dict,
    buffer: SequenceBuffer,
    session_config: dict,
    session_stats: dict,
    session_id: str
):
    """
    Process pre-computed features message.

    Advanced usage: client sends features directly.
    """
    if not session_config["processing_active"]:
        return

    start_time = time.time()

    features = message.get("data")
    timestamp = message.get("timestamp", time.time())

    if not features:
        await send_error(websocket, "Missing features data", recoverable=True)
        return

    # Convert to numpy array
    features = np.array(features, dtype=np.float32)

    # Validate feature size
    expected_size = lip_extractor.get_feature_size() if lip_extractor else 56
    if features.shape[0] != expected_size:
        await send_error(
            websocket,
            f"Invalid feature size: expected {expected_size}, got {features.shape[0]}",
            recoverable=True
        )
        return

    # Add to buffer
    await buffer.append(features, timestamp)
    session_stats["frames_received"] += 1
    metrics["frames_processed"] += 1

    # Check for ready window
    window = await buffer.pop_ready_window()

    if window:
        await process_window(
            websocket, window, session_config,
            session_stats, start_time
        )


async def process_window(
    websocket: WebSocket,
    window,
    session_config: dict,
    session_stats: dict,
    start_time: float
):
    """
    Process a complete window of frames: inference + refinement + TTS.

    Args:
        websocket: WebSocket connection
        window: WindowData object with frames
        session_config: Session configuration
        session_stats: Session statistics
        start_time: Processing start time for latency calculation
    """
    # Convert window to array for model
    sequence = window.to_array()

    # Run inference
    if not lip_model:
        await send_error(websocket, "Model not available", recoverable=False)
        return

    raw_transcript, confidence = lip_model.predict(sequence)

    # Refine transcript
    if transcript_refiner:
        refined_transcript = await transcript_refiner.refine(raw_transcript, confidence)
    else:
        refined_transcript = raw_transcript

    # Calculate processing time
    processing_time_ms = (time.time() - start_time) * 1000

    # Send transcript to client
    await websocket.send_json({
        "type": "transcript",
        "text": refined_transcript,
        "confidence": float(confidence),
        "window_start": window.start_timestamp,
        "window_end": window.end_timestamp,
        "processing_time_ms": processing_time_ms,
        "timestamp": time.time()
    })

    session_stats["transcripts_sent"] += 1
    metrics["transcripts_generated"] += 1

    logger.info(
        f"Transcript: '{refined_transcript}' "
        f"(confidence: {confidence:.2f}, latency: {processing_time_ms:.1f}ms)"
    )

    # TTS (async, non-blocking)
    if session_config["enable_tts"] and tts_engine and refined_transcript:
        asyncio.create_task(speak_text(websocket, refined_transcript, session_config))


async def speak_text(websocket: WebSocket, text: str, session_config: dict):
    """
    Speak text using TTS (non-blocking).

    Args:
        websocket: WebSocket connection
        text: Text to speak
        session_config: Session configuration
    """
    try:
        success = await tts_engine.speak_async(text)

        if success:
            logger.debug(f"TTS completed for: '{text}'")
        else:
            logger.warning("TTS failed")

    except Exception as e:
        logger.error(f"TTS error: {e}")


async def handle_control_message(
    websocket: WebSocket,
    message: dict,
    buffer: SequenceBuffer,
    session_config: dict,
    session_stats: dict
):
    """Handle control messages (start, stop, clear, get_status)."""
    action = message.get("action")

    if action == "start":
        session_config["processing_active"] = True
        await websocket.send_json({
            "type": "info",
            "message": "Processing started",
            "timestamp": time.time()
        })

    elif action == "stop":
        session_config["processing_active"] = False
        await websocket.send_json({
            "type": "info",
            "message": "Processing stopped",
            "timestamp": time.time()
        })

    elif action == "clear":
        await buffer.clear()
        await websocket.send_json({
            "type": "info",
            "message": "Buffer cleared",
            "timestamp": time.time()
        })

    elif action == "get_status":
        buffer_info = await buffer.get_buffer_info()
        await websocket.send_json({
            "type": "status",
            "buffer_size": buffer_info["buffer_size"],
            "window_frames": buffer_info["window_frames"],
            "can_emit_window": buffer_info["can_emit_window"],
            "frames_processed": session_stats["frames_received"],
            "transcripts_generated": session_stats["transcripts_sent"],
            "timestamp": time.time()
        })

    else:
        await send_error(websocket, f"Unknown action: {action}", recoverable=True)


async def handle_config_message(
    websocket: WebSocket,
    message: dict,
    session_config: dict
):
    """Handle configuration update messages."""
    if "enable_tts" in message:
        session_config["enable_tts"] = bool(message["enable_tts"])

    if "enable_audio_cache" in message:
        session_config["enable_audio_cache"] = bool(message["enable_audio_cache"])

    await websocket.send_json({
        "type": "info",
        "message": "Configuration updated",
        "timestamp": time.time()
    })


async def send_error(
    websocket: WebSocket,
    error: str,
    details: str = "",
    recoverable: bool = True
):
    """Send error message to client."""
    await websocket.send_json({
        "type": "error",
        "error": error,
        "details": details,
        "recoverable": recoverable,
        "timestamp": time.time()
    })

    metrics["errors"] += 1
    logger.error(f"Error sent to client: {error} - {details}")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=True,
        log_level=settings.log_level.lower()
    )
