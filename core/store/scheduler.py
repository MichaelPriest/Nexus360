"""Pure host scheduling policy; claiming jobs requires an atomic queue operation."""
def select_job(jobs, gaming=False, allow_during_games=True):
    if gaming and not allow_during_games:
        return None
    if any(j.get("state") in ("transferring", "verifying", "installing") for j in jobs):
        return None
    candidates = []
    for j in jobs:
        if j.get("state") != "queued":
            continue
        priority = j.get("priority", 0)
        if type(priority) is not int or not 0 <= priority <= 2:
            raise ValueError("invalid priority")
        candidates.append(j)
    if not candidates:
        return None
    return min(candidates, key=lambda j: (-j.get("priority", 0), j["created_at"], j["id"]))["id"]
