# Streamlit Frontend Guide

Professional web interface for the lip reading backend built with Streamlit.

## 🎯 Why Streamlit?

The Streamlit frontend provides several advantages over the basic HTML client:

✅ **Better UI/UX** - Professional dashboard with Material Design
✅ **Real-time metrics** - Live statistics and performance monitoring
✅ **Native WebRTC** - Better webcam integration with `streamlit-webrtc`
✅ **Easier customization** - Pure Python, no HTML/JS needed
✅ **Session management** - Automatic state management
✅ **Responsive design** - Works on desktop, tablet, mobile

## 🚀 Quick Start

### Step 1: Install Dependencies

```bash
# Activate virtual environment
venv\Scripts\activate  # Windows
source venv/bin/activate  # Linux/macOS

# Install Streamlit and dependencies
pip install -r requirements.txt
```

### Step 2: Start the Backend

**Option A: Use launcher script**
```bash
# Windows
run_server.bat

# Linux/macOS
./run_server.sh
```

**Option B: Manual start**
```bash
uvicorn app.main:app --reload --port 8000
```

Wait for: `Application startup complete`

### Step 3: Start the Streamlit Frontend

**Option A: Use launcher script**
```bash
# Windows
run_streamlit.bat

# Linux/macOS
chmod +x run_streamlit.sh
./run_streamlit.sh
```

**Option B: Manual start**
```bash
streamlit run streamlit_app.py
```

The app will automatically open in your browser at `http://localhost:8501`

## 📋 Using the Interface

### 1. Consent Screen

When you first open the app, you'll see a consent form:

- **Read carefully** - Understand what data is being collected
- **Click "I Consent"** - Agree to participate
- **Your choice is recorded** - Consent timestamp saved in session

### 2. Main Interface

After consenting, you'll see the main dashboard with two columns:

#### Left Column: Webcam
- **"START" button** - Activate your webcam
- **Live video preview** - See yourself in real-time
- **Camera indicator** - Shows when camera is active

#### Right Column: Transcripts
- **Real-time feed** - Latest transcripts at the top
- **Color-coded confidence**:
  - 🟢 Green: >80% (high confidence)
  - 🟡 Yellow: 60-80% (medium confidence)
  - 🔴 Red: <60% (low confidence)
- **Metadata**: Timestamp, latency, confidence percentage

### 3. Sidebar Controls

#### ⚙️ Settings Section

**Backend Status**
- ✅ Green: Backend is running and healthy
- ❌ Red: Backend not responding (check if it's started)

**Connection**
- **"Connect to Backend"** - Establish WebSocket connection
- Shows "Connected to backend" when successful

**Processing Controls**
- **▶️ Start Processing** - Begin sending frames to backend
- **⏸️ Stop Processing** - Pause frame processing (keeps connection)
- **🔄 Clear Buffer** - Reset the backend's frame buffer
- **🔌 Disconnect** - Close WebSocket connection

#### 📊 Statistics Section

Real-time metrics:
- **Frames Sent** - Total frames sent to backend
- **Transcripts** - Number of transcripts received
- **Avg Latency** - Average processing time in milliseconds

**🔄 Reset Metrics** - Clear all statistics

## 🎬 Typical Workflow

1. **Start backend** → `run_server.bat`
2. **Start frontend** → `run_streamlit.bat`
3. **Accept consent** → Click "I Consent"
4. **Check backend status** → Should show green ✅
5. **Connect** → Click "Connect to Backend"
6. **Start camera** → Click "START" in webcam section
7. **Start processing** → Click "▶️ Start Processing"
8. **Speak to camera** → Watch transcripts appear!

## 🔧 Configuration

### Backend URL

Edit `streamlit_app.py` to change backend location:

```python
BACKEND_URL = "ws://localhost:8000/ws/lip"
BACKEND_HTTP = "http://localhost:8000"
```

For remote backend:
```python
BACKEND_URL = "ws://your-server.com:8000/ws/lip"
BACKEND_HTTP = "http://your-server.com:8000"
```

### Webcam Settings

Adjust video quality in `streamlit_app.py`:

```python
media_stream_constraints={
    "video": {
        "width": {"ideal": 640},    # Resolution width
        "height": {"ideal": 480},   # Resolution height
        "frameRate": {"ideal": 25}  # FPS
    },
    "audio": False
}
```

**Performance tips**:
- Lower resolution (320×240) for slower CPUs
- Higher resolution (1280×720) for better accuracy
- Lower FPS (15) to reduce CPU usage

### Streamlit Config

Create `.streamlit/config.toml` for custom settings:

```toml
[server]
port = 8501
enableCORS = false
enableXsrfProtection = true

[browser]
gatherUsageStats = false

[theme]
primaryColor = "#667eea"
backgroundColor = "#ffffff"
secondaryBackgroundColor = "#f0f2f6"
textColor = "#262730"
font = "sans serif"
```

## 🐛 Troubleshooting

### "Backend not responding"

**Problem**: Red error in sidebar

**Solutions**:
1. Check if backend is running: `curl http://localhost:8000/health`
2. Start backend: `uvicorn app.main:app --reload`
3. Check firewall settings
4. Ensure port 8000 is not blocked

### "Connection failed"

**Problem**: Can't connect to WebSocket

**Solutions**:
1. Backend must be running **before** clicking "Connect"
2. Check backend logs for errors
3. Try restarting backend
4. Check if another app is using port 8000

### Webcam not working

**Problem**: Can't access camera or video doesn't appear

**Solutions**:
1. Grant browser camera permissions
2. Close other apps using camera (Zoom, Teams, etc.)
3. Try different browser (Chrome recommended)
4. Check OS privacy settings:
   - Windows: Settings → Privacy → Camera
   - Mac: System Preferences → Security & Privacy → Camera
5. Reload the Streamlit page (F5)

### "Missing module" errors

**Problem**: Import errors when starting Streamlit

**Solutions**:
```bash
# Reinstall dependencies
pip install -r requirements.txt

# Or install individually
pip install streamlit streamlit-webrtc websocket-client av
```

### High CPU usage

**Problem**: Computer fans running loud

**Solutions**:
1. Lower video resolution in `media_stream_constraints`
2. Reduce FPS to 15
3. Click "Stop Processing" when not using
4. Close unused browser tabs

### Transcripts not appearing

**Problem**: Processing active but no transcripts

**Checklist**:
1. ✅ Backend is running and connected
2. ✅ "Start Processing" is clicked
3. ✅ Camera is active (green "Camera active")
4. ✅ Face is visible in camera (MediaPipe needs clear face view)
5. ✅ Adequate lighting (too dark = no face detection)
6. ✅ Speaking clearly while facing camera

**Debug**:
- Check backend logs for errors: Look at terminal running uvicorn
- Check browser console: F12 → Console tab
- Verify frame rate in Statistics sidebar

### Streamlit keeps reloading

**Problem**: Page refreshes constantly

**Solutions**:
1. Don't modify `streamlit_app.py` while app is running
2. Disable file watcher: `streamlit run streamlit_app.py --server.fileWatcherType none`
3. Check for circular imports

## 📊 Performance Benchmarks

### Typical Performance (Intel i7 CPU)

| Metric | Value | Notes |
|--------|-------|-------|
| Frame rate | 15-25 FPS | Depends on resolution |
| Transcript latency | 100-200ms | End-to-end |
| CPU usage | 40-60% | Single connection |
| Memory | ~800MB | Streamlit + Backend |
| Network | 1-2 Mbps | Webcam stream |

### Optimization Tips

**For lower latency**:
```python
# In .env
WINDOW_SECONDS=0.6  # Smaller window = faster response
STRIDE_SECONDS=0.3  # More frequent inference
```

**For better accuracy**:
```python
# In .env
WINDOW_SECONDS=1.2  # Larger window = more context
FRAME_RATE=25       # Higher FPS = smoother tracking
```

**For lower CPU usage**:
- Use TFLite model instead of Keras
- Reduce video resolution to 320×240
- Lower FPS to 15
- Increase `STRIDE_SECONDS` to 0.6

## 🎨 Customization

### Change Theme Colors

Edit CSS in `streamlit_app.py`:

```python
st.markdown("""
<style>
    .main-header {
        color: #your-color;  # Change header color
    }
    .transcript-card {
        border-left: 4px solid #your-color;  # Change accent
    }
</style>
""", unsafe_allow_html=True)
```

### Add Custom Metrics

Add to metrics display:

```python
# In sidebar metrics section
st.metric("Custom Metric", your_value)
```

### Modify Transcript Display

Customize transcript cards:

```python
# In transcript rendering loop
st.markdown(f"""
<div class="transcript-card">
    <h3>{transcript['text']}</h3>
    <!-- Add your custom HTML -->
</div>
""", unsafe_allow_html=True)
```

### Add Export Functionality

Export transcripts to file:

```python
import json

if st.button("💾 Export Transcripts"):
    with open("transcripts.json", "w") as f:
        json.dump(st.session_state.transcripts, f)
    st.success("Exported!")
```

## 🔒 Security Considerations

### Production Deployment

**Don't deploy without**:
1. **HTTPS/WSS** - Secure WebSocket connections
2. **Authentication** - User login system
3. **Rate limiting** - Prevent abuse
4. **CORS restrictions** - Limit allowed origins

### Streamlit Sharing

To deploy on Streamlit Cloud:

1. **Create `requirements.txt`** (already done)
2. **Add `.streamlit/config.toml`**:
   ```toml
   [server]
   enableCORS = false
   ```
3. **Set secrets** in Streamlit dashboard:
   - `BACKEND_URL` → Your backend WebSocket URL
   - `BACKEND_HTTP` → Your backend HTTP URL

4. **Update code** to use secrets:
   ```python
   import streamlit as st
   BACKEND_URL = st.secrets.get("BACKEND_URL", "ws://localhost:8000/ws/lip")
   ```

## 🆚 Streamlit vs HTML Client

| Feature | Streamlit | HTML Client |
|---------|-----------|-------------|
| UI Quality | ⭐⭐⭐⭐⭐ Professional | ⭐⭐⭐ Basic |
| Setup | Easy (pip install) | None (static HTML) |
| Customization | Python (easy) | HTML/JS (complex) |
| State Management | Automatic | Manual |
| Deployment | Streamlit Cloud | Any web server |
| Performance | Good (slight overhead) | Excellent (native) |
| Best For | Demos, internal tools | Embedded, production |

**Use Streamlit for**:
- Internal demos and testing
- Rapid prototyping
- Non-technical users
- Data science workflows

**Use HTML client for**:
- Production deployments
- Embedded in other apps
- Maximum performance
- Custom branding

## 📚 Additional Resources

- **Streamlit Docs**: https://docs.streamlit.io/
- **streamlit-webrtc**: https://github.com/whitphx/streamlit-webrtc
- **WebSocket Protocol**: See [app/ws_protocol.md](app/ws_protocol.md)
- **Backend API**: http://localhost:8000/docs (when running)

## 🆘 Getting Help

**Common commands**:
```bash
# Check if backend is running
curl http://localhost:8000/health

# View backend logs
# (Look at terminal running uvicorn)

# Restart everything
# Close both terminals (Ctrl+C)
# Then run again:
run_server.bat
run_streamlit.bat
```

**Still stuck?**
- Check backend logs for errors
- Check browser console (F12)
- Review [README.md](README.md) for backend setup
- Open an issue on GitHub

---

**Happy lip reading!** 🎤✨
