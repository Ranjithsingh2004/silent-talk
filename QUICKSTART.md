# Quick Start Guide

Get up and running in 5 minutes!

## One-Command Setup (Windows)

```bash
# Create virtual environment and install dependencies
python -m venv venv && venv\Scripts\activate && pip install -r requirements.txt && copy .env.example .env
```

## One-Command Setup (Linux/macOS)

```bash
# Create virtual environment and install dependencies
python -m venv venv && source venv/bin/activate && pip install -r requirements.txt && cp .env.example .env
```

## Run the Server

```bash
uvicorn app.main:app --reload --port 8000
```

## Test It

1. Open browser: http://localhost:8000/client/index.html
2. Click "I Consent"
3. Click "Connect"
4. Click "Start Processing"
5. Speak to your webcam and watch transcripts appear!

## What Happens Next?

The system:
1. ✅ Captures your webcam frames (locally)
2. ✅ Extracts lip landmarks using MediaPipe
3. ✅ Buffers frames into 0.8-second windows
4. ✅ Runs inference (stub model by default)
5. ✅ Refines transcript (local heuristics, no external API)
6. ✅ Speaks result via local TTS (pyttsx3)

**No data leaves your machine by default!**

## Common Issues

### "Module not found" error
```bash
# Make sure virtual environment is activated
venv\Scripts\activate  # Windows
source venv/bin/activate  # Linux/macOS
```

### Camera not working
- Grant browser camera permissions
- Close other apps using the camera
- Try a different browser (Chrome recommended)

### TTS not working (Linux)
```bash
sudo apt-get install espeak
```

## Next Steps

- **Replace the stub model**: See [README.md](README.md#-using-a-real-lip-reading-model)
- **Add Claude refinement**: Set `CLAUDE_API_KEY` in `.env`
- **Deploy with Docker**: `docker build -t lipread . && docker run -p 8000:8000 lipread`
- **Run tests**: `pytest`

## Performance Tips

**For faster inference:**
```bash
# In .env, reduce frame rate and increase stride
FRAME_RATE=15
STRIDE_SECONDS=0.6
```

**For better accuracy** (requires real model):
```bash
# Use more frames per window
WINDOW_SECONDS=1.2
STRIDE_SECONDS=0.4
```

## Help

- Full documentation: [README.md](README.md)
- Protocol docs: [app/ws_protocol.md](app/ws_protocol.md)
- Report issues: Open a GitHub issue
