import tkinter as tk
from tkinter import ttk
from types import SimpleNamespace
from pathlib import Path
import recipe_engine

def build_recipe_tab(frame, app):
    header = ttk.Frame(frame)
    header.pack(fill = "x", padx = 18, pady = (16, 8))

    ttk.Label(header, text = "Recipe Recommendation", 
              font = ("Segoe UI", 20, "bold")).pack(anchor="w")

    top = ttk.Frame(header)
    top.pack(fill = "x")

    ttk.Button(top, text = "Find Recipes",
               command = lambda: show_recommendation(app)).pack(side = "left", padx = (0, 8))
    ttk.Button(top, text = "Plan My Meals",
               command = lambda: show_meal_plan(app)).pack(side = "left")

    content = ttk.Frame(frame)
    content.pack(fill = "both", expand = True, padx = 18, pady = (8, 16))

    app.recipe_text = tk.Text(content, wrap = "word", font = ("Segoe UI", 11),
                              background = "#FFFFFF", foreground = "#26352D",
                              padx = 18, pady = 14, relief = "flat", spacing1 = 2, spacing3 = 5)
    scrollbar = ttk.Scrollbar(content, command = app.recipe_text.yview)
    app.recipe_text.config(yscrollcommand = scrollbar.set)
    scrollbar.pack(side = "right", fill = "y")
    app.recipe_text.pack(side = "left", fill = "both", expand = True)

    app.recipe_text.tag_configure("heading", font = ("Segoe UI", 17, "bold"), foreground = "#245C43")
    app.recipe_text.tag_configure("recipe", font = ("Segoe UI", 14, "bold"), foreground = "#245C43")
    app.recipe_text.tag_configure("label", font = ("Segoe UI", 11, "bold"))
    app.recipe_text.tag_configure("urgent", font = ("Segoe UI", 10, "bold"), background = "#FCE8DA", foreground = "#935B20")
    app.recipe_text.tag_configure("alert", font = ("Segoe UI", 10, "bold"), foreground = "#935B20")
    app.recipe_text.tag_configure("note", foreground = "#52665A")
    app.recipe_text.tag_configure("line", foreground = "#D1D5DB")

def available_foods(items):
    foods = {}

    for item in items:
        if item["zone"] == "discard" or item["remaining_days"] < 0:
            continue

        name = item["name"]
        days = item["remaining_days"]

        if name not in foods or days < foods[name]:
            foods[name] = days

    return foods

def food_label(name):
    return name.replace("_", " ").capitalize()

def food_list(ingredients):
    ingre = [food_label(ingredient) for ingredient in ingredients]
    
    return ", ".join(ingre)

def display_recipe(text, recipe, number, foods, urgent):
    text.insert("end", f"{recipe['name']}\n", "recipe")
    text.insert("end", f"{recipe['minutes']} min\n", "note")

    if urgent:
        text.insert("end", f"Use soon: {food_list(urgent)}", "urgent")
        text.insert("end", "\n")
    
    missing = []

    for ingredient in recipe["ingredients"]:
        if ingredient not in foods:
            missing.append(ingredient)
    
    if missing:
        text.insert("end", "Missing ingredients: ", "alert")
        text.insert("end", (food_list(missing)) + "\n")



    text.insert("end", "\nIngredients\n", "label")
    text.insert("end", (food_list(recipe["ingredients"])) + "\n")

    if recipe["staples"]:
        text.insert("end", "\nStaples\n", "label")
        text.insert("end", food_list(recipe['staples']) + "\n")
    
    text.insert("end", "\nHow to make it\n", "label")
    for i, step in enumerate(recipe["steps"], start = 1):
        text.insert("end", f"{i}. {step}\n")

    text.insert("end", "\n" + "─" * 40 + "\n\n", "line")

def show_recommendation(app):
    items = app.inv["items"]
    results = recipe_engine.recommend(items, app.recipes)
    foods = available_foods(items)

    app.recipe_text.delete("1.0", "end")
    app.recipe_text.insert("end", "Picked for your fridge\n", "heading")
    app.recipe_text.insert("end", "Use what you have before it goes to waste.\n", "note")

    app.recipe_text.insert("end", "─" * 50 + "\n\n", "line")
    
    if not results:
        app.recipe_text.insert("end", "Good news! Nothing in your fridge is expiring soon.\n")

    for i, result in enumerate(results, start = 1):
        recipe = result["recipe"]
        urgent = []

        for ingredient in recipe["ingredients"]:
            if ingredient in foods and foods[ingredient] <= recipe_engine.SOON_DAYS:
                urgent.append(ingredient)

        display_recipe(app.recipe_text, recipe, i, foods, urgent)

def show_meal_plan(app):
    items = app.inv["items"]
    plan = recipe_engine.plan_meals(items, app.recipes)
    foods = available_foods(items)
    used = set()
    shop_for = set()

    app.recipe_text.delete("1.0", "end")
    app.recipe_text.insert("end", "Your meal ideas\n", "heading")
    app.recipe_text.insert("end", "A little inspiration for your next meal.\n", "note")

    app.recipe_text.insert("end", "─" * 50 + "\n\n", "line")
    
    if not plan:
        app.recipe_text.insert("end", "No matching recipes yet. Add more ingredients and try again!\n")

    for i, recipe in enumerate(plan, start = 1):
        urgent = []

        for ingredient in recipe["ingredients"]:
            if ingredient in foods:
                if foods[ingredient] <= recipe_engine.SOON_DAYS and ingredient not in used:
                    urgent.append(ingredient)
                    used.add(ingredient)
            else:
                shop_for.add(ingredient)

        display_recipe(app.recipe_text, recipe, i, foods, urgent)

if __name__ == "__main__":
    base = Path(__file__).resolve().parent
    recipes_path = base/"data"/"recipes.json"

    items = [
        {"name": "tomato", "remaining_days": 1, "zone": "soon"},
        {"name": "cucumber", "remaining_days": 2, "zone": "soon"},
        {"name": "banana", "remaining_days": 0, "zone": "today"},
        {"name": "eggplant", "remaining_days": 3, "zone": "soon"},
        {"name": "orange", "remaining_days": 1, "zone": "soon"},
        {"name": "milk", "remaining_days": 6, "zone": "fresh"},
        {"name": "pineapple", "remaining_days": 0, "zone": "discard"}
    ]

    app = SimpleNamespace(
        inv = {"items": items},
        recipes = recipe_engine.load_recipes(recipes_path)
    )

    root = tk.Tk()
    root.title("FreshKeeper - Recipe Tab Test")
    root.geometry("850x600")
    frame = ttk.Frame(root)
    frame.pack(fill = "both", expand = True)
    build_recipe_tab(frame, app)
    root.mainloop()
    