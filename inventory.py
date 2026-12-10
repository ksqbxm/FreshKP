
import json
import os
import uuid
from datetime import date

# 1. Load food data and organize it by food name
def load_foods(path):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    foods_by_name = {}

    for item in data:
        foods_by_name[item["name"]] = item

    return foods_by_name


# 2. Create an empty inventory structure
def _empty_inventory():
    return {
        "sim_offset_days": 0,
        "items": [],
        "removed": []
    }


# 3. Load inventory data and handle corrupted files
def load_inventory(path):
    if os.path.exists(path) == False:
        return _empty_inventory()

    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    except json.JSONDecodeError:
        print("Inventory file is corrupted. Backed up as inventory_broken.json")

        broken_path = os.path.join(
            os.path.dirname(path),
            "inventory_broken.json"
        )

        os.replace(path, broken_path)

        return _empty_inventory()


# 4. Save inventory data to a JSON file
def save_inventory(inv, path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(inv, f, indent=2)


# 5. Create a new food record
def make_record(name, source, storage, today, image_path, fresh_fields):
    record = {
        "id": uuid.uuid4().hex[:8],
        "name": name,
        "source": source,
        "storage": storage,
        "added_date": today.isoformat(),
        "image_path": image_path
    }

    record.update(fresh_fields)

    return record


# 6. Add a food record to the inventory
def add_item(inv, record):
    inv["items"].append(record)


# 7. Find a food record by its ID
def get_item(inv, item_id):
    for record in inv["items"]:
        if record["id"] == item_id:
            return record

    return None


# 8. Remove a food record and save its removal details
def remove_item(inv, item_id, reason, today):
    record = get_item(inv, item_id)

    if record is None:
        return False

    inv["items"].remove(record)

    inv["removed"].append({
        "id": item_id,
        "name": record["name"],
        "reason": reason,
        "date": today.isoformat()
    })

    return True


# 9. Sort inventory items by remaining shelf life
def sorted_items(inv):
     return sorted(inv["items"],key=lambda item: item.get("remaining_days", 999))


# 10. Calculate food waste statistics and freshness zones
def waste_stats(inv):
    eaten = sum(1 for item in inv["removed"] if item["reason"] == "eaten")
    wasted = sum(1 for item in inv["removed"] if item["reason"] == "wasted")

    total = eaten + wasted
    if total > 0:
        waste_rate = wasted / total
    else:
        waste_rate = 0.0

    zones = {
        "fresh": 0,
        "soon": 0,
        "today": 0,
        "discard": 0
    }

    for record in inv["items"]:
        zones[record["zone"]] += 1

    return {
        "eaten": eaten,
        "wasted": wasted,
        "waste_rate": round(waste_rate, 3),
        "zones": zones
    }


if __name__ == "__main__":
    # 11. Prepare the test environment
    test_path = "test_inventory.json"
    today = date.today()
    inv = _empty_inventory()

    fresh_fields = {
        "last_scan_date": today.isoformat(),
        "last_scan_score": 0.0,
        "spoilage_score": 0.0,
        "remaining_days": 5.0,
        "zone": "fresh",
        "history": []
    }

    # 12. Create three fake food records
    fake_data = [
        make_record("banana", "manual", "room", today, "", fresh_fields.copy()),
        make_record("milk", "manual", "fridge", today, "", fresh_fields.copy()),
        make_record("orange", "manual", "fridge", today, "", fresh_fields.copy())
    ]

    # 13. Test adding food records
    for record in fake_data:
        add_item(inv, record)

    assert len(inv["items"]) == 3
    print("Add item test passed")

    # 14. Test removing an existing food record
    item_id = inv["items"][0]["id"]
    assert remove_item(inv, item_id, "eaten", today) == True
    assert len(inv["items"]) == 2
    assert len(inv["removed"]) == 1

    print("Remove item test passed")

    # 15. Test removing a non-existing food record
    assert remove_item(inv, "invalid_id", "wasted", today) == False
    print("Invalid item test passed")

    # 16. Test saving and loading inventory data
    save_inventory(inv, test_path)
    loaded_inv = load_inventory(test_path)
    assert loaded_inv == inv

    print("Save and load test passed")

    # 17. Test handling a corrupted JSON file
    with open(test_path, "w", encoding="utf-8") as f:
        f.write("invalid json data")

    broken_inv = load_inventory(test_path)

    assert broken_inv == _empty_inventory()

    broken_path = os.path.join(
        os.path.dirname(test_path),
        "inventory_broken.json"
    )

    assert os.path.exists(broken_path)

    print("Corrupted file test passed")

    # 18. Test calculating food waste statistics
    stats = waste_stats(inv)

    assert stats["eaten"] == 1

    print("Waste statistics test passed")

    # 19. Remove the temporary test file
    os.remove(broken_path)

    print("All tests passed")
