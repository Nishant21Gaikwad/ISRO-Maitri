# maitri-mini

A simple, offline, real-time multimodal emotion detection prototype.

## How It Works

This project uses your webcam and microphone to detect emotions and provide a spoken response.

- **Face Emotion**: Uses OpenCV and MediaPipe to analyze facial landmarks (mouth, eyes) in real-time.
- **Voice Emotion**: Records short audio clips and uses `librosa` to analyze MFCCs and energy.
- **Fusion**: A simple rule prioritizes facial emotion over voice emotion.
- **Response**: A text-to-speech engine provides a response based on the detected emotion.

## Quick Run

There are two ways to run the application.

### Option 1: Command-Line Only (Recommended)

This runs the core backend process. You will see a webcam window with emotion labels overlaid.

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run the main script
python backend/main.py
```

### Option 2: Using the Streamlit Frontend

This provides a simple web interface to view the detected emotions.

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run the Streamlit app
streamlit run frontend/app.py
```

Once the web page loads, click the **"Run Backend Process"** button to start the emotion detection. The webcam window will open as a separate process, and the web UI will update with the latest status.

---
*Press 'q' in the webcam window to quit the backend process at any time.*
