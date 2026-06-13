import pyttsx3
import random

# An expanded dictionary of evidence-based interventions and supportive responses.
RESPONSE_TEMPLATES = {
    "happy": [
        "It's great to see you smiling. A positive mindset is a great asset up here.",
        "Your positive energy is wonderful. Keep that spirit high.",
        "I'm detecting a happy mood. That's fantastic news."
    ],
    "sad": [
        "I'm sensing you might be feeling down. Remember, it's okay to feel this way. Let's try a simple grounding exercise: name three things you can see right now.",
        "You seem a bit low. How about we take a moment? Try a 4-7-8 breathing cycle: inhale for 4 seconds, hold for 7, and exhale for 8.",
        "I'm here for you. If you're feeling sad, focusing on your current task for a few minutes can sometimes help shift your perspective."
    ],
    "stress": [
        "I'm detecting signs of stress. Please take a moment to check your posture and relax your jaw.",
        "You appear to be under some stress. A short break, even just 60 seconds to look away from your task, can make a difference.",
        "Stress indicators are high. Remember to breathe. A deep, slow breath can help reset your nervous system."
    ],
    "neutral": [
        "Everything seems stable. Let's do a quick check-in. How are you feeling on a scale of 1 to 10?",
        "Just checking in. Remember to stay hydrated and take short breaks if you can.",
        "All systems appear normal in your expression. I am here if you need anything."
    ],
    "fatigue": [
        "I'm noticing signs of fatigue. Make sure you're getting adequate rest. Sleep is crucial for performance and well-being.",
        "You seem tired. If you can, take a 5-minute break to close your eyes and disconnect.",
        "Detecting fatigue. Consider a short stretching exercise to improve circulation."
    ],
    "headache": [
        "I'm detecting gestures that might indicate a headache or discomfort. Have you checked your hydration levels?",
        "It looks like you might be experiencing some head tension. A gentle neck stretch might provide some relief.",
        "If you have a headache, please consider reporting it and taking a moment to rest if your schedule allows."
    ]
}

# --- TTS Engine Initialization ---
# Initialize the engine once to avoid re-initialization overhead and potential conflicts.
try:
    TTS_ENGINE = pyttsx3.init()
except Exception as e:
    print(f"Fatal error initializing TTS engine: {e}")
    TTS_ENGINE = None

DEFAULT_RESPONSE = "I'm here to listen. Let me know if there is anything I can do."

def get_response(well_being_state):
    """
    Selects an appropriate, random response based on the user's overall well-being state.
    It prioritizes physical distress signals over emotional ones.

    Args:
        well_being_state (dict): A dictionary containing the current state,
                                 e.g., {'physical': 'fatigue', 'emotional': 'neutral'}.

    Returns:
        str: A randomly chosen response string. Returns a default message if emotion is not found.
    """
    physical_state = well_being_state.get("physical")
    emotional_state = well_being_state.get("emotional")

    # Priority 1: Respond to physical distress first.
    if physical_state and physical_state != "none":
        return random.choice(RESPONSE_TEMPLATES.get(physical_state, [DEFAULT_RESPONSE]))

    # Priority 2: Respond to emotional state if there's no physical distress.
    if emotional_state:
        return random.choice(RESPONSE_TEMPLATES.get(emotional_state, [DEFAULT_RESPONSE]))

    # Fallback
    return DEFAULT_RESPONSE

def speak(text):
    """
    Uses pyttsx3 to speak the given text synchronously.

    Args:
        text (str): The text to be spoken.
    """
    if TTS_ENGINE:
        try:
            TTS_ENGINE.say(text)
            TTS_ENGINE.runAndWait()
        except Exception as e:
            print(f"Error during TTS operation: {e}")

if __name__ == '__main__':
    # --- Example Usage ---
    # Demonstrates how to get a response for an emotion and speak it.
    
    print("--- Adaptive TTS Response Examples ---")

    # Example 1: Physical distress takes priority
    state = {"physical": "fatigue", "emotional": "happy"}
    response = get_response(state)
    print(f'State: "{state}" -> Response: "{response}"')
    speak(response)

    # Example 2: Emotional response when physical is normal
    state = {"physical": "none", "emotional": "sad"}
    response = get_response(state)
    print(f'State: "{state}" -> Response: "{response}"')
    speak(response)
    
    # Example 3: Neutral state
    state = {"physical": "none", "emotional": "neutral"}
    response = get_response(state)
    print(f'State: "{state}" -> Response: "{response}"')
    speak(response)
