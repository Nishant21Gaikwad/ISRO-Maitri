import sounddevice as sd
import soundfile as sf
import librosa
import numpy as np
import threading
import time

# --- Tunable Thresholds ---
# These values are heuristic and may require tuning for different microphones and environments.

# High pitch standard deviation can indicate expressive, happy speech.
HAPPY_PITCH_STD_THRESHOLD = 25

# High energy can also indicate happy or excited speech.
HAPPY_RMS_THRESHOLD = 0.04

# Low mean pitch can indicate sad or subdued speech.
SAD_PITCH_MEAN_THRESHOLD = 130 # Hz

# Low energy is also characteristic of sad speech.
SAD_RMS_THRESHOLD = 0.015

# --- Constants ---
SAMPLE_RATE = 16000  # Hz
DURATION = 10        # seconds
N_MFCC = 13          # Number of MFCCs to extract
FILENAME = "temp_recording.wav" # Temporary file to store recording

# --- State for non-blocking recording ---
_is_recording = False
_voice_emotion_result = "neutral"

def _record_and_process_audio():
    """
    Internal function to be run in a separate thread.
    It records, saves, analyzes audio, and updates the global result.
    """
    global _voice_emotion_result, _is_recording
    
    # 1. Record Audio
    print("Recording for {} seconds...".format(DURATION))
    try:
        recording = sd.rec(int(DURATION * SAMPLE_RATE), samplerate=SAMPLE_RATE, channels=1, dtype='float32')
        sd.wait()  # Wait until recording is finished
        print("Recording complete.")
    except Exception as e:
        print(f"Error during audio recording: {e}")
        _is_recording = False
        return

    # 2. Save Recording to a temporary file
    sf.write(FILENAME, recording, SAMPLE_RATE)

    # 3. Analyze the audio
    _voice_emotion_result = _analyze_audio(FILENAME)
    
    # 4. Signal that recording is finished
    _is_recording = False

def _analyze_audio(file_path):
    """
    Analyzes a given audio file and returns a predicted emotion.

    The function performs the following steps:
    1. Loads the audio and extracts RMS energy and pitch (F0).
    2. Applies a rule-based classifier to determine the emotion.

    Returns:
        str: The predicted emotion label ("happy", "sad", or "neutral").
    """
    y, sr = librosa.load(file_path, sr=SAMPLE_RATE)
    
    # --- Improvement: Voice Activity Detection (VAD) ---
    # Only analyze frames with energy above a certain threshold to ignore silence.
    # This makes the feature extraction much more robust.
    frame_length = 2048
    hop_length = 512
    energy = np.array([sum(abs(y[i:i+frame_length]**2)) for i in range(0, len(y), hop_length)])
    if np.max(energy) > 0: # Avoid division by zero on silent clips
        energy_threshold = 0.1 * np.max(energy)
        voiced_frames = np.where(energy > energy_threshold)[0]
        if len(voiced_frames) > 0:
            # Reconstruct the audio signal using only the voiced parts
            voiced_indices = np.concatenate([np.arange(i * hop_length, i * hop_length + frame_length) for i in voiced_frames])
            y = y[voiced_indices[voiced_indices < len(y)]]
        else:
            # If no frames are considered voiced, it's likely silence.
            print("Detected Emotion: neutral (silence detected)")
            return "neutral"

    # Extract RMS energy
    rms = librosa.feature.rms(y=y)
    mean_rms = np.mean(rms)

    # Extract Pitch (Fundamental Frequency)
    f0, voiced_flag, voiced_probs = librosa.pyin(y, fmin=librosa.note_to_hz('C2'), fmax=librosa.note_to_hz('C7'))
    # Filter out unvoiced frames for more accurate pitch statistics
    voiced_f0 = f0[voiced_flag]
    mean_pitch = np.mean(voiced_f0) if voiced_f0.size > 0 else 0
    std_pitch = np.std(voiced_f0) if voiced_f0.size > 0 else 0

    # 4. Rule-based Emotion Classification
    emotion = "neutral"
    
    # Check for happiness: high energy AND expressive pitch
    if mean_rms > HAPPY_RMS_THRESHOLD and std_pitch > HAPPY_PITCH_STD_THRESHOLD:
        emotion = "happy"
    # Check for sadness: low energy AND low pitch
    elif mean_rms < SAD_RMS_THRESHOLD and mean_pitch < SAD_PITCH_MEAN_THRESHOLD and mean_pitch > 0:
        emotion = "sad"
        
    print(f"Detected Emotion: {emotion} (RMS: {mean_rms:.4f}, Pitch Mean: {mean_pitch:.2f} Hz, Pitch Std: {std_pitch:.2f})")
    
    return emotion

def start_voice_emotion_detection():
    """
    Starts the voice emotion detection process in a non-blocking way.
    It will only start a new recording if one is not already in progress.
    """
    global _is_recording
    if not _is_recording:
        _is_recording = True
        thread = threading.Thread(target=_record_and_process_audio)
        thread.daemon = True
        thread.start()
        print("Started non-blocking voice detection thread.")

def get_voice_emotion_result():
    """
    Returns the latest emotion result from the voice analysis.
    This is a non-blocking call.
    """
    return _voice_emotion_result

def is_recording():
    """
    Checks if the recording thread is currently active.
    """
    return _is_recording


if __name__ == '__main__':
    # Example usage for the new non-blocking functions
    print("--- Non-blocking Voice Detection Example ---")
    start_voice_emotion_detection()
    
    # The main program can continue doing other things...
    print("Main thread continues to run while recording happens in the background.")
    time.sleep(DURATION + 1) # Wait for the recording to finish
    
    result = get_voice_emotion_result()
    print(f"\nFinal detected voice emotion: {result}")
