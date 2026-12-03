import re
from collections import Counter
from datetime import date, timedelta


_DATE_PHRASE = re.compile(
    r"\b(?P<relative>today|tomorrow)\b"
    r"|\bby\s+(?P<weekday>monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b"
    r"|\b(?P<iso_date>\d{4}-\d{2}-\d{2})\b",
    re.IGNORECASE,
)
_WORD = re.compile(r"[a-z0-9][a-z0-9'-]*", re.IGNORECASE)
_SENTENCE = re.compile(r"(?<=[.!?])\s+")
_STOP_WORDS = {
    "about", "after", "again", "also", "and", "are", "because", "before",
    "been", "being", "but", "can", "could", "did", "does", "doing", "for",
    "from", "get", "got", "has", "have", "her", "here", "him", "his", "how",
    "into", "its", "just", "more", "most", "not", "our", "out", "please",
    "she", "should", "some", "than", "that", "the", "their", "them", "then",
    "there", "these", "they", "this", "those", "through", "today", "tomorrow",
    "under", "until", "very", "was", "were", "what", "when", "where", "which",
    "while", "who", "will", "with", "would", "you", "your",
    "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday",
}
_TOPIC_KEYWORDS = (
    ("work", {"work", "office", "client", "colleague", "career", "business"}),
    ("school", {"school", "class", "homework", "study", "exam", "course"}),
    ("health", {"doctor", "dentist", "health", "medical", "exercise", "medicine"}),
    ("finance", {"budget", "bank", "bill", "payment", "tax", "invoice"}),
    ("shopping", {"buy", "purchase", "shop", "shopping", "groceries", "store"}),
    ("travel", {"travel", "trip", "flight", "hotel", "vacation", "airport"}),
    ("home", {"home", "house", "repair", "clean", "garden", "plumbing"}),
    ("meeting", {"meeting", "agenda", "minutes", "discuss", "call"}),
    ("project", {"project", "launch", "release", "milestone", "roadmap"}),
    ("food", {"food", "recipe", "cook", "dinner", "lunch", "breakfast"}),
)
_WEEKDAYS = {
    name: index
    for index, name in enumerate(
        ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
    )
}
_HIGH_URGENCY = re.compile(r"\b(asap|urgent|immediately|emergency)\b", re.IGNORECASE)
_MEDIUM_URGENCY = re.compile(r"\b(important|soon|priority)\b", re.IGNORECASE)


def parse_due_date(content, today=None):
    """Return the first recognized due date as a date, using local calendar dates."""
    today = today or date.today()
    for match in _DATE_PHRASE.finditer(content):
        relative = match.group("relative")
        if relative:
            offset = 1 if relative.casefold() == "tomorrow" else 0
            return today + timedelta(days=offset)

        weekday = match.group("weekday")
        if weekday:
            offset = (_WEEKDAYS[weekday.casefold()] - today.weekday()) % 7
            return today + timedelta(days=offset)

        try:
            return date.fromisoformat(match.group("iso_date"))
        except ValueError:
            continue
    return None


def suggest_priority(content, due_date=None, today=None, completed=False):
    """Suggest a fresh priority from urgency words and the deadline distance."""
    if completed:
        return "Low"

    if _HIGH_URGENCY.search(content):
        return "High"

    today = today or date.today()
    if isinstance(due_date, str):
        try:
            due_date = date.fromisoformat(due_date)
        except ValueError:
            due_date = None
    if due_date is None:
        due_date = parse_due_date(content, today)

    if due_date is not None:
        days_until_due = (due_date - today).days
        if days_until_due <= 1:
            return "High"
        if days_until_due <= 7:
            return "Medium"

    if _MEDIUM_URGENCY.search(content):
        return "Medium"
    return "Low"


def generate_tags(content, limit=4):
    """Generate stable topic and keyword tags without network or model dependencies."""
    words = [word.casefold() for word in _WORD.findall(content)]
    word_set = set(words)
    tags = [
        tag
        for tag, keywords in _TOPIC_KEYWORDS
        if word_set.intersection(keywords)
    ]

    frequencies = Counter(
        word for word in words if len(word) > 2 and word not in _STOP_WORDS
    )
    first_position = {}
    for index, word in enumerate(words):
        first_position.setdefault(word, index)
    keywords = sorted(
        frequencies,
        key=lambda word: (-frequencies[word], first_position[word], word),
    )
    for keyword in keywords:
        if keyword not in tags:
            tags.append(keyword)
        if len(tags) >= limit:
            break
    return tags[:limit]


def summarize_note(content, max_words=36):
    """Return a short extractive summary from the most informative sentences."""
    sentences = [
        sentence.strip()
        for sentence in _SENTENCE.split(content.strip())
        if sentence.strip()
    ]
    if not sentences:
        return ""
    if len(sentences) == 1 and len(_WORD.findall(sentences[0])) <= max_words:
        return sentences[0]

    sentence_words = [
        [word.casefold() for word in _WORD.findall(sentence)]
        for sentence in sentences
    ]
    frequencies = Counter(
        word
        for words in sentence_words
        for word in words
        if word not in _STOP_WORDS and len(word) > 2
    )
    ranked = sorted(
        range(len(sentences)),
        key=lambda index: (
            -sum(frequencies[word] for word in sentence_words[index])
            / max(len(sentence_words[index]), 1) ** 0.5,
            index,
        ),
    )

    selected = []
    word_count = 0
    for index in ranked:
        sentence_size = len(sentence_words[index])
        if selected and word_count + sentence_size > max_words:
            continue
        selected.append(index)
        word_count += sentence_size
        if len(selected) == 2:
            break

    if not selected:
        selected = [ranked[0]]
    summary = " ".join(sentences[index] for index in sorted(selected))
    summary_words = _WORD.findall(summary)
    if len(summary_words) > max_words:
        summary = " ".join(summary_words[:max_words]).rstrip(".,;:") + "..."
    return summary
