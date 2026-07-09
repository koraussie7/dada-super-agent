# Whisper.cpp STT Setup

## Build (110서버)

```bash
# Dependencies
apt-get install -y cmake g++ build-essential

# Clone and build
git clone https://github.com/ggerganov/whisper.cpp /root/whisper.cpp
cd /root/whisper.cpp
cmake -B build
cmake --build build --config Release -j4

# Download tiny model (74MB, fastest)
bash models/download-ggml-model.sh tiny

# Test
./build/bin/whisper-cli -m models/ggml-tiny.bin -f samples/jfk.wav
```

## FastAPI STT Server

```python
# /root/whisper-server/server.py
from fastapi import FastAPI, UploadFile, File
import subprocess, os, tempfile

app = FastAPI()

WHISPER_CLI = "/root/whisper.cpp/build/bin/whisper-cli"
MODEL = "/root/whisper.cpp/models/ggml-tiny.bin"

@app.post("/stt")
async def transcribe(file: UploadFile = File(...)):
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        f.write(await file.read())
        tmp = f.name
    result = subprocess.run(
        [WHISPER_CLI, "-m", MODEL, "-f", tmp, "--no-timestamps"],
        capture_output=True, text=True, timeout=30
    )
    os.unlink(tmp)
    return {"text": result.stdout.strip()}

@app.get("/health")
def health():
    return {"status": "ok"}

# Run: uvicorn server:app --host 0.0.0.0 --port 8090
```

## 방화벽
```bash
ufw allow 8090/tcp
```

## 성능 (110서버, 4코어 CPU)
| Model | Size | Time (JFK 11s clip) |
|-------|------|---------------------|
| tiny  | 74MB | ~2s |
| base  | 142MB | ~3s |
| small | 466MB | ~8s |
