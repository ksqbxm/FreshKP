"""Freshness algorithm: spoilage score -> remaining days -> zone, with rescan correction."""
# 参考: https://docs.python.org/3/library/datetime.html （date、timedelta、fromisoformat）

from datetime import date, timedelta

DISCARD_THRESHOLD = 0.8   # score at which food is no longer edible
SEMI_WEIGHT = 0.5         # "semi" probability counts as half spoiled
PHOTO_WEIGHT = 0.7        # on rescan, photo score weighs 70%, time-based estimate 30%
SOON_DAYS = 3             # remaining <= 3 days -> "soon" zone
LOW_CONF = 0.6            # food confidence below this asks the user to confirm


def app_today(offset_days):
    """Return today's (simulated) date: real date plus offset_days."""
    return date.today() + timedelta(days=offset_days)


def spoilage_from_probs(fresh_probs):
    """Convert {"fresh","semi","rotten"} probabilities to a 0-1 spoilage score."""
    return SEMI_WEIGHT * fresh_probs.get("semi", 0) + fresh_probs.get("rotten", 0)


def _rate(food_entry, storage):
    """Return spoilage increase per day for a food under the given storage."""
    key = "room_days" if storage == "room" else "fridge_days"
    days = food_entry.get(key) or 0
    if days <= 0:
        days = 1
    return DISCARD_THRESHOLD / days


def _status(last_score, last_date, rate, today):
    """Return (current score, remaining days, zone) projected from the last scan."""
    days_passed = max(0, (today - last_date).days)
    score = min(1.0, last_score + rate * days_passed)
    remaining = max(0.0, (DISCARD_THRESHOLD - score) / rate)
    if score >= DISCARD_THRESHOLD or remaining <= 0:
        zone = "discard"
    elif remaining < 1:
        zone = "today"
    elif remaining <= SOON_DAYS:
        zone = "soon"
    else:
        zone = "fresh"
    return round(score, 3), round(remaining, 1), zone


def needs_confirmation(prediction):
    """Return True if the food confidence is too low and the user should confirm."""
    return prediction["food_conf"] < LOW_CONF


def new_freshness_fields(prediction, food_entry, storage, today):
    """Build freshness fields for a new record; prediction is None for manual entry."""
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
    """Recompute spoilage_score, remaining_days and zone of a record in place."""
    last_date = date.fromisoformat(record["last_scan_date"])
    rate = _rate(food_entry, record["storage"])
    score, remaining, zone = _status(record["last_scan_score"], last_date, rate, today)
    record["spoilage_score"] = score
    record["remaining_days"] = remaining
    record["zone"] = zone


def refresh_all(items, foods_by_name, today):
    """Refresh every record; skip (with a warning) foods missing from foods_by_name."""
    for record in items:
        food_entry = foods_by_name.get(record["name"])
        if food_entry is None:
            print("warning: unknown food, skipped:", record["name"])
            continue
        refresh_record(record, food_entry, today)


def rescan(record, prediction, food_entry, today):
    """Blend a new photo score with the time-based estimate and update the record in place."""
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
        """Build a test record whose photo spoilage score equals score."""
        pred = {"food": "tomato", "food_conf": 0.9,
                "fresh_probs": {"fresh": 1 - score, "semi": 0.0, "rotten": score}}
        rec = new_freshness_fields(pred, entry, storage, today)
        rec.update({"name": "tomato", "storage": storage})
        return rec

    # 1. formula ①
    s = spoilage_from_probs({"fresh": 0.55, "semi": 0.35, "rotten": 0.10})
    assert abs(s - 0.275) < 0.01, "test 1 failed"

    # 2. tomato 1: very fresh
    t1 = make(0.05)
    assert abs(t1["remaining_days"] - 9.4) < 0.01 and t1["zone"] == "fresh", "test 2 failed"

    # 3. tomato 2: spotted
    t2 = make(0.40)
    assert abs(t2["remaining_days"] - 5.0) < 0.01 and t2["zone"] == "fresh", "test 3 failed"

    # 4. tomato 2 after 3 days
    day3 = today + timedelta(days=3)
    refresh_record(t2, tomato, day3)
    assert abs(t2["spoilage_score"] - 0.64) < 0.01, "test 4 score failed"
    assert abs(t2["remaining_days"] - 2.0) < 0.01 and t2["zone"] == "soon", "test 4 failed"

    # 5. rescan after 3 days, photo score 0.70
    rescan(t2, {"food_conf": 0.9, "fresh_probs": {"fresh": 0.0, "semi": 0.6, "rotten": 0.4}},
           tomato, day3)
    assert abs(t2["spoilage_score"] - 0.682) < 0.01, "test 5 score failed"
    assert abs(t2["remaining_days"] - 1.5) < 0.06 and t2["zone"] == "soon", "test 5 failed"
    assert len(t2["history"]) == 2, "test 5 history failed"

    # 6. manual entry
    manual = new_freshness_fields(None, tomato, "fridge", today)
    assert manual["spoilage_score"] == 0 and manual["zone"] == "fresh", "test 6 failed"

    # 7. already rotten in photo
    assert make(0.9)["zone"] == "discard", "test 7 failed"

    # 8. 30 days later: score capped at 1.0, remaining not negative
    t8 = make(0.05)
    refresh_record(t8, tomato, today + timedelta(days=30))
    assert t8["spoilage_score"] == 1.0 and t8["remaining_days"] == 0, "test 8 failed"

    # 9. room storage spoils faster than fridge
    assert make(0.05, "room")["remaining_days"] < make(0.05)["remaining_days"], "test 9 failed"

    # 10. zero shelf life does not divide by zero
    make(0.05, entry={"name": "x", "fridge_days": 0, "room_days": 0})

    print("all tests passed")
