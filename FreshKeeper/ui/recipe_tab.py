import tkinter as tk
from tkinter import ttk
from types import SimpleNamespace
from pathlib import Path
from core import recipe_engine

# 1. Build the recipe recommendation tab
def build_recipe_tab(frame, app):
    header = ttk.Frame(frame)
    header.pack(fill = "x", padx = 18, pady = (16, 8))

    # create the header and page title
    ttk.Label(header, text = "Recipe Recommendation", 
              font = ("Segoe UI", 20, "bold")).pack(anchor="w")

    # create buttons for both recipe recommendation and meal planning
    top = ttk.Frame(header)
    top.pack(fill = "x")

    ttk.Button(top, text = "Find Recipes",
               command = lambda: show_recommendation(app)).pack(side = "left", padx = (0, 8))
    ttk.Button(top, text = "Plan My Meals",
               command = lambda: show_meal_plan(app)).pack(side = "left")

    # create the content area to display recipes
    content = ttk.Frame(frame)
    content.pack(fill = "both", expand = True, padx = 18, pady = (8, 16))

    app.recipe_text = tk.Text(content, wrap = "word", font = ("Segoe UI", 11),
                              background = "#FFFFFF", foreground = "#26352D",
                              padx = 18, pady = 14, relief = "flat", spacing1 = 2, spacing3 = 5)
    
    # add a scrollbar for navigation
    scrollbar = ttk.Scrollbar(content, command = app.recipe_text.yview)
    app.recipe_text.config(yscrollcommand = scrollbar.set)
    scrollbar.pack(side = "right", fill = "y")
    app.recipe_text.pack(side = "left", fill = "both", expand = True)

    # define different text styles for the recipe display
    app.recipe_text.tag_configure("heading", font = ("Segoe UI", 17, "bold"), foreground = "#245C43")
    app.recipe_text.tag_configure("recipe", font = ("Segoe UI", 14, "bold"), foreground = "#245C43")
    app.recipe_text.tag_configure("label", font = ("Segoe UI", 11, "bold"))
    app.recipe_text.tag_configure("urgent", font = ("Segoe UI", 10, "bold"), background = "#FCE8DA", foreground = "#935B20")
    app.recipe_text.tag_configure("alert", font = ("Segoe UI", 10, "bold"), foreground = "#935B20")
    app.recipe_text.tag_configure("note", foreground = "#52665A")
    app.recipe_text.tag_configure("line", foreground = "#D1D5DB")

# 2. Organize available food items by name and remaining days
def available_foods(items):
    foods = {}

    for item in items:
        if item["zone"] == "discard" or item["remaining_days"] < 0:
            continue

        name = item["name"]
        days = item["remaining_days"]

        # keep the item with the fewest remaining days for each food name
        if name not in foods or days < foods[name]:
            foods[name] = days

    return foods

# 3. Format the food name
def food_label(name):
    return name.replace("_", " ").capitalize()

# 4. Convert a list of ingredients into readable text
def food_list(ingredients):
    ingre = [food_label(ingredient) for ingredient in ingredients]
    
    return ", ".join(ingre)

# 5. Display the details of each recipe
def display_recipe(text, recipe, foods, urgent):

    # display the recipe name and estimated cooking time
    text.insert("end", f"{recipe['name']}\n", "recipe")
    text.insert("end", f"{recipe['minutes']} min\n", "note")

    # highlight the ingredients that should be used soon
    if urgent:
        text.insert("end", f"Use soon: {food_list(urgent)}", "urgent")
        text.insert("end", "\n")
    
    # identify and display the missing ingredients
    missing = []

    for ingredient in recipe["ingredients"]:
        if ingredient not in foods:
            missing.append(ingredient)
    
    if missing:
        text.insert("end", "Missing ingredients: ", "alert")
        text.insert("end", (food_list(missing)) + "\n")

    # display the required ingredients
    text.insert("end", "\nIngredients\n", "label")
    text.insert("end", (food_list(recipe["ingredients"])) + "\n")

    # display the required cooking staples
    if recipe["staples"]:
        text.insert("end", "\nStaples\n", "label")
        text.insert("end", food_list(recipe['staples']) + "\n")
    
    # display the cooking steps
    text.insert("end", "\nHow to make it\n", "label")
    for i, step in enumerate(recipe["steps"], start = 1):
        text.insert("end", f"{i}. {step}\n")

    text.insert("end", "\n" + "─" * 40 + "\n\n", "line")

# 6. Generate and display the recommended recipes
def show_recommendation(app):

    # get the inventory and generate recipe recommendations
    items = app.inv["items"]
    results = recipe_engine.recommend(items, app.recipes)
    foods = available_foods(items)

    # clear the previous results and display the section heading
    app.recipe_text.delete("1.0", "end")
    app.recipe_text.insert("end", "Picked for your fridge\n", "heading")
    app.recipe_text.insert("end", "Use what you have before it goes to waste.\n", "note")

    app.recipe_text.insert("end", "─" * 50 + "\n\n", "line")
    
    # display a message if no suitable recipes are found
    if not results:
        app.recipe_text.insert("end", "Good news! Nothing in your fridge is expiring soon.\n")

    # display each recommended recipe
    for result in results:
        recipe = result["recipe"]
        urgent = []

        # identify ingredients that are expiring soon
        for ingredient in recipe["ingredients"]:
            if ingredient in foods and foods[ingredient] <= recipe_engine.SOON_DAYS:
                urgent.append(ingredient)

        display_recipe(app.recipe_text, recipe, foods, urgent)

# 7. Generate and display a daily meal plan
def show_meal_plan(app):

    # generate a meal plan based on the current inventory
    items = app.inv["items"]
    plan = recipe_engine.plan_meals(items, app.recipes)
    foods = available_foods(items)
    used = set()

    # clear the previous results and display the section heading
    app.recipe_text.delete("1.0", "end")
    app.recipe_text.insert("end", "Your meal ideas\n", "heading")
    app.recipe_text.insert("end", "A little inspiration for your next meal.\n", "note")

    app.recipe_text.insert("end", "─" * 50 + "\n\n", "line")
    
    # display a message if no suitable meal plan is found
    if not plan:
        app.recipe_text.insert("end", "No matching recipes yet. Add more ingredients and try again!\n")

    # display each recipe in the meal plan
    for recipe in plan:
        urgent = []

        for ingredient in recipe["ingredients"]:
            if ingredient in foods:

                # collect urgent ingredients that have not been covered by previous recipe
                if foods[ingredient] <= recipe_engine.SOON_DAYS and ingredient not in used:
                    urgent.append(ingredient)
                    used.add(ingredient)
            
        display_recipe(app.recipe_text, recipe, foods, urgent)

# 8. Test the recipe tab using sample inventory data
if __name__ == "__main__":
    base = Path(__file__).resolve().parent.parent
    recipes_path = base/"data"/"recipes.json"

    items = [
        {"name": "tomato", "remaining_days": 1, "zone": "today"},
        {"name": "cucumber", "remaining_days": 2, "zone": "soon"},
        {"name": "banana", "remaining_days": 0, "zone": "today"},
        {"name": "eggplant", "remaining_days": 3, "zone": "soon"},
        {"name": "orange", "remaining_days": 1, "zone": "today"},
        {"name": "milk", "remaining_days": 6, "zone": "fresh"},
        {"name": "pineapple", "remaining_days": 0, "zone": "discard"}
    ]

    # create a temporary app object for independent testing
    app = SimpleNamespace(
        inv = {"items": items},
        recipes = recipe_engine.load_recipes(recipes_path)
    )

    # create the test window
    root = tk.Tk()
    root.title("FreshKeeper - Recipe Tab Test")
    root.geometry("850x600")
    frame = ttk.Frame(root)
    frame.pack(fill = "both", expand = True)

    build_recipe_tab(frame, app)
    root.mainloop()
    