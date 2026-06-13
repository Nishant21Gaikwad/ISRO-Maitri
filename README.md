# ISRO-Maitri (Maitri-Mini): Real-Time Multimodal Emotion Detection

A simple, offline, real-time multimodal emotion detection prototype utilizing both visual (facial) and audio (voice) cues.

**Context:** Built as a lightweight prototype for experimenting with multimodal affect detection in a constrained, offline environment.

## System Architecture & ML Pipeline

This project combines two independent machine-learning pipelines and then fuses their outputs into a single emotion state that drives the response layer.

### Computer Vision Pipeline (Face)

- Uses OpenCV for real-time webcam frame capture.
- Uses MediaPipe to extract facial landmarks, including eye and mouth geometry.
- Applies lightweight heuristic rules over landmark distances and ratios to infer a facial emotion state.

### Audio Processing Pipeline (Voice)

- Captures short microphone audio chunks in real time.
- Uses librosa to extract MFCCs and energy-based features from the audio stream.
- Applies a simple acoustic heuristic to estimate the voice emotion state.

### Multimodal Fusion Engine

- Combines face and voice outputs with a deterministic rule-based fusion layer.
- Gives more weight to facial cues when both modalities are available.
- Produces the final emotion label that is passed to the response engine.

### Response Layer

- Uses text-to-speech to speak a short contextual response.
- Stores status updates in local JSON files for the backend and frontend to read.

## Quick Start

There are two ways to run the application: the headless backend or the web UI.

### Prerequisites

```bash
pip install -r requirements.txt
```

### Option 1: Run the Backend Directly

This runs the core emotion-detection pipeline with webcam and microphone input.

```bash
python backend/main.py
```

### Option 2: Run the Web UI

This starts the frontend interface for monitoring backend status.

```bash
streamlit run frontend/app.py
```

Once the page loads, click **Run Backend Process** to start detection. The webcam window opens separately, and the UI updates with the latest status.

## Project Structure

```text
maitri-mini/
├── backend/
│   ├── main.py
│   ├── face_emotion.py
│   ├── voice_emotion.py
│   ├── fusion.py
│   ├── physical_wellbeing.py
│   └── response_tts.py
├── frontend/
│   ├── app.py
│   ├── index.html
│   ├── script.js
│   └── style.css
├── models/
├── requirements.txt
└── README.md
```

## Notes

- Press `q` in the webcam window to stop the backend process.
- The project is designed to work offline once dependencies are installed.
- Temporary recording files and Python cache files are ignored by Git.
