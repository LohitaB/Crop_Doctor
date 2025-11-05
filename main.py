from fastapi import FastAPI, File, UploadFile, Request
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from PIL import Image, ImageOps
import numpy as np
import cv2
import io
import os
import tensorflow as tf
from tensorflow.keras.preprocessing.image import img_to_array

app = FastAPI(title="Smart Crop Doctor")

# Load the pre-trained model
MODEL_PATH = "model.h5"  # Assuming the model is saved as model.h5 in the same directory
try:
    model = tf.keras.models.load_model(MODEL_PATH)
    print("Model loaded successfully.")
except Exception as e:
    print(f"Error loading model: {e}")
    model = None

# Class labels mapping to our categories
CLASS_LABELS = {
    0: "healthy",
    1: "yellowing",
    2: "brown_spots",
    3: "powdery",
    4: "holes"
}

# serve static frontend from ./static
if not os.path.exists("static"):
    os.makedirs("static")
templates = Jinja2Templates(directory="static")
app.mount("/static", StaticFiles(directory="static"), name="static")

# Remedies mapping
REMEDIES = {
    "healthy": {
        "title": "Healthy leaf — no obvious disease detected",
        "advice": [
            "Continue regular watering and monitoring.",
            "Maintain proper fertilization and crop rotation.",
            "Perform periodic inspections to catch early issues."
        ]
    },
    "yellowing": {
        "title": "Yellowing (chlorosis) — possible nutrient deficiency or overwatering",
        "advice": [
            "Check soil moisture — avoid waterlogging.",
            "Test soil pH and nutrient levels (N, Mg, Fe).",
            "If nitrogen deficiency suspected, use a balanced N fertilizer.",
            "Ensure good drainage and do not over-fertilize."
        ]
    },
    "brown_spots": {
        "title": "Brown spots / lesions — likely fungal or bacterial infection",
        "advice": [
            "Remove and destroy heavily affected leaves away from the field.",
            "Improve air circulation (prune overcrowded foliage).",
            "Apply recommended fungicide for your crop (follow label instructions).",
            "Rotate crops and avoid overhead irrigation when possible."
        ]
    },
    "powdery": {
        "title": "Powdery appearance — possible powdery mildew (fungal)",
        "advice": [
            "Remove affected leaves and increase airflow.",
            "Apply sulfur- or potassium-bicarbonate-based treatments as recommended.",
            "Avoid excessive nitrogen; water early in the day.",
            "Consider resistant cultivars for future planting."
        ]
    },
    "holes": {
        "title": "Holes / chewing damage — insect pests likely",
        "advice": [
            "Inspect underside of leaves for larvae or pests.",
            "Use mechanical traps or hand-pick large pests.",
            "Use insecticidal soap or neem oil for soft-bodied pests.",
            "Follow integrated pest management (IPM) practices."
        ]
    }
}

def read_imagefile(file) -> np.ndarray:
    image = Image.open(io.BytesIO(file)).convert("RGB")
    # resize to manageable size to speed processing
    image = ImageOps.exif_transpose(image)
    image.thumbnail((800, 800))
    return np.array(image)

def percent_mask(mask):
    # mask is boolean or 0/1
    return float(mask.sum()) / (mask.shape[0] * mask.shape[1])

def detect_symptoms(img_rgb: np.ndarray):
    """
    Uses ML model for disease detection.
    Returns (label, score, details)
    """
    if model is None:
        # Fallback to heuristics if model not loaded
        return detect_symptoms_heuristics(img_rgb)

    # Preprocess image for model
    img = cv2.resize(img_rgb, (224, 224))  # Assuming model expects 224x224
    img = img_to_array(img)
    img = np.expand_dims(img, axis=0)
    img = img / 255.0  # Normalize

    # Predict
    predictions = model.predict(img)
    predicted_class = np.argmax(predictions, axis=1)[0]
    confidence = float(np.max(predictions))

    label = CLASS_LABELS.get(predicted_class, "healthy")

    # For raw_scores, use prediction probabilities
    raw_scores = {CLASS_LABELS[i]: float(predictions[0][i]) for i in range(len(CLASS_LABELS))}

    return label, confidence, {"scores": raw_scores}

def detect_symptoms_heuristics(img_rgb: np.ndarray):
    """
    Fallback: Simple rules-based heuristics
    """
    hsv = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2HSV)

    # yellow mask
    lower_yellow = np.array([15, 40, 90])
    upper_yellow = np.array([45, 255, 255])
    yellow_mask = cv2.inRange(hsv, lower_yellow, upper_yellow)
    yellow_pct = percent_mask(yellow_mask > 0)

    # brown/dark spots mask
    lower_brown = np.array([5, 50, 20])
    upper_brown = np.array([30, 255, 120])
    brown_mask = cv2.inRange(hsv, lower_brown, upper_brown)
    brown_pct = percent_mask(brown_mask > 0)

    # white mask for powdery
    white_mask = cv2.inRange(hsv, np.array([0,0,200]), np.array([255,60,255]))
    white_pct = percent_mask(white_mask > 0)

    # holes detection
    gray = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2GRAY)
    _, th = cv2.threshold(gray, 100, 255, cv2.THRESH_BINARY_INV+cv2.THRESH_OTSU)
    contours, _ = cv2.findContours(th, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    h_area = img_rgb.shape[0] * img_rgb.shape[1]
    small_cnt_area = sum(cv2.contourArea(c) for c in contours if cv2.contourArea(c) < 0.0005 * h_area)
    large_cnt_area = sum(cv2.contourArea(c) for c in contours if cv2.contourArea(c) >= 0.0005 * h_area)
    hole_score = (small_cnt_area + large_cnt_area) / h_area

    scores = {
        "yellowing": yellow_pct,
        "brown_spots": brown_pct,
        "powdery": white_pct,
        "holes": hole_score
    }

    thresholds = {
        "yellowing": 0.06,
        "brown_spots": 0.01,
        "powdery": 0.02,
        "holes": 0.005
    }

    best_label = "healthy"
    best_score = 0.0
    for k, v in scores.items():
        if v >= thresholds[k] and v > best_score:
            best_label = k
            best_score = v

    if best_label == "healthy":
        return best_label, 0.0, {"scores": scores}
    else:
        return best_label, float(best_score), {"scores": scores}

@app.post("/api/predict")
async def predict(file: UploadFile = File(...)):
    contents = await file.read()
    try:
        img = read_imagefile(contents)
    except Exception as e:
        return JSONResponse({"error": "Could not read image. Send a valid JPG/PNG."}, status_code=400)

    label, score, details = detect_symptoms(img)
    remedy = REMEDIES.get(label, REMEDIES["healthy"])

    response = {
        "label": label,
        "confidence": round(score, 4),
        "title": remedy["title"],
        "advice": remedy["advice"],
        "raw_scores": {k: round(v,5) for k,v in details["scores"].items()}
    }
    return JSONResponse(response)

# Serve a simple HTML page
@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    html_path = os.path.join("static", "index.html")
    with open(html_path, "r", encoding="utf-8") as f:
        return HTMLResponse(f.read())
