"""Load the model and predict food type and freshness."""

import json
import os

import numpy as np
import tensorflow as tf
from PIL import Image

IMAGE_SIZE = (224, 224)

_model = None
_labels = None

def load_model(model_path, labels_path):
    """Load the model and labels, and return False if it fails."""
    global _model, _labels

    try:
        _model = tf.keras.models.load_model(model_path)
        
        with open(labels_path, encoding="utf-8") as f:
            _labels = json.load(f)
        return True
    
    except Exception as e:
        print("Model Load Failed:", e)
        _model = None
        _labels=None
        return False

def is_available():
    """Check if the model is loaded."""
    return _model is not None

def predict(image_path):
    """Predict the food type and freshness of a photo."""
    # Open the photo, convert it to RGB, and resize it
    img = Image.open(image_path).convert("RGB").resize(IMAGE_SIZE)

    # Add a batch dimension and predict
    arr = np.expand_dims(np.array(img, dtype="float32"), axis=0)
    out = _model.predict(arr, verbose=0)
    
    food_probs = out["food"][0]
    fresh_probs = out["fresh"][0]
    food_id = int(np.argmax(food_probs))
    
    return {
        "food": _labels["foods"][food_id],
        "food_conf": float(food_probs[food_id]),
        "fresh_probs": {
            "fresh": float(fresh_probs[0]),
            "semi": float(fresh_probs[1]),
            "rotten": float(fresh_probs[2]),
        },
    }

if __name__ == "__main__":
    load_model("model/fridge_model.keras", "model/labels.json")
    if is_available():
        for name in sorted(os.listdir("sample_images")):
            print(name, predict(os.path.join("sample_images", name)))
