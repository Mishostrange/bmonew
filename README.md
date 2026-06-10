# Autism Companion Robot - Raspberry Pi Deployment Guide

This repository contains the full production-ready architecture for an AI-powered social companion robot designed for autistic children.

## Hardware Requirements
- Raspberry Pi 5 (8GB RAM recommended)
- USB Microphone
- External Speaker
- HDMI Touchscreen Display
- Raspberry Pi Camera Module 3 or USB Webcam

## System Setup

1. **Install Raspberry Pi OS (64-bit)**
   Flash the 64-bit version of Raspberry Pi OS onto an SSD or high-quality SD card.

2. **System Dependencies**
   Open a terminal on the Pi and install required system libraries:
   ```bash
   sudo apt update
   sudo apt install -y python3-pip python3-venv libportaudio2 libportaudiocpp0 portaudio19-dev
   sudo apt install -y libatlas-base-dev libavcodec-dev libavformat-dev libswscale-dev
   sudo apt install -y libgl1-mesa-glx  # For OpenCV
   ```

3. **Install Piper TTS**
   Download the Piper TTS binary for `aarch64` (Raspberry Pi 64-bit) from the official GitHub releases and place it in your system PATH, or install via pip if available for your architecture.

4. **Project Setup**
   Clone this repository to the Pi:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install sounddevice numpy deepgram-sdk groq chromadb opencv-python fastapi uvicorn websockets pydantic requests
   
   # For Silero VAD (PyTorch)
   pip install torch torchaudio --index-url https://download.pytorch.org/whl/cpu
   ```

## Environment Variables
Create a `.env` file or export the following variables in your terminal:
```bash
export GROQ_API_KEY="your_groq_api_key"
export DEEPGRAM_API_KEY="your_deepgram_api_key"
```

## Running the Robot
1. Ensure the `faces` directory containing the UI images and `bmo.onnx` model are in the correct relative paths as per `robot/core/config.py`.
2. Start the main Python application:
   ```bash
   python main.py
   ```
3. The UI server will start on `http://localhost:8000`. 
4. **Kiosk Mode:** Open Chromium in Kiosk mode pointing to the UI:
   ```bash
   chromium-browser --kiosk http://localhost:8000
   ```

## Architecture Overview
The system relies on an **AsyncIO Event Bus** to decouple the components and achieve ultra-low latency:
1. **Silero VAD** monitors the microphone.
2. Upon speech detection, audio is streamed to **Deepgram STT** via WebSockets.
3. The final transcript is sent to the **Dialog Manager**.
4. The **Dialog Manager** retrieves the child's context from **ChromaDB** and injects the current Autism Training Module instructions into the prompt.
5. The prompt is streamed to **Groq's Llama 3 API**, which returns tokens at >800 T/s.
6. The text stream is piped into **Piper TTS**, generating raw PCM audio output to the speaker.
7. Simultaneously, the **UI Server** pushes state updates (listening, thinking, speaking) to the browser via WebSockets, animating the robot's face.
