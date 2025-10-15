# Project Structure

Complete overview of the lip reading backend architecture.

## 📁 Directory Structure

```
lipread/
├── app/                           # Main application package
│   ├── __init__.py               # Package initialization
│   ├── config.py                 # Pydantic settings management
│   ├── lip_extractor.py          # MediaPipe face landmark extraction
│   ├── sequence_buffer.py        # Sliding window buffer for frames
│   ├── lip_model.py              # Model wrapper (Keras/TFLite/ONNX)
│   ├── llm_refiner.py            # Transcript refinement (local + optional LLM)
│   ├── tts.py                    # Text-to-speech engine
│   ├── main.py                   # FastAPI app with WebSocket endpoint
│   └── ws_protocol.md            # WebSocket protocol documentation
│
├── sample_client/                # Browser-based test client
│   └── index.html                # HTML/JS client with consent workflow
│
├── scripts/                      # Utility scripts
│   ├── __init__.py
│   ├── setup.py                  # Interactive setup script
│   └── collect_training_data.py  # Data collection tool with consent
│
├── tests/                        # Unit tests (pytest)
│   ├── __init__.py
│   ├── test_lip_extractor.py    # Lip extraction tests (with mocks)
│   ├── test_sequence_buffer.py  # Buffer logic tests
│   └── test_model_stub.py       # Model wrapper tests
│
├── models/                       # Model files (create this directory)
│   └── (place your .h5/.tflite/.onnx files here)
│
├── data/                         # Training data (create this directory)
│   └── (collected via scripts/collect_training_data.py)
│
├── audio_cache/                  # TTS audio cache (optional)
│
├── .env.example                  # Example environment variables
├── .env                          # Your local config (not in git)
├── .gitignore                    # Git ignore rules
├── Dockerfile                    # Container definition
├── requirements.txt              # Python dependencies
├── pytest.ini                    # Pytest configuration
├── README.md                     # Main documentation
├── QUICKSTART.md                 # 5-minute getting started guide
├── PROJECT_STRUCTURE.md          # This file
├── run_server.bat                # Windows launcher
└── run_server.sh                 # Linux/macOS launcher
```

## 🔄 Data Flow

```
1. Browser Client (sample_client/index.html)
   │
   │ WebSocket: base64 JPEG frames @ 25fps
   ▼
2. FastAPI Server (app/main.py)
   │
   ├─► Decode base64 → numpy array
   │
   ▼
3. Lip Extractor (app/lip_extractor.py)
   │
   ├─► MediaPipe FaceMesh → 28 lip landmarks
   ├─► Normalize & flatten → 56-dim feature vector
   │
   ▼
4. Sequence Buffer (app/sequence_buffer.py)
   │
   ├─► Accumulate frames in sliding window
   ├─► Window size: 20 frames (0.8s @ 25fps)
   ├─► Stride: 10 frames (0.4s overlap)
   │
   ▼
5. Lip Reading Model (app/lip_model.py)
   │
   ├─► Input: (1, 20, 56) sequence array
   ├─► Inference: stub or real model
   ├─► Output: (transcript, confidence)
   │
   ▼
6. Transcript Refiner (app/llm_refiner.py)
   │
   ├─► Local: punctuation heuristics
   ├─► Optional: Claude API refinement
   │
   ▼
7. TTS Engine (app/tts.py)
   │
   ├─► Local: pyttsx3 speaks text
   ├─► Optional: save to audio_cache/
   │
   ▼
8. WebSocket Response
   │
   └─► Send JSON: {type: "transcript", text: "...", confidence: 0.85}
```

## 🧩 Module Details

### app/config.py
**Purpose**: Centralized configuration using Pydantic Settings

**Key Features**:
- Loads from environment variables and .env file
- Type validation and defaults
- Computed properties (e.g., window_frames from window_seconds * frame_rate)

**Important Settings**:
- `FRAME_RATE`: Expected FPS (default: 25)
- `WINDOW_SECONDS`: Inference window size (default: 0.8s)
- `CLAUDE_API_KEY`: Optional external LLM (default: None)

---

### app/lip_extractor.py
**Purpose**: Extract normalized lip features from video frames

**Key Components**:
- `LipExtractor`: Production class using MediaPipe
- `MockLipExtractor`: Test class with deterministic output

**Landmarks Used**:
- Outer lip: 12 points
- Inner lip: 12 points
- Corners: 4 points
- Total: 28 landmarks × 2 coords = 56 features

**Normalization**:
- Centers landmarks at origin
- Scales to [-1, 1] range
- Makes features translation/scale invariant

---

### app/sequence_buffer.py
**Purpose**: Async-safe sliding window buffer

**Key Classes**:
- `SequenceBuffer`: Sliding window with stride
- `SimpleSequenceBuffer`: Non-overlapping windows
- `WindowData`: Data class for complete windows

**Thread Safety**: Uses `asyncio.Lock()` for concurrent access

**Overflow Handling**: Removes oldest frames when max_size reached

---

### app/lip_model.py
**Purpose**: Unified model inference interface

**Supported Formats**:
- Keras (.h5): `tensorflow.keras.models.load_model()`
- TFLite (.tflite): `tf.lite.Interpreter()`
- ONNX (.onnx): `onnxruntime.InferenceSession()`
- Stub: Deterministic placeholder

**Key Functions**:
- `predict(sequence)`: Main inference method
- `convert_to_tflite()`: Model optimization helper
- `convert_to_onnx()`: ONNX export helper

**TODO for Real Models**: Update `_predict_keras()` to decode output

---

### app/llm_refiner.py
**Purpose**: Improve transcript readability

**Two Modes**:
1. **Local** (default): Rule-based punctuation and capitalization
2. **External** (optional): Claude API for intelligent refinement

**Safety**:
- External calls only if `CLAUDE_API_KEY` set
- Timeout protection (5s default)
- Automatic fallback to local on failure

---

### app/tts.py
**Purpose**: Text-to-speech output

**Implementation**:
- Default: pyttsx3 (fully offline)
- Thread-safe with `threading.Lock()`
- Non-blocking via `ThreadPoolExecutor`

**Features**:
- `speak_async()`: Speak without blocking
- `save_audio_mp3()`: Save to file (for caching)

---

### app/main.py
**Purpose**: FastAPI application entry point

**Endpoints**:
- `GET /`: API info
- `GET /health`: Component health status
- `GET /metrics`: Operational metrics
- `WS /ws/lip`: Real-time WebSocket stream

**WebSocket Handler**:
- Accepts frame, features, control, config messages
- Extracts features → buffers → infers → refines → responds
- Session-based state management
- Error handling and graceful disconnect

**Lifecycle**:
- Startup: Initialize MediaPipe, model, TTS
- Shutdown: Clean up resources

---

### sample_client/index.html
**Purpose**: Browser-based demo client

**Features**:
- Consent workflow (explicit user acknowledgment)
- Webcam capture via getUserMedia API
- Frame downsampling to target FPS
- WebSocket communication
- Real-time transcript display
- Metrics dashboard (FPS, latency, confidence)

**UI Components**:
- Consent banner (dismissible after acceptance)
- Video preview + canvas for processing
- Control buttons (connect, start, stop)
- Live transcript feed with timestamps
- Statistics cards

---

### scripts/collect_training_data.py
**Purpose**: Collect labeled training data

**Ethical Features**:
- Explicit consent workflow with recorded acknowledgment
- Participant can skip/quit anytime
- Saves consent record with timestamp
- Clear explanation of data usage

**Output**:
- Videos: `data/participant_id/videos/`
- Landmarks: `data/participant_id/landmarks/*.npy`
- Metadata: `data/participant_id/session_*.json`

---

### tests/
**Purpose**: Comprehensive unit tests

**Coverage**:
- `test_lip_extractor.py`: Feature extraction logic
- `test_sequence_buffer.py`: Window buffering and concurrency
- `test_model_stub.py`: Model wrapper and stub behavior

**Test Strategy**:
- Uses mocks to avoid camera/GPU requirements
- Tests both success and edge cases
- Async tests for concurrent operations
- Parametrized tests for multiple scenarios

---

## 🔌 WebSocket Protocol

See [app/ws_protocol.md](app/ws_protocol.md) for complete details.

**Client → Server**:
- `frame`: Video frame (base64 JPEG/PNG)
- `features`: Pre-computed feature vector
- `control`: Start/stop/clear/status commands
- `config`: Update session settings

**Server → Client**:
- `transcript`: Recognition result with confidence
- `status`: Buffer and processing status
- `audio_ready`: TTS audio available (if cached)
- `error`: Error message with details
- `info`: General information

---

## 🧪 Testing Strategy

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/test_lip_extractor.py -v

# Run specific test
pytest tests/test_model_stub.py::TestLipReadingModelStub::test_predict_2d_input
```

**Test Philosophy**:
- Unit tests mock heavy dependencies (MediaPipe, camera)
- Integration tests use real components but small data
- All tests should run in <10 seconds on any machine
- No GPU or special hardware required

---

## 🐳 Docker Deployment

```bash
# Build image
docker build -t lipread-backend .

# Run container
docker run -p 8000:8000 lipread-backend

# Run with custom env
docker run -p 8000:8000 --env-file .env lipread-backend

# Run with GPU (if available)
docker run --gpus all -p 8000:8000 lipread-backend
```

**Image Includes**:
- Python 3.11 slim base
- System deps: espeak, ffmpeg, OpenCV libs
- Python packages from requirements.txt
- Application code
- Health check endpoint

---

## 🔒 Security Architecture

**Defense in Depth**:
1. **Input Validation**: All WebSocket messages validated
2. **Resource Limits**: Max buffer size, connection limits
3. **No External Calls by Default**: Opt-in for cloud APIs
4. **Minimal Logging**: No raw frames or full transcripts
5. **Graceful Degradation**: Stub mode if components fail

**Production Additions Needed**:
- Authentication (JWT, OAuth)
- Rate limiting (per IP, per user)
- HTTPS/WSS with valid certificates
- CORS restrictions
- Audit logging

---

## 📊 Performance Characteristics

**Latency Breakdown** (typical CPU):
- Frame decode: ~2ms
- Lip extraction: ~10ms (MediaPipe)
- Buffer append: ~0.1ms
- Model inference: ~20-50ms (stub/TFLite)
- Refinement: ~1ms (local) / ~100ms (LLM)
- TTS: ~100-500ms (async, non-blocking)
- **Total pipeline**: ~100-200ms

**Throughput**:
- ~25 FPS sustained (real-time)
- 1 transcript per 0.4s (with stride)
- Up to 10 concurrent connections (configurable)

**Resource Usage**:
- CPU: 30-50% single core (no GPU)
- RAM: ~500MB per connection
- Network: ~1-2 Mbps per connection (JPEG frames)

---

## 🎯 Extension Points

**Add New Model Format**:
1. Edit `app/lip_model.py`
2. Add new `_load_*_model()` method
3. Add new `_predict_*()` method
4. Update model type detection

**Add New Refinement Method**:
1. Edit `app/llm_refiner.py`
2. Create new refiner class
3. Update `create_refiner()` factory

**Add New TTS Provider**:
1. Edit `app/tts.py`
2. Add new `_speak_cloud()` implementation
3. Update config.py for new provider settings

**Add Authentication**:
1. Install: `pip install python-jose[cryptography] passlib[bcrypt]`
2. Create `app/auth.py` with JWT functions
3. Add dependency in `app/main.py` WebSocket handler
4. Update sample client to send auth token

---

## 📚 Additional Resources

- **FastAPI Docs**: https://fastapi.tiangolo.com/
- **MediaPipe**: https://google.github.io/mediapipe/
- **LRS3 Dataset**: https://www.robots.ox.ac.uk/~vgg/data/lip_reading/lrs3.html
- **Lip Reading Papers**: https://arxiv.org/abs/1611.01599

---

**Questions?** Open an issue or check the README.md for more details!
