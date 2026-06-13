import streamlit as st
import subprocess
import json
import time
import os

# Path to the status file that the backend will write to.
# Placed in the project root for simplicity.
STATUS_FILE = "../maitri_status.json"

def read_status():
    """Reads the latest emotion status from the JSON file."""
    try:
        if os.path.exists(STATUS_FILE):
            with open(STATUS_FILE, "r") as f:
                return json.load(f)
    except (json.JSONDecodeError, FileNotFoundError):
        # Handle cases where the file is empty, being written, or not yet created.
        pass
    # Return a default dictionary matching the backend's structure
    return {
        "face_emotion": "N/A",
        "voice_emotion": "N/A",
        "fused_emotion": "N/A",
        "physical_distress": "N/A"
    }

def main():
    st.set_page_config(page_title="MAITRI Mini", layout="centered")
    st.title("MAITRI Mini — Live Status")

    st.info(
        "This interface shows the live emotional state detected by the backend. "
        "For the best experience, run the backend script from your terminal: "
        "`python backend/main.py`"
    )

    if st.button("Run Backend Process"):
        try:
            # Run the main backend script as a separate process.
            # Note: This is for convenience. For debugging, running from a terminal is better.
            subprocess.Popen(["python", "backend/main.py"])
            st.success("Backend process started! The webcam window should appear shortly.")
        except FileNotFoundError:
            st.error("Could not find 'python'. Make sure Python is in your system's PATH.")

    st.markdown("---")
    
    # Placeholders for live data
    st.header("Live Well-Being Data")
    col1, col2 = st.columns(2)
    col3, col4 = st.columns(2)

    face_box = col1.empty()
    voice_box = col2.empty()
    distress_box = col3.empty()
    fused_box = col4.empty()

    # Continuously update the display
    while True:
        status = read_status()
        
        with face_box.container():
            st.metric("😀 Face Emotion", status.get("face_emotion", "N/A").title())

        with voice_box.container():
            st.metric("🗣️ Voice Emotion", status.get("voice_emotion", "N/A").title())

        with distress_box.container():
            st.metric("✋ Physical Distress", status.get("physical_distress", "N/A").title())
            
        with fused_box.container():
            st.metric("🧠 Fused Emotion", status.get("fused_emotion", "N/A").title())

        time.sleep(0.5) # Refresh rate

if __name__ == "__main__":
    # On startup, ensure the status file is removed so we don't show stale data.
    if os.path.exists(STATUS_FILE):
        os.remove(STATUS_FILE)
    main()
