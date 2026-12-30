"""Planification par règles. Ne déplace que des séances de travail, et n'écrit rien."""
from datetime import date, timedelta

from django.utils import timezone

from learning.models import QuizAttempt

from .imports.grid import similar
from .models import Availability, CourseException, Event, RecurringEvent, StudySession, Task


def mins(t):
    return t.hour * 60 + t.minute


def clock(m):
    return f"{m // 60:02d}:{m % 60:02d}"


def fixed(user, day):
    """Cours et événements d'un jour : (début, fin, titre, type, id)."""
    courses = RecurringEvent.objects.filter(owner=user, weekday=day.weekday(), valid_from__lte=day, valid_to__gte=day)
    events = Event.objects.filter(owner=user, date=day)
    changes = CourseException.objects.filter(owner=user)
    rows = [(mins(x.start), mins(x.end), x.title, "cours", x.id)
            for x in courses.exclude(pk__in=changes.filter(date=day).values("course"))]
    rows += [(mins(c.new_start or c.course.start), mins(c.new_end or c.course.end), c.course.title, "cours", c.course_id)
             for c in changes.filter(new_date=day).select_related("course")]
    return rows + [(mins(x.start), mins(x.end), x.title, "event", x.id) for x in events]


def overlaps(start, end, busy, pause=0):
    return next((b for b in busy if start < b[1] + pause and end > b[0] - pause), None)


def allowed(user, day, start, end):
    """Dans une disponibilité, et hors des créneaux à éviter."""
    rows = [(mins(a.start), mins(a.end), a.level) for a in Availability.objects.filter(owner=user, weekday=day.weekday())]
    return (any(s <= start and end <= e for s, e, level in rows if level != "avoid")
            and not overlaps(start, end, [r for r in rows if r[2] == "avoid"]))


def now():
    t = timezone.localtime()
    return t.date(), t.hour * 60 + t.minute


def propose(user, first, length=60, pause=15, daily_max=240, span=7, earliest=0, latest=1440, priority=1, categories=None, revision=60):
    today, minute = now()
    first = max(first, today)
    days = [first + timedelta(n) for n in range(span)]
    busy = {d: fixed(user, d) for d in days}
    planned, moves = {}, []
    for s in StudySession.objects.filter(owner=user, done=True):
        planned[s.task_id] = planned.get(s.task_id, 0) + mins(s.end) - mins(s.start)
    for s in StudySession.objects.filter(owner=user, task__done=False, done=False).select_related("task").order_by("date", "start"):
        start, end = mins(s.start), mins(s.end)
        future = (s.date, start) >= (today, minute)
        day_busy = busy.get(s.date) or fixed(user, s.date)
        clash = overlaps(start, end, day_busy) if future else None
        late = s.task.due_date and s.date > s.task.due_date >= today
        if future and (clash or late or not allowed(user, s.date, start, end)):
            reason = f"Conflit avec « {clash[2]} »" if clash else "Après l'échéance" if late else "Hors de vos disponibilités"
            moves.append((s.task, end - start, s, reason))
        else:
            planned[s.task_id] = planned.get(s.task_id, 0) + end - start
            if s.date in busy:
                busy[s.date].append((start, end, s.task.title, "session", s.id))

    moving = {}
    for task, duration, _, _ in moves:
        moving[task.id] = moving.get(task.id, 0) + duration
    queue = list(moves)
    for task in Task.objects.filter(owner=user, done=False, priority__gte=priority):
        if categories and task.category not in categories:
            continue
        left = task.minutes - planned.get(task.id, 0) - moving.get(task.id, 0)
        while left > 0:
            queue.append((task, min(length, left), None, "Échéance et priorité"))
            left -= length

    if revision and (not categories or "revision" in categories):
        queue += revisions(user, days, length, revision, priority)

    # Plus l'échéance est proche et la priorité élevée, plus la tâche passe tôt.
    queue.sort(key=lambda q: (((q[0].due_date or date.max) - today).days - 3 * q[0].priority, -q[0].priority))
    levels = {(a.weekday, a.level, mins(a.start), mins(a.end)) for a in Availability.objects.filter(owner=user)}
    items, unplaced = [], []

    def find(task, duration, after):
        for level in ("preferred", "ok"):
            for d in days:
                if after and d < after[0]:
                    continue
                if task.due_date and task.due_date >= today and d > task.due_date:
                    continue
                if sum(b[1] - b[0] for b in busy[d] if b[3] == "session") + duration > daily_max:
                    continue
                for weekday, lv, lo, hi in sorted(levels):
                    if weekday != d.weekday() or lv != level:
                        continue
                    if after and d == after[0]:
                        lo = max(lo, after[1])
                    if d == today:
                        lo = max(lo, (minute + 14) // 15 * 15)
                    for start in range(max(lo, earliest), min(hi, latest) - duration + 1, 15):
                        if not overlaps(start, start + duration, busy[d], pause) and allowed(user, d, start, start + duration):
                            return d, start

    for task, duration, session, reason in queue:
        after = getattr(task, "after", None)
        slot = find(task, duration, after)
        if not slot and after:
            slot, reason = find(task, duration, None), reason + " (placée avant le cours, faute de créneau après)"
        if not slot:
            unplaced.append({"title": task.title, "minutes": duration, "reason": "Aucun créneau libre sur la période"})
            continue
        d, start = slot
        busy[d].append((start, start + duration, task.title, "session", None))
        items.append({
            "task": task.id, "revision": "" if task.id else task.source, "due": task.due_date and task.due_date.isoformat(), "title": task.title, "date": d.isoformat(), "start": clock(start), "end": clock(start + duration),
            "session": session.id if session else None, "reason": reason,
            "old": f"{session.date:%d/%m} {session.start:%H:%M}" if session else None,
        })
    return {"items": items, "unplaced": unplaced}


def revisions(user, days, length, weekly, priority):
    """Une révision par matière et par semaine, après le cours. Rien n'est créé ici."""
    today = now()[0]
    subjects = {}
    for d in days[:7]:
        for c in RecurringEvent.objects.filter(owner=user, weekday=d.weekday(), valid_from__lte=d, valid_to__gte=d):
            if c.valid_from != c.valid_to:  # un rattrapage n'ajoute pas de matière
                end = (d, mins(c.end))
                subjects[c.title] = max(subjects.get(c.title, end), end)
    exams = list(Event.objects.filter(owner=user, category="examen", date__range=(today, today + timedelta(14))).order_by("date"))
    weak = {}
    for a in QuizAttempt.objects.filter(user=user, total__gt=0).select_related("quiz__course").order_by("-created_at"):
        weak.setdefault(a.quiz.course.title, []).append(a.score / a.total)
    targets = [(title, after, next((e for e in exams if similar(title, e.title)), None)) for title, after in subjects.items()]
    targets += [(e.title, None, e) for e in exams if not any(similar(e.title, t) for t in subjects)]
    queue = []
    for title, after, exam in targets:
        year, week, _ = days[0].isocalendar()
        key = f"revision:{year}-{week}:{title}"[:250]
        if Task.objects.filter(owner=user, source=key).exists():
            continue
        low = any(similar(title, name) and sum(v[:3]) / len(v[:3]) < 0.6 for name, v in weak.items())
        level = 3 if exam or low else 2
        if level < priority:
            continue
        due = max(today, exam.date - timedelta(1)) if exam else None
        task = Task(title=f"Révision : {title}"[:200], priority=level, due_date=due, source=key)
        task.after = None if exam else after
        reason = f"Examen le {exam.date:%d/%m}" if exam else "Quiz à renforcer" if low else "Révision hebdomadaire"
        left = weekly * (2 if exam else 1)
        while left > 0:
            queue.append((task, min(length, left), None, reason))
            left -= length
    return queue
