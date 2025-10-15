# 🎉 Streamlit Frontend - Complete Integration

Your MVP-ready Streamlit frontend is now fully integrated with the FastAPI backend!

## ✅ What's Been Added

### New Files
1. **`streamlit_app.py`** - Main Streamlit application (450+ lines)
2. **`run_streamlit.bat`** - Windows launcher
3. **`run_streamlit.sh`** - Linux/macOS launcher
4. **`STREAMLIT_GUIDE.md`** - Complete documentation
5. **`test_integration.py`** - Integration testing script

### Updated Files
- **`requirements.txt`** - Added Streamlit dependencies
- **`README.md`** - Added Streamlit quick start section

## 🚀 Quick Start (2 Terminals)

### Terminal 1: Start Backend
```bash
# Activate virtual environment
venv\Scripts\activate  # Windows
source venv/bin/activate  # Linux/macOS

# Start backend
uvicorn app.main:app --reload --port 8000
```

Wait for: `Application startup complete`

### Terminal 2: Start Streamlit
```bash
# In a new terminal, activate venv again
venv\Scripts\activate  # Windows
source venv/bin/activate  # Linux/macOS

# Start Streamlit
streamlit run streamlit_app.py
```

Browser opens automatically at `http://localhost:8501`

## 🎨 Streamlit Features

### Beautiful UI
- ✅ **Professional dashboard** with custom CSS styling
- ✅ **Consent form** with clear privacy information
- ✅ **Two-column layout**: Webcam | Transcripts
- ✅ **Live metrics sidebar**: Frames, transcripts, latency
- ✅ **Color-coded confidence**: Green (high), Yellow (medium), Red (low)
- ✅ **Responsive design**: Works on desktop and tablet

### Real-Time Processing
- ✅ **WebRTC video** via streamlit-webrtc (native browser integration)
- ✅ **WebSocket backend connection** for real-time transcript streaming
- ✅ **Async frame processing** (doesn't block UI)
- ✅ **Live transcript feed** (newest at top)
- ✅ **Session state management** (metrics persist)

### User Controls
- ✅ **Connect/Disconnect** - WebSocket management
- ✅ **Start/Stop Processing** - Control frame sending
- ✅ **Clear Buffer** - Reset backend buffer
- ✅ **Reset Metrics** - Clear statistics
- ✅ **Backend health indicator** - Real-time status

## 📋 Step-by-Step Usage

### 1. First Time Setup
```bash
# Install all dependencies (only once)
pip install -r requirements.txt
```

This installs:
- `streamlit==1.29.0` - Main framework
- `streamlit-webrtc==0.47.1` - WebRTC for webcam
- `websocket-client==1.6.4` - WebSocket communication
- `av==10.0.0` - Video processing
- `requests==2.31.0` - HTTP requests

### 2. Start Backend
```bash
uvicorn app.main:app --reload --port 8000
```

**Verify it's running:**
```bash
curl http://localhost:8000/health
```

Should return JSON with `"status": "healthy"`

### 3. Start Streamlit
```bash
streamlit run streamlit_app.py
```

**What happens:**
- Streamlit server starts on port 8501
- Browser opens automatically
- You see the consent form

### 4. Give Consent
- Read the consent information
- Click "✅ I Consent"
- Main interface appears

### 5. Connect to Backend
**In the sidebar:**
- Check "Backend Status" shows ✅ green
- Click "Connect to Backend"
- Wait for "Connected to backend" message

### 6. Start Camera
**In the left column:**
- Click "START" button in webcam section
- Allow camera permissions if prompted
- You should see yourself in the video preview

### 7. Start Processing
**In the sidebar:**
- Click "▶️ Start Processing"
- Frames start sending to backend
- Watch "Frames Sent" metric increase

### 8. Watch Transcripts
**In the right column:**
- Speak to the camera
- After ~1 second (window fills), transcript appears
- Each transcript shows:
  - Text recognized
  - Confidence percentage with color
  - Processing latency
  - Timestamp

### 9. Stop When Done
**To pause:**
- Click "⏸️ Stop Processing" (keeps connection)

**To fully stop:**
- Click "🔌 Disconnect" (closes WebSocket)
- Close the browser tab
- Press Ctrl+C in both terminals

## 🔧 Integration Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Browser (localhost:8501)                  │
│                                                              │
│  ┌────────────────────────────────────────────────────────┐ │
│  │           Streamlit Frontend (streamlit_app.py)        │ │
│  │                                                        │ │
│  │  ┌──────────────┐      ┌──────────────────────────┐  │ │
│  │  │   WebRTC     │      │    WebSocket Client      │  │ │
│  │  │   (Camera)   │      │   (ws://localhost:8000)  │  │ │
│  │  └──────┬───────┘      └───────────┬──────────────┘  │ │
│  │         │                          │                  │ │
│  │         │ Frames (25 FPS)          │ JSON Messages    │ │
│  │         └──────────────┬───────────┘                  │ │
│  │                        │                              │ │
│  │              ┌─────────▼─────────┐                    │ │
│  │              │  video_frame_     │                    │ │
│  │              │    callback()     │                    │ │
│  │              │                   │                    │ │
│  │              │ • Encode to JPEG  │                    │ │
│  │              │ • Base64 encode   │                    │ │
│  │              │ • Send via WS     │                    │ │
│  │              └───────────────────┘                    │ │
│  └────────────────────────────────────────────────────────┘ │
└──────────────────────────┬───────────────────────────────────┘
                          │
                          │ WebSocket
                          │
┌──────────────────────────▼───────────────────────────────────┐
│              FastAPI Backend (localhost:8000)                │
│                                                              │
│  ┌────────────────────────────────────────────────────────┐ │
│  │                  WebSocket Handler                      │ │
│  │                                                        │ │
│  │  1. Receive frame → LipExtractor → features          │ │
│  │  2. Append to SequenceBuffer                          │ │
│  │  3. When window ready → LipModel.predict()            │ │
│  │  4. Refine transcript → TranscriptRefiner             │ │
│  │  5. Send back → {"type": "transcript", ...}           │ │
│  │  6. Optional TTS → speak_async()                      │ │
│  └────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
```

## 🧪 Testing the Integration

### Automated Tests
```bash
# Run integration test script
python test_integration.py
```

**Tests include:**
1. ✅ Backend health check
2. ✅ WebSocket connection
3. ✅ Frame processing (sends 25 frames)
4. ✅ Transcript generation
5. ✅ Metrics endpoint

### Manual Testing Checklist

- [ ] Backend starts without errors
- [ ] Streamlit starts and opens browser
- [ ] Consent form appears
- [ ] Main interface loads after consent
- [ ] Backend status shows green checkmark
- [ ] "Connect to Backend" succeeds
- [ ] Camera START button works
- [ ] Video preview shows your face
- [ ] "Start Processing" button works
- [ ] Frames Sent counter increases
- [ ] Transcript appears after ~1 second
- [ ] Transcript shows reasonable text
- [ ] Confidence percentage displays
- [ ] Latency is < 500ms
- [ ] Multiple transcripts appear
- [ ] Stop Processing pauses sending
- [ ] Clear Buffer works
- [ ] Reset Metrics clears counters
- [ ] Disconnect closes connection properly

## 🎯 Key Features Explained

### 1. WebSocket Client (Thread-Safe)

The Streamlit app uses a custom `WebSocketClient` class:

```python
class WebSocketClient:
    """WebSocket client for backend communication."""

    def __init__(self, url, message_queue):
        self.url = url
        self.message_queue = queue.Queue()  # Thread-safe queue

    def connect(self):
        # Runs WebSocket in separate thread
        self.thread = threading.Thread(target=self.ws.run_forever)
        self.thread.start()
```

**Why thread-safe?**
- Streamlit reruns the entire script on each interaction
- WebSocket runs in background thread
- Messages go through thread-safe queue
- Prevents race conditions

### 2. Session State Management

All state persists across reruns:

```python
if "consent_given" not in st.session_state:
    st.session_state.consent_given = False

if "transcripts" not in st.session_state:
    st.session_state.transcripts = []

if "metrics" not in st.session_state:
    st.session_state.metrics = {
        "frames_sent": 0,
        "transcripts_received": 0,
        ...
    }
```

**Benefits:**
- Metrics don't reset on interaction
- Transcripts accumulate
- Connection state persists

### 3. Video Frame Callback

```python
def video_frame_callback(frame: av.VideoFrame):
    """Called for each webcam frame."""

    # Convert to numpy
    img = frame.to_ndarray(format="bgr24")

    # Encode JPEG
    _, buffer = cv2.imencode('.jpg', img, [cv2.IMWRITE_JPEG_QUALITY, 80])
    jpg_text = base64.b64encode(buffer).decode('utf-8')

    # Send to backend
    message = {
        "type": "frame",
        "data": jpg_text,
        "timestamp": time.time(),
        "format": "jpeg"
    }

    ws_client.send(message)

    return frame  # Return for display
```

**Runs at ~25 FPS** automatically controlled by streamlit-webrtc

### 4. Message Processing

```python
def process_backend_messages():
    """Process messages from backend."""

    while not message_queue.empty():
        message = message_queue.get_nowait()

        if message["type"] == "transcript":
            # Add to transcript list
            st.session_state.transcripts.insert(0, message)

            # Update metrics
            st.session_state.metrics["transcripts_received"] += 1
```

**Called on each Streamlit rerun** to check for new messages

## 🆚 Streamlit vs HTML Comparison

| Aspect | Streamlit Frontend | HTML Client |
|--------|-------------------|-------------|
| **Code** | 450 lines Python | 400 lines HTML+JS |
| **Language** | Pure Python | HTML/CSS/JavaScript |
| **UI Quality** | ⭐⭐⭐⭐⭐ Professional | ⭐⭐⭐ Basic |
| **Customization** | Easy (Python) | Medium (HTML/JS) |
| **Setup Time** | 1 pip install | None (static) |
| **State Management** | Automatic | Manual |
| **Deployment** | Streamlit Cloud | Any web server |
| **Best For** | MVP, demos, internal | Production, embedded |
| **Learning Curve** | Low (if you know Python) | Medium (need JS) |
| **Performance** | Good (slight overhead) | Excellent (native) |
| **Debugging** | Easy (Python errors) | Medium (browser console) |

## 🚀 Production Deployment

### Streamlit Cloud (Free)

1. **Push to GitHub**:
   ```bash
   git init
   git add .
   git commit -m "Initial commit"
   git push origin main
   ```

2. **Deploy on Streamlit Cloud**:
   - Go to https://share.streamlit.io
   - Connect GitHub repo
   - Set main file: `streamlit_app.py`
   - Add secrets:
     - `BACKEND_URL` → Your backend WebSocket URL
     - `BACKEND_HTTP` → Your backend HTTP URL

3. **Update code** to use secrets:
   ```python
   import streamlit as st

   BACKEND_URL = st.secrets.get("BACKEND_URL", "ws://localhost:8000/ws/lip")
   BACKEND_HTTP = st.secrets.get("BACKEND_HTTP", "http://localhost:8000")
   ```

### Docker Deployment

**Create `docker-compose.yml`**:
```yaml
version: '3.8'

services:
  backend:
    build: .
    ports:
      - "8000:8000"
    env_file: .env

  frontend:
    image: streamlit:latest
    ports:
      - "8501:8501"
    command: streamlit run streamlit_app.py
    environment:
      - BACKEND_URL=ws://backend:8000/ws/lip
      - BACKEND_HTTP=http://backend:8000
    depends_on:
      - backend
```

**Run**:
```bash
docker-compose up
```

## 🎓 Next Steps

### Enhancements You Can Add

1. **Export Transcripts**
   ```python
   if st.button("💾 Download Transcripts"):
       df = pd.DataFrame(st.session_state.transcripts)
       csv = df.to_csv(index=False)
       st.download_button("Download CSV", csv, "transcripts.csv")
   ```

2. **Confidence Threshold Filter**
   ```python
   min_confidence = st.slider("Min Confidence", 0.0, 1.0, 0.5)
   filtered_transcripts = [
       t for t in transcripts
       if t["confidence"] >= min_confidence
   ]
   ```

3. **Audio Playback** (if backend sends audio)
   ```python
   if "audio_data" in message:
       audio_bytes = base64.b64decode(message["audio_data"])
       st.audio(audio_bytes, format="audio/wav")
   ```

4. **Recording Sessions**
   ```python
   if st.button("📹 Start Recording"):
       st.session_state.recording = True
       st.session_state.session_transcripts = []
   ```

5. **Multi-language Support**
   ```python
   language = st.selectbox("Language", ["English", "Spanish", "French"])
   # Send language to backend in config message
   ```

## 📚 Learn More

- **Streamlit Docs**: https://docs.streamlit.io/
- **streamlit-webrtc**: https://github.com/whitphx/streamlit-webrtc
- **WebSocket Protocol**: [app/ws_protocol.md](app/ws_protocol.md)
- **Backend API**: http://localhost:8000/docs

## 🆘 Troubleshooting

See [STREAMLIT_GUIDE.md](STREAMLIT_GUIDE.md) for comprehensive troubleshooting.

**Quick fixes:**

- **"Backend not responding"** → Start backend first
- **Camera not working** → Grant browser permissions
- **No transcripts** → Check face is visible, adequate lighting
- **High latency** → Reduce video resolution in code
- **ImportError** → Run `pip install -r requirements.txt`

---

## 🎉 You're Ready!

Your complete lip reading platform with Streamlit frontend is ready to use!

**Start both services:**
```bash
# Terminal 1
uvicorn app.main:app --reload

# Terminal 2
streamlit run streamlit_app.py
```

**Then:**
1. Give consent
2. Connect to backend
3. Start camera
4. Start processing
5. Speak and watch transcripts appear!

Enjoy your MVP! 🚀
