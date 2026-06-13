import cv2
import time
import threading
import os
from datetime import datetime
from collections import Counter
import json

# Import from our custom modules
from face_emotion import get_face_emotion, draw_label
from voice_emotion import start_voice_emotion_detection, get_voice_emotion_result, is_recording
from fusion import fuse_emotions
from response_tts import get_response, speak

# --- Constants ---
SESSION_INTERVAL = 10  # Duration of each check cycle in seconds
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATUS_FILE = os.path.join(BASE_DIR, "..", "maitri_status.json")
LOG_FILE = os.path.join(BASE_DIR, "session_log.jsonl")

# --- Caption / TTS state ---
_caption_text = ""
_caption_lock = threading.Lock()


class WellBeingState:
    """Manages the user's emotional and physical state for a single cycle/session."""
    def __init__(self):
        self.face_emotion = "neutral"
        self.voice_emotion = "neutral"
        self.physical_distress = "none"
        self.fused_emotion = "neutral"

    def to_dict(self):
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "face_emotion": self.face_emotion,
            "voice_emotion": self.voice_emotion,
            "physical_distress": self.physical_distress,
            "fused_emotion": self.fused_emotion,
        }

    def __str__(self):
        return (
            f"Fused: '{self.fused_emotion}' (Face: '{self.face_emotion}', "
            f"Voice: '{self.voice_emotion}', Distress: '{self.physical_distress}')"
        )


def update_ground_control_status(state):
    """Writes the current emotion status to a JSON file for monitoring."""
    status = {
        "timestamp": datetime.utcnow().isoformat(),
        "face_emotion": state.face_emotion,
        "voice_emotion": state.voice_emotion,
        "fused_emotion": state.fused_emotion,
        "physical_distress": state.physical_distress,
    }
    try:
        with open(STATUS_FILE, "w") as f:
            json.dump(status, f, indent=4)
    except Exception as e:
        print(f"Error writing status file for ground control: {e}")


def speak_in_background(text):
    """Start a background thread to speak text without blocking."""
    thread = threading.Thread(target=speak, args=(text,))
    thread.daemon = True
    thread.start()


def log_session_data(data_dict, response_text):
    """Appends the session data to a JSON Lines log file."""
    log_entry = {
        "timestamp": datetime.utcnow().isoformat(),
        **data_dict,  # Unpack the dictionary containing state or aggregated data
        "maitri_response": response_text,
    }
    try:
        with open(LOG_FILE, "a") as f:
            f.write(json.dumps(log_entry) + "\n")
    except Exception as e:
        print(f"Error writing to session log: {e}")


# --- Core detection cycle ---

def run_detection_cycle(cap, cycle_num, state):
    """Runs a single SESSION_INTERVAL-second detection cycle and returns a WellBeingState."""
    print(f"\n--- Cycle {cycle_num}: Analyzing ({datetime.now().strftime('%H:%M:%S')}) ---")

    # Start non-blocking voice recording
    start_voice_emotion_detection()

    # Capture last frame while keeping display alive
    last_frame = None
    face_rect = None
    session_start_time = time.time()
    while time.time() - session_start_time < SESSION_INTERVAL:
        success, frame = cap.read()
        if not success:
            time.sleep(0.01)
            continue

        last_frame = frame.copy()
        display_frame = cv2.flip(frame, 1)
        
        display_label = f"Cycle {cycle_num} | Face: {state.face_emotion}, Body: {state.physical_distress}"
        draw_label(display_frame, display_label, face_rect)

        # Draw any active caption
        with _caption_lock:
            if _caption_text:
                cv2.putText(display_frame, _caption_text, (20, display_frame.shape[0] - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 180, 0), 2)
        cv2.imshow('MAITRI Live Feed', display_frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            raise KeyboardInterrupt

    # wait for voice recording to finish
    while is_recording():
        time.sleep(0.05)

    # --- Compute cycle state (voice then face) ---
    print("...Analysis complete.")
    cycle_state = WellBeingState()
    # Voice result may be fast; always try to fetch it
    cycle_state.voice_emotion = get_voice_emotion_result()

    # Face detection on last captured frame
    if last_frame is not None:
        try:
            face_em, physical_distress, detected_rect = get_face_emotion(last_frame)
            cycle_state.face_emotion = face_em
            cycle_state.physical_distress = physical_distress
        except Exception as e:
            print(f"Error obtaining face emotion: {e}")
            cycle_state.face_emotion = "neutral"
            cycle_state.physical_distress = "none"
    else:
        print("Warning: No frame was captured during the session.")
        cycle_state.face_emotion = "neutral"
        cycle_state.physical_distress = "none"

    cycle_state.fused_emotion = fuse_emotions(cycle_state.face_emotion, cycle_state.voice_emotion)

    print(f"State Analysis (Cycle {cycle_num}): {cycle_state}")
    return cycle_state


# --- Final summary logic (unchanged but robust) ---

def get_final_summary(session_states: list[WellBeingState]):
    """
    Analyzes the cycles to produce a final summary and structured aggregated data.
    Returns (final_text, aggregated_data).
    """
    emotions = [s.fused_emotion for s in session_states]
    physical_distresses = [s.physical_distress for s in session_states if s.physical_distress != "none"]

    emotion_counts = Counter(emotions)
    distress_counts = Counter(physical_distresses)

    summary_parts = []
    aggregated_data = {"session_type": "final_summary"}

    # Physical distress priority
    if distress_counts:
        most_common_distress, count = distress_counts.most_common(1)[0]
        if count >= 2:
            summary_parts.append(f"Persistent signs of {most_common_distress} detected. Please address this promptly.")
            aggregated_data["overall_physical_distress"] = "persistent_" + most_common_distress
        else:
            summary_parts.append(f"Some indication of {most_common_distress} was noted. Monitor yourself.")
            aggregated_data["overall_physical_distress"] = "occasional_" + most_common_distress
    else:
        aggregated_data["overall_physical_distress"] = "none"

    # Emotional analysis
    if not summary_parts or (len(summary_parts) == 1 and "Some indication" in summary_parts[0]):
        first_emotion = emotions[0] if emotions else "neutral"
        last_emotion = emotions[-1] if emotions else "neutral"

        if emotion_counts.get("sad", 0) >= 2 or emotion_counts.get("stress", 0) >= 2:
            summary_parts.append("Overall, some stress or sadness was consistently detected. Consider a brief mental break.")
            aggregated_data["overall_emotional_state"] = "stressed"
        elif emotion_counts["happy"] >= 2:
            summary_parts.append("Your mood appears consistently positive. Keep up the great work!")
            aggregated_data["overall_emotional_state"] = "positive"
        elif emotion_counts["neutral"] == 3:
            summary_parts.append("Your emotional state remained stable and neutral throughout the check.")
            aggregated_data["overall_emotional_state"] = "stable_neutral"
        else:
            if last_emotion == "happy" and first_emotion != "happy":
                summary_parts.append("Your mood showed an improving trend towards happiness. Excellent!")
                aggregated_data["overall_emotional_state"] = "improving"
            elif last_emotion in ("sad", "stress") and first_emotion not in ("sad", "stress"):
                summary_parts.append("A declining emotional trend towards sadness was observed. Please take care.")
                aggregated_data["overall_emotional_state"] = "declining"
            else:
                summary_parts.append("Your emotional state appears stable.")
                aggregated_data["overall_emotional_state"] = "stable"

    final_text = (" ".join(summary_parts) + " Data transmitted to ground control.") if summary_parts else "Overall well-being check completed. Data transmitted to ground control."
    aggregated_data["fused_emotions_breakdown"] = dict(emotion_counts)
    aggregated_data["physical_distress_breakdown"] = dict(distress_counts)
    aggregated_data["final_summary_feedback"] = final_text

    return final_text, aggregated_data


# --- Main loop ---

def main():
    """Main function to run the MAITRI Astronaut User Journey."""
    global _caption_text

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Error: Could not open webcam. MAITRI cannot perform face analysis.")
        return

    if os.path.exists(STATUS_FILE):
        os.remove(STATUS_FILE)

    print("MAITRI system started. Press 'q' in the feed window or Ctrl+C in terminal to exit.")
    speak_in_background("MAITRI system is online.")
    time.sleep(2)

    try:
        while True:
            session_states = []
            initial_state = WellBeingState()

            # --- Greeting ---
            print(f"\n--- Starting New Check-in Session ({datetime.now().strftime('%H:%M:%S')}) ---")
            speak_in_background("Starting a quick well-being check now.")
            time.sleep(2)

            # --- Cycle 1 ---
            speak_in_background("To start, how are you feeling at this moment?")
            time.sleep(2.5)
            state1 = run_detection_cycle(cap, 1, initial_state)
            session_states.append(state1)
            response1 = get_response({"physical": state1.physical_distress, "emotional": state1.fused_emotion})
            with _caption_lock: _caption_text = response1
            speak_in_background(response1)
            log_session_data(state1.to_dict(), response1)
            update_ground_control_status(state1)
            time.sleep(2)

            # --- Cycle 2 ---
            speak_in_background("For our next check, how is your current task progressing?")
            time.sleep(2.5)
            state2 = run_detection_cycle(cap, 2, state1)
            session_states.append(state2)
            response2 = get_response({"physical": state2.physical_distress, "emotional": state2.fused_emotion})
            with _caption_lock: _caption_text = response2
            speak_in_background(response2)
            log_session_data(state2.to_dict(), response2)
            update_ground_control_status(state2)
            time.sleep(2)

            # --- Cycle 3 ---
            speak_in_background("And for the final check, what's one thing on your mind?")
            time.sleep(2.5)
            state3 = run_detection_cycle(cap, 3, state2)
            session_states.append(state3)
            log_session_data(state3.to_dict(), "Cycle 3 complete.")
            update_ground_control_status(state3)

            # --- Final Summary ---
            print("\n--- Session Complete: Final Summary ---")
            final_summary_text, aggregated_data = get_final_summary(session_states)
            with _caption_lock: _caption_text = final_summary_text
            print("Final Astronaut Feedback:", final_summary_text)
            speak_in_background(final_summary_text)
            log_session_data(aggregated_data, final_summary_text)
            time.sleep(5)

            # --- Cooldown ---
            closing_message = "That wraps up your check. I’ll stay around if you need me."
            with _caption_lock: _caption_text = closing_message
            speak_in_background(closing_message)
            print("Session finished. Cooldown before next session.")
            
            cooldown_start = time.time()
            while time.time() - cooldown_start < 15:
                success, frame = cap.read()
                if success:
                    display_frame = cv2.flip(frame, 1)
                    with _caption_lock:
                        if _caption_text:
                            cv2.putText(display_frame, _caption_text, (20, display_frame.shape[0] - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 180, 0), 2)
                    cv2.imshow('MAITRI Live Feed', display_frame)
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    raise KeyboardInterrupt
            with _caption_lock: _caption_text = ""

    except KeyboardInterrupt:
        print("\nCtrl+C received. Shutting down MAITRI system.")
    finally:
        cap.release()
        cv2.destroyAllWindows()
        if os.path.exists(STATUS_FILE):
            os.remove(STATUS_FILE)
        print("System shut down gracefully.")


if __name__ == "__main__":
    main()
