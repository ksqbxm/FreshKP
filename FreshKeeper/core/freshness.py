"""Work out how fresh food is and how many days are left."""

from datetime import date, timedelta

DISCARD_THRESHOLD = 0.8   # Too spoiled to eat at this score
SEMI_WEIGHT = 0.5         # Semi-fresh counts as half spoiled
PHOTO_WEIGHT = 0.7        # Trust the new photo 70 percent, the time estimate 30 percent
SOON_DAYS = 3             # Eat soon if this many days are left or fewer
LOW_CONF = 0.6            # Ask the user below this confidence


def app_today(offset_days):
    """Return today's date plus the simulated offset."""
    return date.today() + timedelta(days=offset_days)


def spoilage_from_probs(fresh_probs):
    """Turn freshness probabilities into a spoilage score from 0 to 1."""
    return SEMI_WEIGHT * fresh_probs.get("semi", 0) + fresh_probs.get("rotten", 0)


def _rate(food_entry, storage):
    """Return how much the score goes up per day."""
    key = "room_days" if storage == "room" else "fridge_days"
    days = food_entry.get(key) or 0
    if days <= 0:
        days = 1
    return DISCARD_THRESHOLD / days


def _status(last_score, last_date, rate, today):
    """Return the current score, days left, and zone."""
    days_passed = max(0, (today - last_date).days)
    score = min(1.0, last_score + rate * days_passed)
    # Round first so the zone always matches the days shown
    remaining = round(max(0.0, (DISCARD_THRESHOLD - score) / rate), 1)
    if score >= DISCARD_THRESHOLD or remaining <= 0:
        zone = "discard"
    elif remaining <= 1:
        zone = "today"
    elif remaining <= SOON_DAYS:
        zone = "soon"
    else:
        zone = "fresh"
    return round(score, 3), remaining, zone


def needs_confirmation(prediction):
    """Check if the food guess is too unsure."""
    return prediction["food_conf"] < LOW_CONF


def new_freshness_fields(prediction, food_entry, storage, today):
    """Build freshness fields for a new food, from a photo or by hand."""
    if prediction is None:
        score, scan_type = 0.0, "manual"
    else:
        score, scan_type = spoilage_from_probs(prediction["fresh_probs"]), "photo"
    cur_score, remaining, zone = _status(score, today, _rate(food_entry, storage), today)
    return {
        "last_scan_date": today.isoformat(),
        "last_scan_score": round(score, 3),
        "spoilage_score": cur_score,
        "remaining_days": remaining,
        "zone": zone,
        "history": [{"date": today.isoformat(), "score": round(score, 3), "type": scan_type}],
    }


def refresh_record(record, food_entry, today):
    """Update one record to today's score, days left, and zone."""
    last_date = date.fromisoformat(record["last_scan_date"])
    rate = _rate(food_entry, record["storage"])
    score, remaining, zone = _status(record["last_scan_score"], last_date, rate, today)
    record["spoilage_score"] = score
    record["remaining_days"] = remaining
    record["zone"] = zone


def refresh_all(items, foods_by_name, today):
    """Update all records and skip unknown foods."""
    for record in items:
        food_entry = foods_by_name.get(record["name"])
        if food_entry is None:
            print("warning: unknown food, skipped:", record["name"])
            continue
        refresh_record(record, food_entry, today)


def rescan(record, prediction, food_entry, today):
    """Mix the new photo score with the time estimate."""
    refresh_record(record, food_entry, today)
    predicted = record["spoilage_score"]
    photo = spoilage_from_probs(prediction["fresh_probs"])
    new_score = round(PHOTO_WEIGHT * photo + (1 - PHOTO_WEIGHT) * predicted, 3)
    record["last_scan_date"] = today.isoformat()
    record["last_scan_score"] = new_score
    record["history"].append({"date": today.isoformat(), "score": new_score, "type": "rescan"})
    refresh_record(record, food_entry, today)


if __name__ == "__main__":
    tomato = {"name": "tomato", "fridge_days": 10, "room_days": 5}
    today = date(2026, 12, 9)

    def make(score, storage="fridge", entry=tomato):
        """Make a test record with the given score."""
        pred = {"food": "tomato", "food_conf": 0.9,
                "fresh_probs": {"fresh": 1 - score, "semi": 0.0, "rotten": score}}
        rec = new_freshness_fields(pred, entry, storage, today)
        rec.update({"name": "tomato", "storage": storage})
        return rec

    # Test 1: score from probabilities
    s = spoilage_from_probs({"fresh": 0.55, "semi": 0.35, "rotten": 0.10})
    assert abs(s - 0.275) < 0.01, "test 1 failed"

    # Test 2: very fresh tomato
    t1 = make(0.05)
    assert abs(t1["remaining_days"] - 9.4) < 0.01 and t1["zone"] == "fresh", "test 2 failed"

    # Test 3: tomato with spots
    t2 = make(0.40)
    assert abs(t2["remaining_days"] - 5.0) < 0.01 and t2["zone"] == "fresh", "test 3 failed"

    # Test 4: same tomato after 3 days
    day3 = today + timedelta(days=3)
    refresh_record(t2, tomato, day3)
    assert abs(t2["spoilage_score"] - 0.64) < 0.01, "test 4 score failed"
    assert abs(t2["remaining_days"] - 2.0) < 0.01 and t2["zone"] == "soon", "test 4 failed"

    # Test 5: rescan after 3 days
    rescan(t2, {"food_conf": 0.9, "fresh_probs": {"fresh": 0.0, "semi": 0.6, "rotten": 0.4}},
           tomato, day3)
    assert abs(t2["spoilage_score"] - 0.682) < 0.01, "test 5 score failed"
    assert abs(t2["remaining_days"] - 1.5) < 0.06 and t2["zone"] == "soon", "test 5 failed"
    assert len(t2["history"]) == 2, "test 5 history failed"

    # Test 6: manual entry
    manual = new_freshness_fields(None, tomato, "fridge", today)
    assert manual["spoilage_score"] == 0 and manual["zone"] == "fresh", "test 6 failed"

    # Test 7: already rotten in the photo
    assert make(0.9)["zone"] == "discard", "test 7 failed"

    # Test 8: after 30 days, score stops at 1 and days stop at 0
    t8 = make(0.05)
    refresh_record(t8, tomato, today + timedelta(days=30))
    assert t8["spoilage_score"] == 1.0 and t8["remaining_days"] == 0, "test 8 failed"

    # Test 9: food spoils faster at room temperature
    assert make(0.05, "room")["remaining_days"] < make(0.05)["remaining_days"], "test 9 failed"

    # Test 10: zero shelf life does not crash
    make(0.05, entry={"name": "x", "fridge_days": 0, "room_days": 0})

    # Test 11: zones change in order as days pass
    t11, zones = make(0.0), []
    for days in range(11):
        refresh_record(t11, tomato, today + timedelta(days=days))
        zones.append(t11["zone"])
    assert zones == ["fresh"] * 7 + ["soon"] * 2 + ["today", "discard"], "test 11 failed"

    print("all tests passed")
