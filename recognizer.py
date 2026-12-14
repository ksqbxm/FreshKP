"""Load the trained two-output model and predict food type and freshness."""
# Refer: https://www.tensorflow.org/tutorials/images/transfer_learning （模型保存与加载）

import json
import os

import numpy as np
import tensorflow as tf
from PIL import Image

IMAGE_SIZE = (224, 224)

_model = None
_labels = None

#Load the model and label names; on failure leave the model unavailable
def load_model(model_path, labels_path):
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

#Check if the model has been loaded successfully.
def is_available():
    return _model is not None

#Predict an image; return {"food", "food_conf", "fresh_probs"}.
def predict(image_path):
    #Step1: Recognize photo
    img = Image.open(image_path).convert("RGB").resize(IMAGE_SIZE)

    #Step2:Convert the photo to RGB formula and resize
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
