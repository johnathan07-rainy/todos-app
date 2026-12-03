from datetime import date

from src.smart_features import (
    generate_tags,
    parse_due_date,
    suggest_priority,
    summarize_note,
)


def test_due_date_parser_handles_relative_dates_and_weekdays():
    thursday = date(2026, 12, 3)

    assert parse_due_date("Call dentist today", thursday) == thursday
    assert parse_due_date("Book a checkup TOMORROW", thursday) == date(2026, 12, 4)
    assert parse_due_date("Send invoice by Friday", thursday) == date(2026, 12, 4)
    assert parse_due_date("Review this by Friday", date(2026, 12, 4)) == date(2026, 12, 4)
    assert parse_due_date("No deadline is mentioned", thursday) is None
    assert parse_due_date("Use invalid date 2026-02-31", thursday) is None
    assert parse_due_date("Ignore 2026-02-31 and finish tomorrow", thursday) == date(
        2026, 12, 4
    )


def test_priority_uses_deadline_urgency_and_completion():
    today = date(2026, 12, 3)

    assert suggest_priority("Finish report", date(2026, 12, 3), today) == "High"
    assert suggest_priority("Finish report", date(2026, 12, 4), today) == "High"
    assert suggest_priority("Send report", date(2026, 12, 8), today) == "Medium"
    assert suggest_priority("Read later", date(2026, 12, 20), today) == "Low"
    assert suggest_priority("Urgent call", today=today) == "High"
    assert suggest_priority("Important review", today=today) == "Medium"
    assert suggest_priority("Read later", today=today, completed=True) == "Low"


def test_auto_tags_are_relevant_bounded_and_deterministic():
    content = "Buy groceries and cook dinner for the family"

    tags = generate_tags(content)

    assert "shopping" in tags
    assert "food" in tags
    assert len(tags) <= 4
    assert tags == generate_tags(content)
    assert generate_tags("and the but") == []


def test_note_summary_selects_key_sentences_and_limits_long_output():
    content = (
        "Acme launched a new product for customers. "
        "The product launch includes a clear budget, timeline, and customer training. "
        "The launch plan targets small businesses. "
        "I also need to pick up groceries later."
    )

    summary = summarize_note(content)

    assert "product launch" in summary
    assert "launch plan" in summary
    assert "groceries" not in summary
    assert len(summary.split()) <= 36
    assert summarize_note("A short note.") == "A short note."
    assert len(summarize_note(" ".join(["detail"] * 60)).split()) <= 36
