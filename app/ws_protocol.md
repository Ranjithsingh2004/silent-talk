# WebSocket Protocol Documentation

This document describes the WebSocket message protocol for the lip reading system.

## Connection

Connect to: `ws://localhost:8000/ws/lip`

## Message Types

All messages are JSON objects with a `type` field indicating the message type.

### Client → Server Messages

#### 1. Frame Message

Send a video frame for processing.

```json
{
  "type": "frame",
  "data": "base64_encoded_image_data",
  "timestamp": 1234567890.123,
  "format": "jpeg"
}
```

Fields:
- `type`: Always "frame"
- `data`: Base64-encoded image (JPEG or PNG)
- `timestamp`: Client timestamp in seconds (float)
- `format`: Image format ("jpeg" or "png")

#### 2. Feature Message

Send pre-computed lip features (advanced usage).

```json
{
  "type": "features",
  "data": [0.1, 0.2, 0.3, ...],
  "timestamp": 1234567890.123
}
```

Fields:
- `type`: Always "features"
- `data`: Array of float values (lip feature vector)
- `timestamp`: Client timestamp in seconds (float)

#### 3. Control Message

Control the processing pipeline.

```json
{
  "type": "control",
  "action": "start|stop|clear|get_status",
  "params": {}
}
```

Fields:
- `type`: Always "control"
- `action`: Control action to perform
  - `start`: Start processing frames
  - `stop`: Stop processing (but keep connection)
  - `clear`: Clear the buffer
  - `get_status`: Request status information
- `params`: Optional parameters (object)

#### 4. Config Message

Update configuration for this session.

```json
{
  "type": "config",
  "enable_tts": true,
  "enable_audio_cache": false
}
```

Fields:
- `type`: Always "config"
- `enable_tts`: Enable/disable TTS output
- `enable_audio_cache`: Enable/disable audio caching

### Server → Client Messages

#### 1. Transcript Message

A transcript has been generated from a window of frames.

```json
{
  "type": "transcript",
  "text": "hello world",
  "confidence": 0.87,
  "window_start": 1234567890.0,
  "window_end": 1234567890.8,
  "processing_time_ms": 45.2,
  "timestamp": 1234567890.85
}
```

Fields:
- `type`: Always "transcript"
- `text`: Recognized text (refined)
- `confidence`: Model confidence score [0, 1]
- `window_start`: Start timestamp of the window
- `window_end`: End timestamp of the window
- `processing_time_ms`: Processing latency in milliseconds
- `timestamp`: Server timestamp when sent

#### 2. Audio Ready Message

Audio file is ready (if audio caching enabled).

```json
{
  "type": "audio_ready",
  "audio_url": "/audio/abc123.wav",
  "text": "hello world",
  "timestamp": 1234567890.9
}
```

Fields:
- `type`: Always "audio_ready"
- `audio_url`: URL to fetch the audio file
- `text`: The text that was spoken
- `timestamp`: Server timestamp when sent

Alternatively, audio can be sent as base64:

```json
{
  "type": "audio_ready",
  "audio_data": "base64_encoded_audio",
  "audio_format": "wav",
  "text": "hello world",
  "timestamp": 1234567890.9
}
```

#### 3. Status Message

System status information.

```json
{
  "type": "status",
  "buffer_size": 15,
  "window_frames": 20,
  "can_emit_window": false,
  "frames_processed": 142,
  "transcripts_generated": 6,
  "timestamp": 1234567890.5
}
```

Fields:
- `type`: Always "status"
- `buffer_size`: Current number of frames in buffer
- `window_frames`: Required frames for a window
- `can_emit_window`: Whether a window is ready
- `frames_processed`: Total frames processed in session
- `transcripts_generated`: Total transcripts generated
- `timestamp`: Server timestamp

#### 4. Error Message

An error occurred during processing.

```json
{
  "type": "error",
  "error": "Failed to decode image",
  "details": "Invalid base64 encoding",
  "recoverable": true,
  "timestamp": 1234567890.123
}
```

Fields:
- `type`: Always "error"
- `error`: Error message
- `details`: Additional error details (optional)
- `recoverable`: Whether the error is recoverable
- `timestamp`: Server timestamp

#### 5. Info Message

General information or acknowledgment.

```json
{
  "type": "info",
  "message": "Buffer cleared",
  "timestamp": 1234567890.123
}
```

Fields:
- `type`: Always "info"
- `message`: Information message
- `timestamp`: Server timestamp

## Connection Lifecycle

1. **Connect**: Client establishes WebSocket connection
2. **Configure** (optional): Client sends config message
3. **Stream frames**: Client sends frame messages at ~20-25 FPS
4. **Receive transcripts**: Server sends transcript messages when windows complete
5. **Disconnect**: Either side can close the connection

## Example Session

```javascript
// 1. Connect
const ws = new WebSocket('ws://localhost:8000/ws/lip');

// 2. Handle incoming messages
ws.onmessage = (event) => {
  const msg = JSON.parse(event.data);

  if (msg.type === 'transcript') {
    console.log('Transcript:', msg.text, 'Confidence:', msg.confidence);
  } else if (msg.type === 'error') {
    console.error('Error:', msg.error);
  }
};

// 3. Send frames
function sendFrame(imageData) {
  ws.send(JSON.stringify({
    type: 'frame',
    data: imageData,  // base64
    timestamp: Date.now() / 1000,
    format: 'jpeg'
  }));
}

// 4. Request status
function getStatus() {
  ws.send(JSON.stringify({
    type: 'control',
    action: 'get_status'
  }));
}
```

## Error Handling

- Invalid JSON: Connection may be closed
- Unknown message type: Error message sent back
- Malformed message: Error message with details
- Processing errors: Error message with `recoverable` flag

## Rate Limiting

To maintain real-time performance:
- Max 30 frames per second
- Max 10 concurrent connections (configurable)
- Large frames (>1MB) may be rejected

## Security Notes

**IMPORTANT**: This protocol is designed for local, consented use only.

Before deployment:
1. Add authentication/authorization
2. Implement rate limiting
3. Validate all inputs thoroughly
4. Use WSS (secure WebSocket) in production
5. Log access with user consent
