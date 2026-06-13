import cv2
import mediapipe as mp
import numpy as np
from physical_wellbeing import get_physical_distress

# Initialize MediaPipe Face Mesh
mp_face_mesh = mp.solutions.face_mesh
face_mesh = mp_face_mesh.FaceMesh(max_num_faces=1, refine_landmarks=True, min_detection_confidence=0.5, min_tracking_confidence=0.5)

# Initialize MediaPipe Hands
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(max_num_hands=2, min_detection_confidence=0.7)

mp_drawing = mp.solutions.drawing_utils

def get_face_emotion(frame):
    """
    Analyzes a BGR frame to detect a face and determine emotion.

    Args:
        frame: The OpenCV BGR frame from the webcam.

    Returns:
        A tuple containing:
        - face_emotion (str): "happy", "sad", "stress", or "neutral".
        - physical_distress (str): "fatigue", "headache", or "none".
        - face_rect (tuple): Bounding box of the face (x, y, w, h) or None.
    """
    # Convert the BGR image to RGB
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    
    # Process for both face and hands
    face_results = face_mesh.process(rgb_frame)
    hand_results = hands.process(rgb_frame)

    if not face_results.multi_face_landmarks:
        return "neutral", "none", None

    face_landmarks = face_results.multi_face_landmarks[0].landmark
    
    # Get image dimensions
    img_h, img_w, _ = frame.shape
    
    # --- Heuristic Calculations ---
    # Use a shorter alias for landmarks
    landmarks = face_landmarks
    
    # Calculate inter-ocular distance for normalization
    left_eye_center = landmarks[133]
    right_eye_center = landmarks[362]
    inter_ocular_dist = np.hypot(right_eye_center.x - left_eye_center.x, right_eye_center.y - left_eye_center.y)
    if inter_ocular_dist == 0: inter_ocular_dist = 1e-6 # Avoid division by zero

    # 1. Mouth Aspect Ratio (Normalized) for "Happy"
    mouth_left = landmarks[61]
    mouth_right = landmarks[291]
    mouth_top = landmarks[0]
    mouth_bottom = landmarks[17]
    mouth_width = np.hypot(mouth_right.x - mouth_left.x, mouth_right.y - mouth_left.y)
    mouth_height = np.hypot(mouth_top.x - mouth_bottom.x, mouth_top.y - mouth_bottom.y)
    mouth_aspect_ratio = mouth_width / (mouth_height + 1e-6)
    
    # 2. Mouth Corner Uplift (Normalized)
    mouth_corner_left_y = landmarks[61].y
    mouth_corner_right_y = landmarks[291].y
    mouth_center_y_ref = landmarks[13].y
    corner_uplift = (mouth_center_y_ref - (mouth_corner_left_y + mouth_corner_right_y) / 2) / inter_ocular_dist

    # 3. Eyebrow-Eye Distance (Normalized) for "Sad"
    left_eye_top = landmarks[159]
    left_eyebrow_bottom = landmarks[155]
    right_eye_top = landmarks[386]
    right_eyebrow_bottom = landmarks[382]
    left_eye_eyebrow_dist = np.hypot(left_eyebrow_bottom.x - left_eye_top.x, left_eyebrow_bottom.y - left_eye_top.y)
    right_eye_eyebrow_dist = np.hypot(right_eyebrow_bottom.x - right_eye_top.x, right_eyebrow_bottom.y - right_eye_top.y)
    avg_eye_eyebrow_dist = ((left_eye_eyebrow_dist + right_eye_eyebrow_dist) / 2) / inter_ocular_dist

    # 4. Mouth Corner Down-turn (Normalized) for "Sad"
    mouth_corner_down_turn = ((mouth_corner_left_y + mouth_corner_right_y) / 2 - mouth_center_y_ref) / inter_ocular_dist

    # 5. Lip Compression (Normalized) for "Stress"
    upper_inner_lip = landmarks[13]
    lower_inner_lip = landmarks[14]
    lip_compression_ratio = (lower_inner_lip.y - upper_inner_lip.y) / inter_ocular_dist

    # --- Emotion Decision Logic ---
    # Tuned thresholds based on normalized features
    face_emotion = "neutral"
    
    # Happy: A wide smile with corners turned up significantly.
    if mouth_aspect_ratio > 3.0 and corner_uplift > 0.04:
        face_emotion = "happy"
    # Stress: Eyebrows are lowered and lips are compressed.
    elif avg_eye_eyebrow_dist < 0.08 and lip_compression_ratio < 0.03:
        face_emotion = "stress"
    # Sad: Eyebrows are lowered AND mouth corners are turned down.
    # This is more robust than just using eyebrows, which can indicate concentration.
    elif avg_eye_eyebrow_dist < 0.085 and mouth_corner_down_turn > 0.015:
        face_emotion = "sad"

    # --- Physical Distress Detection ---
    physical_distress = get_physical_distress(face_landmarks, hand_results.multi_hand_landmarks, inter_ocular_dist)

    # --- Bounding Box Calculation ---
    landmark_points = np.array([(lm.x * img_w, lm.y * img_h) for lm in landmarks], dtype=np.int32)
    x, y, w, h = cv2.boundingRect(landmark_points)
    
    return face_emotion, physical_distress, (x, y, w, h)

def draw_label(frame, label, face_rect):
    """
    Draws the emotion label and a bounding box on the frame.

    Args:
        frame: The OpenCV BGR frame to draw on.
        label (str): The emotion label to display.
        face_rect (tuple): The bounding box (x, y, w, h).
    """
    if face_rect is None:
        return

    x, y, w, h = face_rect
    
    # Draw bounding box
    cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
    
    # Draw label background
    label_size, _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.9, 2)
    label_w, label_h = label_size
    cv2.rectangle(frame, (x, y - label_h - 10), (x + label_w, y), (0, 255, 0), cv2.FILLED)
    
    # Draw label text
    cv2.putText(frame, label, (x, y - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 0), 2)


if __name__ == '__main__':
    # Example usage with webcam
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Error: Could not open webcam.")
        exit()

    while cap.isOpened():
        success, frame = cap.read()
        if not success:
            print("Ignoring empty camera frame.")
            continue

        # Flip the image horizontally for a later selfie-view display
        frame = cv2.flip(frame, 1)

        # Get emotion and face rectangle
        face_emotion, physical_distress, face_rect = get_face_emotion(frame)

        # Draw the label and bounding box
        display_label = f"Face: {face_emotion}, Body: {physical_distress}"
        draw_label(frame, display_label, face_rect)

        # Display the resulting frame
        cv2.imshow('Face Emotion Detection', frame)

        # Break the loop on 'q' key press
        if cv2.waitKey(5) & 0xFF == ord('q'):
            break

    # Release resources
    cap.release()
    cv2.destroyAllWindows()
    face_mesh.close()
    hands.close()
