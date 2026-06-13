def fuse_emotions(face_emotion, voice_emotion):
    """
    Fuses emotions from face and voice modalities with a simple priority rule.

    Args:
        face_emotion (str): The emotion detected from the face ("happy", "sad", "neutral").
        voice_emotion (str): The emotion detected from the voice ("happy", "sad", "stress", "neutral").

    Returns:
        str: The final fused emotion. It prioritizes the facial emotion unless it is neutral.
    """
    # Priority 1: If face and voice agree on a non-neutral emotion, that's the result.
    if face_emotion == voice_emotion and face_emotion != "neutral":
        return face_emotion

    # Priority 2: Any sign of stress or sadness from either modality is significant.
    if "stress" in [face_emotion, voice_emotion]:
        return "stress"
    if "sad" in [face_emotion, voice_emotion]:
        return "sad"

    # Priority 3: If one modality is happy and the other is neutral, trust the happy one.
    if "happy" in [face_emotion, voice_emotion]:
        return "happy"

    # Fallback: If all else fails (e.g., both are neutral), the result is neutral.
    return "neutral"

if __name__ == '__main__':
    # --- Example Usage ---
    # Demonstrates how the fusion logic works with different inputs.
    
    print("--- Fusion Logic Examples ---")
    
    # Case 1: Face is expressive, voice is not.
    f_emotion, v_emotion = "happy", "neutral"
    fused = fuse_emotions(f_emotion, v_emotion)
    print(f'Face: "{f_emotion}", Voice: "{v_emotion}"  -> Fused: "{fused}" (Priority to happy)')
    # Case 2: Face is neutral, voice is expressive.
    f_emotion, v_emotion = "neutral", "sad"
    fused = fuse_emotions(f_emotion, v_emotion)
    print(f'Face: "{f_emotion}", Voice: "{v_emotion}"   -> Fused: "{fused}" (Priority to sad)')
    # Case 3: Conflicting emotions -> Stress
    f_emotion, v_emotion = "happy", "sad"
    fused = fuse_emotions(f_emotion, v_emotion)
    print(f'Face: "{f_emotion}", Voice: "{v_emotion}"     -> Fused: "{fused}" (Conflict results in stress)')
    # Case 4: Both are neutral.
    f_emotion, v_emotion = "neutral", "neutral"
    fused = fuse_emotions(f_emotion, v_emotion)
    print(f'Face: "{f_emotion}", Voice: "{v_emotion}" -> Fused: "{fused}" (Result is neutral)')
    # Case 5: Stress detected in one modality
    f_emotion, v_emotion = "stress", "neutral"
    fused = fuse_emotions(f_emotion, v_emotion)
    print(f'Face: "{f_emotion}", Voice: "{v_emotion}"  -> Fused: "{fused}" (Priority to stress)')
