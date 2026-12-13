
import os

# Get the root directory of the project
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Model paths
MODEL_PATH = os.path.join(BASE_DIR, "model", "fridge_model.keras")
LABELS_PATH = os.path.join(BASE_DIR, "model", "labels.json")

# Data file paths
FOODS_PATH = os.path.join(BASE_DIR, "data", "foods.json")
RECIPES_PATH = os.path.join(BASE_DIR, "data", "recipes.json")
INVENTORY_PATH = os.path.join(BASE_DIR, "data", "inventory.json")

# Image directories
IMAGES_DIR = os.path.join(BASE_DIR, "data", "images")
SAMPLE_DIR = os.path.join(BASE_DIR, "sample_images")

# Food zone colors
ZONE_COLORS = {"fresh": "#c8e6c9","soon": "#fff59d","today": "#ef9a9a","discard": "#e0e0e0"}

# Food zone names
ZONE_NAMES = {
    "fresh": "Fresh",
    "soon": "Eat within 3 days",
    "today": "Expected exprire today",
    "discard": "Recommend to throw"
}
