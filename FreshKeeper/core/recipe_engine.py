import json

STAPLES = {"salt", "oil", "sugar", "soy_sauce", "vinegar", "pepper", "water", "garlic", "ginger"}
SOON_DAYS = 3
MISSING_PENALTY = 0.3

# 1. Load recipes from the recipes.json file
def load_recipes(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

# 2. Check all ingredients and staples in recipes against the known foods and staples
# if any unrecognized ingredient or staple is found, add it to the 'unknown' list
def validate_recipes(recipes, foods_by_name, staples):
    unknown = []
    for recipe in recipes:
        for name in recipe["ingredients"] + recipe["staples"]:
            if name not in foods_by_name and name not in staples:
                unknown.append(f"{recipe['recipe_id']}: {name}")

    return unknown

# 3. Calculate the urgency of each food item based on its remaining days
# the food with fewer remaining days gets higher urgency
def _urgency(remaining_days):
    return 1 / (remaining_days + 1)

# 4. Organize the food items by name and their urgency
def organize_fridge(items):
    fridge = {}

    for record in items:
        if record["zone"] == "discard":
            continue

        u = _urgency(record["remaining_days"])

        # choose the most urgent item from among the same food name
        if record["name"] not in fridge or u > fridge[record["name"]][0]:
            fridge[record["name"]] = (u, record["remaining_days"])

    return fridge

# 5. Recommend recipes based on the available food items and their urgency
def recommend(items, recipes, top_k = 3):
    fridge = organize_fridge(items)
    result = []

    for recipe in recipes:
        matched = []
        missing = []
        
        for name in recipe["ingredients"]:
            if name in fridge:
                matched.append(name)
            else:
                missing.append(name)

        # find if there are urgent ingredients nearing its expiration date among the matched ingredients
        urgent = [name for name in matched if fridge[name][1] <= SOON_DAYS]

        # if no required ingredients are urgent, skip this recipe
        if not urgent:
            continue

        # calculate the score for each recipe based on the ugency of matched ingredients and the penalty for missing ingredients
        score = 0
        for name in matched:
            score = score + fridge[name][0]
        score = score - MISSING_PENALTY * len(missing)

        available = [f"{name} ({fridge[name][1]} day(s) left)" for name in matched]

        # list out the available and missing ingredients for the recipe 
        reason = f"Available: {', '.join(available)}; Missing: {', '.join(missing) if missing else 'None'}"

        result.append(
            {
                "recipe": recipe,
                "score": round(score, 3),
                "reason": reason
             }
        )

    # sort the recommended recipes by score and return the top k recipes
    # the higher the score, the more ugent and suitable the recipe is
    result.sort(key = lambda x: x["score"], reverse = True)

    return result[:top_k]

# 6. Generate daily meal plan that consume as many urgent ingredients as possible
def plan_meals(items, recipes, n_meals = 3):
    fridge = organize_fridge(items)
    covered = set()
    plan = []

    for n in range(n_meals):
        best = None             # the best recipe in the current iteration
        best_gain = 0           # the highest profit in the current iteration
        best_urgent = set()     # the number of urgent ingredients that can be consumed by the best recipe in the current iteration

        for recipe in recipes:
            if recipe in plan:
                continue

            new_urgent = set()

            # the ingredients must be in the fridge, urgent and not yet covered by the previous selected recipes
            for name in recipe["ingredients"]:
                if name in fridge and fridge[name][1] <= SOON_DAYS and name not in covered:
                    # record the new urgent ingredients that can be consumed
                    new_urgent.add(name)
            
            # calculate the gain of the current recipe based on the overall urgency
            gain = 0
            for name in new_urgent:
                gain += fridge[name][0]

            if gain > best_gain:
                best = recipe
                best_gain = gain
                best_urgent = new_urgent

        # break the loop if no more recipes can be selected to consume urgent ingredients
        if best is None:
            break

        plan.append(best)
        covered.update(best_urgent)

    return plan

# 7. Test the recommendation and meal planning functions using sample data
if __name__ == "__main__":
    items = [
        {"name": "tomato", "remaining_days": 1, "zone": "today"},
        {"name": "cucumber", "remaining_days": 2, "zone": "soon"},
        {"name": "banana", "remaining_days": 0, "zone": "today"},
        {"name": "eggplant", "remaining_days": 3, "zone": "soon"},
        {"name": "orange", "remaining_days": 1, "zone": "today"},
        {"name": "milk", "remaining_days": 6, "zone": "fresh"},
        {"name": "pineapple", "remaining_days": 0, "zone": "discard"}
    ]

    recipes = [
        {"recipe_id": "r1", "name": "Tomato Cucumber Salad", "ingredients": ["tomato", "cucumber"]},
        {"recipe_id": "r2", "name": "Banana Milk Smoothie", "ingredients": ["banana", "milk"]},
        {"recipe_id": "r3", "name": "Banana Orange Salad", "ingredients": ["banana", "orange"]},
        {"recipe_id": "r4", "name": "Tomato Eggplant Stew", "ingredients": ["tomato", "eggplant"]},
        {"recipe_id": "r5", "name": "Garlic Eggplant", "ingredients": ["eggplant"]},
        {"recipe_id": "r6", "name": "Orange Yogurt Bowl", "ingredients": ["orange", "yogurt"]},
        {"recipe_id": "r7", "name": "Pineapple Juice", "ingredients": ["pineapple"]},
        {"recipe_id": "r8", "name": "Warm Milk", "ingredients": ["milk"]}
    ]

    results = recommend(items, recipes)
    assert [result["recipe"]["recipe_id"] for result in results] == ["r3", "r2", "r1"]
    assert [result["score"] for result in results] == [1.5, 1.143, 0.833]

    print("Top 3 Recommendations:")
    for result in results:
        print(f"{result['recipe']['name']}\n"
              f"Score: {result['score']}\n"
              f"Reason: {result['reason']}\n")

    plan = plan_meals(items, recipes)
    assert [recipe['recipe_id'] for recipe in plan] == ["r3", "r1", "r4"]

    print("Daily Meal Plan:")
    for recipe in plan:
        print(recipe["name"])

    print("\nAll tests passed!")
