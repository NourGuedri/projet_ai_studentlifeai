"""Recherche et recommandation de formations (BF45, BF46).

Tout est déterministe et explicable : chaque recommandation indique *pourquoi* elle est proposée
(cours, point faible au quiz, compétence, certification, projet, parcours). Aucune donnée personnelle
n'est envoyée à un service externe. L'étudiant garde la main : la liste ne fait que proposer.
"""
import re
import unicodedata

from .models import Course, Enrollment, Formation, QuizAttempt

STOPWORDS = {
    # français / anglais courants
    "les", "des", "une", "pour", "dans", "avec", "sur", "par", "aux", "est", "que", "qui", "pas", "mon", "mes",
    "ses", "the", "and", "for", "with", "you", "your", "from", "into", "formation", "formations", "cours",
    "course", "courses", "learn", "learning", "apprendre", "introduction", "intro", "niveau", "base", "bases",
    "chercher", "cherche", "veux", "voudrais", "besoin", "avoir", "faire", "etre", "tout", "plus", "moi",
    # derja / arabizi
    "heb", "nheb", "nhib", "hab", "nahebb", "ne7eb", "7aja", "haja", "chnewa", "chnoua", "chnia", "chno", "chnouwa",
    "fil", "fi", "w", "wa", "mte3", "mta3", "bch", "bech", "tawa", "barcha", "ena", "ana", "inti", "kif", "kifech",
    "3andi", "3ando", "nel9a", "nal9a", "n9ra", "nekraw", "9raya", "kraya", "men", "min", "3la", "ala", "lel",
}

# Mots équivalents : une recherche « ia » doit trouver « intelligence artificielle », etc.
SYNONYMS = {
    "ia": {"ai", "intelligence", "artificielle", "artificial", "machine", "deep"},
    "ai": {"ia", "intelligence", "artificielle", "machine"},
    "ml": {"machine", "learning", "apprentissage", "automatique"},
    "dl": {"deep", "learning", "neurones"},
    "js": {"javascript", "node", "react"},
    "javascript": {"js", "node", "react", "web"},
    "py": {"python"},
    "python": {"py", "pandas", "numpy", "data"},
    "data": {"donnees", "donnee", "analyse", "analytics", "sql"},
    "donnees": {"data", "sql", "analyse"},
    "web": {"html", "css", "javascript", "frontend", "backend", "php", "django", "react"},
    "site": {"web", "html", "css"},
    "backend": {"django", "api", "serveur", "php", "node"},
    "frontend": {"react", "css", "html", "web", "nextjs"},
    "reseau": {"network", "reseaux", "cisco", "ccna"},
    "reseaux": {"network", "reseau", "cisco", "ccna"},
    "securite": {"security", "cyber", "cybersecurite"},
    "cyber": {"securite", "security"},
    "cloud": {"aws", "azure", "gcp", "devops"},
    "aws": {"cloud", "amazon"},
    "devops": {"docker", "cloud", "ci", "cd", "kubernetes"},
    "mobile": {"android", "flutter", "ios"},
    "bdd": {"sql", "database", "base", "donnees"},
    "sql": {"bdd", "database", "donnees"},
    "cv": {"carriere", "emploi", "entretien", "recrutement"},
    "entretien": {"cv", "carriere", "emploi", "soft", "skills"},
    "anglais": {"english", "langue", "toeic", "ielts"},
    "gestion": {"management", "projet", "agile", "scrum"},
    "projet": {"gestion", "agile", "scrum", "management"},
}

LEVEL_ORDER = {"beginner": 0, "intermediate": 1, "advanced": 2}


def normalize(text):
    text = unicodedata.normalize("NFKD", str(text or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9+#]+", " ", text)


def stem(word):
    return word[:-1] if len(word) > 4 and word.endswith("s") else word


def tokens(text, keep_short=False):
    out = set()
    for word in normalize(text).split():
        if word in STOPWORDS:
            continue
        if len(word) < 3 and not (keep_short or word in SYNONYMS):
            continue
        out.add(stem(word))
    return out


def expand(words):
    full = set(words)
    for word in words:
        full |= {stem(w) for w in SYNONYMS.get(word, ())}
    return full


def _formation_tokens(formation):
    return tokens(f"{formation.title} {formation.title} {formation.category} {formation.description}")


# ------------------------------------------------------------------ recherche (BF45)
def search(formations, query="", category="", level=""):
    """Filtre + classe les formations. Les mots vides et le derja (« heb », « chnewa »…) sont ignorés ;
    plus la formation contient de mots de la demande (titre compté double), plus elle est haute."""
    formations = list(formations)
    if category:
        formations = [f for f in formations if normalize(f.category) == normalize(category)]
    if level:
        formations = [f for f in formations if f.level == level]
    wanted = tokens(query, keep_short=True)
    if not wanted:
        return formations
    wanted_all = expand(wanted)
    ranked = []
    for formation in formations:
        title = tokens(formation.title, keep_short=True)
        body = tokens(f"{formation.category} {formation.description}", keep_short=True)
        direct = sum(2 for w in wanted if w in title) + sum(1 for w in wanted if w in body)
        indirect = sum(1 for w in wanted_all - wanted if w in title) + 0.5 * sum(1 for w in wanted_all - wanted if w in body)
        # une sous-chaîne (« pyth » → python) compte aussi
        norm = normalize(f"{formation.title} {formation.category} {formation.description}")
        partial = sum(0.5 for w in wanted if len(w) >= 3 and w in norm) if not direct else 0
        score = direct + 0.4 * indirect + partial
        if score > 0:
            ranked.append((score, formation))
    ranked.sort(key=lambda pair: (-pair[0], -pair[1].created_at.timestamp()))
    return [f for _, f in ranked]


# ------------------------------------------------------------------ recommandations (BF46)
def build_signals(user):
    """Ce que l'on sait de l'étudiant : [{kind, label, tokens, weight}], plus les certifications déjà obtenues."""
    signals, owned = [], []

    attempts = QuizAttempt.objects.filter(user=user, quiz__course__isnull=False).select_related("quiz__course").order_by("-created_at")
    by_course = {}
    for attempt in attempts:
        by_course.setdefault(attempt.quiz.course_id, []).append(attempt)
    weak_courses = set()
    for items in by_course.values():
        recent = items[:3]
        average = round(sum(100 * a.score / a.total for a in recent if a.total) / len(recent))
        course = items[0].quiz.course
        if average < 70:
            weak_courses.add(course.id)
            signals.append({"kind": "gap", "label": f"{course.title} (quiz : {average} %)", "weight": 5 if average < 50 else 4,
                            "tokens": tokens(f"{course.title} {course.subject}", keep_short=True)})

    for course in Course.objects.filter(owner=user)[:30]:
        if course.id in weak_courses:
            continue
        signals.append({"kind": "course", "label": course.title, "weight": 2.5,
                        "tokens": tokens(f"{course.title} {course.subject} {course.description}", keep_short=True)})

    profile = getattr(user, "profile", None)
    if profile is not None:
        level_weight = {"beginner": 1.5, "intermediate": 2, "advanced": 1}  # un expert a moins besoin de la base
        for skill in profile.skills.all():
            signals.append({"kind": "skill", "label": skill.name, "weight": level_weight.get(skill.level, 2),
                            "tokens": tokens(skill.name, keep_short=True)})
        for cert in profile.certifications.all():
            owned.append(normalize(cert.name))
            signals.append({"kind": "certification", "label": f"{cert.name}", "weight": 2,
                            "tokens": tokens(f"{cert.name} {cert.issuer}", keep_short=True)})
        for project in profile.projects.all()[:15]:
            signals.append({"kind": "project", "label": project.title, "weight": 2,
                            "tokens": tokens(f"{project.title} {project.tech_stack}", keep_short=True)})
        for edu in profile.educations.all()[:5]:
            signals.append({"kind": "education", "label": edu.field or edu.degree or edu.school, "weight": 1.5,
                            "tokens": tokens(f"{edu.field} {edu.degree}", keep_short=True)})
        if profile.headline:
            signals.append({"kind": "headline", "label": profile.headline, "weight": 1.5, "tokens": tokens(profile.headline, keep_short=True)})
    return signals, owned


REASON = {
    "gap": "Point à renforcer : {label}",
    "course": "Lié à votre cours « {label} »",
    "skill": "Compétence du profil : {label}",
    "certification": "Complète votre certification « {label} »",
    "project": "Utile pour votre projet « {label} »",
    "education": "En lien avec votre parcours : {label}",
    "headline": "Correspond à votre objectif : {label}",
}


def recommend(user, limit=8):
    enrolled_ids = set(Enrollment.objects.filter(user=user).values_list("formation_id", flat=True))
    catalogue = Formation.objects.filter(is_published=True).exclude(teacher=user).exclude(id__in=enrolled_ids).prefetch_related("lessons")
    signals, owned = build_signals(user)
    skill_levels = {}
    profile = getattr(user, "profile", None)
    if profile is not None:
        for skill in profile.skills.all():
            skill_levels[stem(normalize(skill.name).strip())] = LEVEL_ORDER.get(skill.level, 1)

    results = []
    for formation in catalogue:
        ftokens = expand(_formation_tokens(formation))
        total, reasons, kinds = 0.0, [], set()
        for signal in signals:
            common = signal["tokens"] & ftokens
            # un mot partagé suffit si le signal n'en a qu'un (ex. compétence « Python »), sinon on en veut deux
            needed = 1 if len(signal["tokens"]) <= 2 else 2
            if len(common) >= needed:
                total += signal["weight"] * (1 if len(common) >= 2 else 0.8)
                kinds.add(signal["kind"])
                reasons.append(REASON[signal["kind"]].format(label=signal["label"]))
        if not total:
            continue
        if any(normalize(formation.title).strip() and normalize(formation.title).strip() in cert for cert in owned):
            total *= 0.3  # déjà certifié sur ce sujet
            reasons.append("Vous avez déjà une certification proche")
        # adéquation du niveau : on évite le niveau « débutant » si la compétence est déjà avancée, et inversement
        best = [lvl for name, lvl in skill_levels.items() if name in ftokens]
        if best:
            gap = LEVEL_ORDER.get(formation.level, 0) - max(best)
            if gap == 1 or gap == 0 and max(best) == 0:
                total *= 1.15
                reasons.append("Niveau adapté pour progresser")
            elif gap <= -2:
                total *= 0.6
        score = min(98, round(100 * total / (total + 6)))
        results.append({"formation": formation, "score": score, "reasons": list(dict.fromkeys(reasons))[:4],
                        "kinds": sorted(kinds)})
    results.sort(key=lambda r: (-r["score"], -r["formation"].lessons.count()))
    results = results[:limit]

    if not results:  # profil vide ou rien de proche : on propose les formations populaires
        popular = sorted(catalogue, key=lambda f: -f.enrollments.count())[:limit]
        results = [{"formation": f, "score": 0, "reasons": ["Populaire auprès des étudiants — complétez votre profil pour des conseils personnalisés"],
                    "kinds": ["popular"]} for f in popular]
    return results, bool(signals)
