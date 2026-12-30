from datetime import datetime, timedelta, timezone


def _utcnow() -> datetime:
    """Naive UTC timestamp, matching how task deadlines are stored."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def priority_score(task, now: datetime) -> float:
    score = task.priority * 10
    if task.deadline:
        hours = (task.deadline - now).total_seconds() / 3600
        score += 60 if hours <= 0 else 45 if hours < 24 else 25 if hours < 72 else 10
    return score


def build_schedule(tasks, start_hour=9, end_hour=21, break_min=10):
    now = _utcnow()
    cursor = max(now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1),
                 now.replace(hour=start_hour, minute=0, second=0, microsecond=0))
    end = now.replace(hour=end_hour, minute=0, second=0, microsecond=0)
    plan, unscheduled = [], []
    for t in sorted([t for t in tasks if not t.done], key=lambda t: -priority_score(t, now)):
        finish = cursor + timedelta(minutes=t.duration_min)
        if finish > end:
            unscheduled.append({"id": t.id, "title": t.title})
            continue
        plan.append({"id": t.id, "title": t.title, "priority": t.priority,
                     "start": cursor.strftime("%H:%M"), "end": finish.strftime("%H:%M")})
        cursor = finish + timedelta(minutes=break_min)
    return {"schedule": plan, "unscheduled": unscheduled}
