"""
Integration test script to verify backend and frontend connectivity.

This script tests:
1. Backend is running and healthy
2. WebSocket connection works
3. Frame processing pipeline works
4. Transcript generation works

Usage:
    python test_integration.py
"""

import asyncio
import base64
import json
import sys
import time
from io import BytesIO

import numpy as np
import requests
from PIL import Image
from websocket import WebSocket, WebSocketException

# Configuration
BACKEND_HTTP = "http://localhost:8000"
BACKEND_WS = "ws://localhost:8000/ws/lip"

def create_test_frame():
    """Create a dummy test frame (white image)."""
    # Create a simple image
    img = Image.new('RGB', (640, 480), color=(255, 255, 255))

    # Add some random noise to simulate content
    pixels = np.array(img)
    noise = np.random.randint(0, 50, pixels.shape, dtype=np.uint8)
    pixels = pixels + noise
    img = Image.fromarray(pixels)

    # Convert to JPEG bytes
    buffer = BytesIO()
    img.save(buffer, format='JPEG', quality=80)
    jpg_bytes = buffer.getvalue()

    # Encode to base64
    return base64.b64encode(jpg_bytes).decode('utf-8')


def test_backend_health():
    """Test 1: Check if backend is running and healthy."""
    print("\n" + "="*60)
    print("TEST 1: Backend Health Check")
    print("="*60)

    try:
        response = requests.get(f"{BACKEND_HTTP}/health", timeout=5)

        if response.status_code == 200:
            data = response.json()
            print("✅ Backend is running")
            print(f"   Status: {data.get('status')}")
            print(f"   Components:")
            for component, status in data.get('components', {}).items():
                status_icon = "✅" if status else "❌"
                print(f"      {status_icon} {component}: {status}")
            return True
        else:
            print(f"❌ Backend returned status code: {response.status_code}")
            return False

    except requests.exceptions.ConnectionError:
        print("❌ Backend is not running!")
        print("   Start it with: uvicorn app.main:app --reload")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_websocket_connection():
    """Test 2: Check WebSocket connection."""
    print("\n" + "="*60)
    print("TEST 2: WebSocket Connection")
    print("="*60)

    try:
        ws = WebSocket()
        ws.connect(BACKEND_WS, timeout=5)

        print("✅ WebSocket connection established")

        # Send a control message
        control_msg = {
            "type": "control",
            "action": "get_status"
        }
        ws.send(json.dumps(control_msg))

        # Wait for response
        response = ws.recv()
        data = json.loads(response)

        if data.get("type") == "status":
            print("✅ Status message received")
            print(f"   Buffer size: {data.get('buffer_size')}")
            print(f"   Window frames: {data.get('window_frames')}")

        ws.close()
        return True

    except WebSocketException as e:
        print(f"❌ WebSocket error: {e}")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_frame_processing():
    """Test 3: Send frames and check processing."""
    print("\n" + "="*60)
    print("TEST 3: Frame Processing")
    print("="*60)

    try:
        ws = WebSocket()
        ws.connect(BACKEND_WS, timeout=5)
        ws.settimeout(30)  # Wait up to 30 seconds for response

        print("✅ Connected to WebSocket")

        # Send 25 frames (enough for one window)
        print(f"   Sending 25 test frames...")

        for i in range(25):
            frame_data = create_test_frame()

            frame_msg = {
                "type": "frame",
                "data": frame_data,
                "timestamp": time.time(),
                "format": "jpeg"
            }

            ws.send(json.dumps(frame_msg))
            time.sleep(0.04)  # ~25 FPS

            if (i + 1) % 5 == 0:
                print(f"   Sent {i + 1}/25 frames")

        print("✅ All frames sent")

        # Wait for transcript
        print("   Waiting for transcript response...")

        received_transcript = False
        max_wait = 10  # seconds
        start_time = time.time()

        while (time.time() - start_time) < max_wait:
            try:
                response = ws.recv()
                data = json.loads(response)

                if data.get("type") == "transcript":
                    received_transcript = True
                    print("✅ Transcript received!")
                    print(f"   Text: '{data.get('text')}'")
                    print(f"   Confidence: {data.get('confidence'):.2%}")
                    print(f"   Latency: {data.get('processing_time_ms'):.1f}ms")
                    break
                elif data.get("type") == "error":
                    print(f"⚠️  Error from backend: {data.get('error')}")

            except Exception as e:
                if "timed out" in str(e).lower():
                    continue
                else:
                    print(f"⚠️  Exception while waiting: {e}")
                    break

        ws.close()

        if received_transcript:
            return True
        else:
            print("❌ No transcript received within timeout")
            print("   This might be normal if the window hasn't filled yet")
            print("   or if processing is taking longer than expected")
            return False

    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_metrics_endpoint():
    """Test 4: Check metrics endpoint."""
    print("\n" + "="*60)
    print("TEST 4: Metrics Endpoint")
    print("="*60)

    try:
        response = requests.get(f"{BACKEND_HTTP}/metrics", timeout=5)

        if response.status_code == 200:
            data = response.json()
            print("✅ Metrics endpoint working")
            print(f"   Uptime: {data.get('uptime_seconds', 0):.1f}s")
            print(f"   Total connections: {data.get('total_connections', 0)}")
            print(f"   Active connections: {data.get('active_connections', 0)}")
            print(f"   Frames processed: {data.get('frames_processed', 0)}")
            print(f"   Transcripts generated: {data.get('transcripts_generated', 0)}")
            return True
        else:
            print(f"❌ Metrics endpoint returned: {response.status_code}")
            return False

    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def main():
    """Run all integration tests."""
    print("\n" + "="*60)
    print("LIP READING BACKEND INTEGRATION TESTS")
    print("="*60)
    print("\nThis script will test the backend functionality.")
    print("Make sure the backend is running before proceeding.\n")

    input("Press Enter to start tests...")

    # Run tests
    results = []

    results.append(("Backend Health", test_backend_health()))

    if results[0][1]:  # Only continue if backend is healthy
        results.append(("WebSocket Connection", test_websocket_connection()))
        results.append(("Frame Processing", test_frame_processing()))
        results.append(("Metrics Endpoint", test_metrics_endpoint()))
    else:
        print("\n❌ Skipping remaining tests (backend not available)")
        sys.exit(1)

    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} - {test_name}")

    print(f"\nTotal: {passed}/{total} tests passed")

    if passed == total:
        print("\n🎉 All tests passed! Integration is working correctly.")
        print("\nYou can now:")
        print("  1. Start the Streamlit frontend: streamlit run streamlit_app.py")
        print("  2. Open the HTML client: http://localhost:8000/client/index.html")
        sys.exit(0)
    else:
        print("\n⚠️  Some tests failed. Please check the errors above.")
        sys.exit(1)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nTests interrupted by user")
        sys.exit(1)
