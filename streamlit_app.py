"""
Streamlit Frontend for Real-Time Lip Reading

A modern, interactive web interface for the lip reading backend.
Provides webcam capture, real-time processing, and live transcript display.

Usage:
    streamlit run streamlit_app.py
"""

import asyncio
import base64
import json
import queue
import threading
import time
from datetime import datetime
from typing import Optional

import cv2
import numpy as np
import streamlit as st
from streamlit_webrtc import webrtc_streamer, WebRtcMode, RTCConfiguration
import av
import websocket
from websocket import WebSocketApp

# Page configuration
st.set_page_config(
    page_title="Lip Reading Demo",
    page_icon="🎤",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #667eea;
        text-align: center;
        margin-bottom: 1rem;
    }
    .consent-box {
        background-color: #fef3c7;
        border: 2px solid #f59e0b;
        border-radius: 10px;
        padding: 20px;
        margin: 20px 0;
    }
    .transcript-card {
        background-color: #f3f4f6;
        border-left: 4px solid #667eea;
        border-radius: 8px;
        padding: 15px;
        margin: 10px 0;
        transition: all 0.3s;
    }
    .transcript-card:hover {
        box-shadow: 0 4px 12px rgba(0,0,0,0.1);
    }
    .metric-card {
        background-color: #e0e7ff;
        border-radius: 10px;
        padding: 15px;
        text-align: center;
    }
    .confidence-high {
        color: #059669;
        font-weight: bold;
    }
    .confidence-medium {
        color: #d97706;
        font-weight: bold;
    }
    .confidence-low {
        color: #dc2626;
        font-weight: bold;
    }
    .stButton>button {
        width: 100%;
    }
</style>
""", unsafe_allow_html=True)

# Backend configuration
BACKEND_URL = "ws://localhost:8000/ws/lip"
BACKEND_HTTP = "http://localhost:8000"

# Initialize session state
if "consent_given" not in st.session_state:
    st.session_state.consent_given = False

if "ws_connected" not in st.session_state:
    st.session_state.ws_connected = False

if "transcripts" not in st.session_state:
    st.session_state.transcripts = []

if "metrics" not in st.session_state:
    st.session_state.metrics = {
        "frames_sent": 0,
        "transcripts_received": 0,
        "total_latency": 0,
        "avg_latency": 0,
        "last_fps": 0
    }

if "ws_client" not in st.session_state:
    st.session_state.ws_client = None

if "message_queue" not in st.session_state:
    st.session_state.message_queue = queue.Queue()

if "processing_active" not in st.session_state:
    st.session_state.processing_active = False


class WebSocketClient:
    """WebSocket client for backend communication."""

    def __init__(self, url: str, message_queue: queue.Queue):
        self.url = url
        self.message_queue = message_queue
        self.ws: Optional[WebSocketApp] = None
        self.thread: Optional[threading.Thread] = None
        self.connected = False

    def on_message(self, ws, message):
        """Handle incoming messages from backend."""
        try:
            data = json.loads(message)
            self.message_queue.put(data)
        except json.JSONDecodeError as e:
            print(f"Failed to decode message: {e}")

    def on_error(self, ws, error):
        """Handle WebSocket errors."""
        print(f"WebSocket error: {error}")
        self.connected = False

    def on_close(self, ws, close_status_code, close_msg):
        """Handle WebSocket closure."""
        print("WebSocket closed")
        self.connected = False

    def on_open(self, ws):
        """Handle WebSocket connection."""
        print("WebSocket connected")
        self.connected = True

    def connect(self):
        """Establish WebSocket connection."""
        self.ws = WebSocketApp(
            self.url,
            on_message=self.on_message,
            on_error=self.on_error,
            on_close=self.on_close,
            on_open=self.on_open
        )

        # Run WebSocket in separate thread
        self.thread = threading.Thread(target=self.ws.run_forever, daemon=True)
        self.thread.start()

        # Wait for connection
        timeout = 5
        start_time = time.time()
        while not self.connected and (time.time() - start_time) < timeout:
            time.sleep(0.1)

        return self.connected

    def send(self, message: dict):
        """Send message to backend."""
        if self.ws and self.connected:
            try:
                self.ws.send(json.dumps(message))
                return True
            except Exception as e:
                print(f"Failed to send message: {e}")
                return False
        return False

    def disconnect(self):
        """Close WebSocket connection."""
        if self.ws:
            self.ws.close()
            self.connected = False


def show_consent_form():
    """Display consent form and handle user acceptance."""
    st.markdown('<div class="main-header">🎤 Real-Time Lip Reading Demo</div>', unsafe_allow_html=True)

    st.markdown("""
    <div class="consent-box">
        <h2>⚠️ Informed Consent Required</h2>
        <p><strong>This is a demonstration of lip reading technology for research and educational purposes.</strong></p>

        <h3>What this application does:</h3>
        <ul>
            <li>Captures video from your webcam to analyze lip movements</li>
            <li>Extracts facial landmarks using MediaPipe (Google's computer vision library)</li>
            <li>Processes the data to recognize speech from lip movements</li>
            <li>Displays recognized text in real-time</li>
        </ul>

        <h3>Privacy & Data:</h3>
        <ul>
            <li>✅ All processing happens locally (your data doesn't leave the server)</li>
            <li>✅ Video frames are analyzed and immediately discarded (not stored)</li>
            <li>✅ No external APIs are used by default</li>
            <li>✅ You can stop at any time by closing this window</li>
        </ul>

        <h3>By clicking "I Consent" below, you acknowledge that:</h3>
        <ul>
            <li>You understand how this technology works</li>
            <li>You consent to having your face captured and analyzed</li>
            <li>You are participating voluntarily</li>
            <li>This is for demonstration purposes only</li>
        </ul>
    </div>
    """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 1, 1])

    with col2:
        if st.button("✅ I Consent", type="primary", use_container_width=True):
            st.session_state.consent_given = True
            st.session_state.consent_timestamp = datetime.now().isoformat()
            st.rerun()


def check_backend_health():
    """Check if backend is running and healthy."""
    try:
        import requests
        response = requests.get(f"{BACKEND_HTTP}/health", timeout=2)
        return response.status_code == 200
    except Exception:
        return False


def connect_to_backend():
    """Establish WebSocket connection to backend."""
    if st.session_state.ws_client is None:
        st.session_state.ws_client = WebSocketClient(
            BACKEND_URL,
            st.session_state.message_queue
        )

    if st.session_state.ws_client.connect():
        st.session_state.ws_connected = True
        return True
    else:
        st.session_state.ws_connected = False
        return False


def process_backend_messages():
    """Process messages from backend message queue."""
    while not st.session_state.message_queue.empty():
        try:
            message = st.session_state.message_queue.get_nowait()

            if message["type"] == "transcript":
                # Add transcript to list
                transcript_data = {
                    "text": message["text"],
                    "confidence": message["confidence"],
                    "timestamp": datetime.now().strftime("%H:%M:%S"),
                    "latency": message.get("processing_time_ms", 0)
                }
                st.session_state.transcripts.insert(0, transcript_data)

                # Update metrics
                st.session_state.metrics["transcripts_received"] += 1
                st.session_state.metrics["total_latency"] += transcript_data["latency"]
                st.session_state.metrics["avg_latency"] = (
                    st.session_state.metrics["total_latency"] /
                    st.session_state.metrics["transcripts_received"]
                )

            elif message["type"] == "error":
                st.error(f"Backend error: {message['error']}")

            elif message["type"] == "status":
                # Update status info if needed
                pass

        except queue.Empty:
            break


def video_frame_callback(frame: av.VideoFrame):
    """Process video frames from webcam."""
    if not st.session_state.processing_active or not st.session_state.ws_connected:
        return frame

    # Convert frame to numpy array
    img = frame.to_ndarray(format="bgr24")

    # Encode to JPEG
    _, buffer = cv2.imencode('.jpg', img, [cv2.IMWRITE_JPEG_QUALITY, 80])
    jpg_as_text = base64.b64encode(buffer).decode('utf-8')

    # Send to backend
    message = {
        "type": "frame",
        "data": jpg_as_text,
        "timestamp": time.time(),
        "format": "jpeg"
    }

    if st.session_state.ws_client and st.session_state.ws_client.send(message):
        st.session_state.metrics["frames_sent"] += 1

    return frame


def render_main_interface():
    """Render the main application interface."""
    st.markdown('<div class="main-header">🎤 Real-Time Lip Reading</div>', unsafe_allow_html=True)
    st.markdown("**Speak to your camera and watch the transcripts appear in real-time**")

    # Sidebar controls
    with st.sidebar:
        st.header("⚙️ Settings")

        # Backend status
        backend_healthy = check_backend_health()
        if backend_healthy:
            st.success("✅ Backend is running")
        else:
            st.error("❌ Backend not responding")
            st.info("Start the backend with:\n```\nuvicorn app.main:app --reload\n```")

        st.divider()

        # Connection controls
        st.subheader("🔌 Connection")

        if not st.session_state.ws_connected:
            if st.button("Connect to Backend", type="primary", disabled=not backend_healthy):
                with st.spinner("Connecting..."):
                    if connect_to_backend():
                        st.success("Connected!")
                        st.rerun()
                    else:
                        st.error("Connection failed")
        else:
            st.success("Connected to backend")

            # Processing controls
            st.subheader("🎬 Processing")

            if not st.session_state.processing_active:
                if st.button("▶️ Start Processing", type="primary"):
                    st.session_state.processing_active = True
                    # Send start control message
                    if st.session_state.ws_client:
                        st.session_state.ws_client.send({
                            "type": "control",
                            "action": "start"
                        })
                    st.rerun()
            else:
                if st.button("⏸️ Stop Processing", type="secondary"):
                    st.session_state.processing_active = False
                    # Send stop control message
                    if st.session_state.ws_client:
                        st.session_state.ws_client.send({
                            "type": "control",
                            "action": "stop"
                        })
                    st.rerun()

            if st.button("🔄 Clear Buffer"):
                if st.session_state.ws_client:
                    st.session_state.ws_client.send({
                        "type": "control",
                        "action": "clear"
                    })
                st.success("Buffer cleared")

            if st.button("🔌 Disconnect", type="secondary"):
                if st.session_state.ws_client:
                    st.session_state.ws_client.disconnect()
                st.session_state.ws_connected = False
                st.session_state.processing_active = False
                st.rerun()

        st.divider()

        # Metrics
        st.subheader("📊 Statistics")
        st.metric("Frames Sent", st.session_state.metrics["frames_sent"])
        st.metric("Transcripts", st.session_state.metrics["transcripts_received"])
        st.metric("Avg Latency", f"{st.session_state.metrics['avg_latency']:.0f} ms")

        # Reset button
        if st.button("🔄 Reset Metrics"):
            st.session_state.metrics = {
                "frames_sent": 0,
                "transcripts_received": 0,
                "total_latency": 0,
                "avg_latency": 0,
                "last_fps": 0
            }
            st.session_state.transcripts = []
            st.rerun()

    # Main content
    col1, col2 = st.columns([1, 1])

    with col1:
        st.subheader("📹 Webcam")

        # WebRTC video stream
        ctx = webrtc_streamer(
            key="lip-reading",
            mode=WebRtcMode.SENDONLY,
            video_frame_callback=video_frame_callback,
            rtc_configuration=RTCConfiguration(
                {"iceServers": [{"urls": ["stun:stun.l.google.com:19302"]}]}
            ),
            media_stream_constraints={
                "video": {
                    "width": {"ideal": 640},
                    "height": {"ideal": 480},
                    "frameRate": {"ideal": 25}
                },
                "audio": False
            },
            async_processing=True,
        )

        if ctx.state.playing:
            st.success("📹 Camera active")
        else:
            st.info("Click 'START' above to begin")

    with col2:
        st.subheader("📝 Transcripts")

        # Process any pending messages
        process_backend_messages()

        # Display transcripts
        if len(st.session_state.transcripts) == 0:
            st.info("No transcripts yet. Start processing to see results.")
        else:
            # Container for transcripts (scrollable)
            transcript_container = st.container()

            with transcript_container:
                for i, transcript in enumerate(st.session_state.transcripts[:20]):  # Show last 20
                    confidence = transcript["confidence"]

                    # Confidence styling
                    if confidence >= 0.8:
                        conf_class = "confidence-high"
                        conf_color = "🟢"
                    elif confidence >= 0.6:
                        conf_class = "confidence-medium"
                        conf_color = "🟡"
                    else:
                        conf_class = "confidence-low"
                        conf_color = "🔴"

                    st.markdown(f"""
                    <div class="transcript-card">
                        <div style="font-size: 1.2rem; margin-bottom: 5px;">
                            {transcript['text']}
                        </div>
                        <div style="font-size: 0.85rem; color: #6b7280;">
                            {conf_color} <span class="{conf_class}">{confidence*100:.0f}% confidence</span>
                            &nbsp;&nbsp;|&nbsp;&nbsp;
                            ⏱️ {transcript['latency']:.0f}ms
                            &nbsp;&nbsp;|&nbsp;&nbsp;
                            🕐 {transcript['timestamp']}
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

    # Bottom info
    st.divider()

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("**🔒 Privacy**: All processing is local. No data is stored.")

    with col2:
        st.markdown("**🎯 Status**: " + ("🟢 Processing" if st.session_state.processing_active else "⏸️ Paused"))

    with col3:
        st.markdown(f"**📡 Connection**: " + ("🟢 Connected" if st.session_state.ws_connected else "🔴 Disconnected"))


def main():
    """Main application entry point."""
    if not st.session_state.consent_given:
        show_consent_form()
    else:
        render_main_interface()


if __name__ == "__main__":
    main()
