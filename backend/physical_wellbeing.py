import numpy as np

# --- Tunable Thresholds ---
# These values are heuristic and may require tuning.

# Threshold for how close a hand needs to be to a facial region to be considered "touching".
# This is a normalized distance based on the inter-ocular distance.
HAND_PROXIMITY_THRESHOLD = 0.4

def get_physical_distress(face_landmarks, hand_landmarks, inter_ocular_dist):
    """
    Analyzes face and hand landmarks to detect signs of physical distress.

    Args:
        face_landmarks: A list of face landmarks from MediaPipe.
        hand_landmarks: A list of hand landmarks from MediaPipe.
        inter_ocular_dist (float): The distance between the eyes, used for normalization.

    Returns:
        str: A label indicating the type of distress ("fatigue", "headache") or "none".
    """
    if not hand_landmarks or not face_landmarks:
        return "none"

    # Define key facial regions (using landmark indices from MediaPipe)
    # Region for eyes (approximated)
    eye_region_y_mean = (face_landmarks[159].y + face_landmarks[386].y) / 2
    eye_region_x_mean = (face_landmarks[145].y + face_landmarks[374].y) / 2

    # Region for forehead/temples (approximated)
    forehead_region_y = face_landmarks[10].y
    forehead_region_x_mean = face_landmarks[10].x

    # Check each detected hand
    for hand in hand_landmarks:
        # Use the wrist as a reference point for the hand's position
        wrist = hand.landmark[0]

        # Calculate distance from hand to eye region
        dist_to_eyes = np.hypot(wrist.x - eye_region_x_mean, wrist.y - eye_region_y_mean)
        normalized_dist_eyes = dist_to_eyes / (inter_ocular_dist + 1e-6)

        # Calculate distance from hand to forehead region
        dist_to_forehead = np.hypot(wrist.x - forehead_region_x_mean, wrist.y - forehead_region_y)
        normalized_dist_forehead = dist_to_forehead / (inter_ocular_dist + 1e-6)

        # --- Decision Logic ---
        # If hand is very close to the eyes, infer "fatigue" (rubbing eyes)
        if normalized_dist_eyes < HAND_PROXIMITY_THRESHOLD:
            return "fatigue"

        # If hand is very close to the forehead/temples, infer "headache"
        if normalized_dist_forehead < HAND_PROXIMITY_THRESHOLD:
            return "headache"

    return "none"