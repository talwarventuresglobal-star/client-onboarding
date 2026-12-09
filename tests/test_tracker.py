import pytest

from niveshcore_onboarding import OnboardingTracker


def test_add_and_retrieve_lead(tmp_path):
    tracker = OnboardingTracker(tmp_path / "test.sqlite3")
    lead_id = tracker.add_lead("Demo Client", email="demo@example.com")
    lead = tracker.get_lead(lead_id)
    assert lead["name"] == "Demo Client"
    assert lead["status"] == "new"


def test_status_validation_and_update(tmp_path):
    tracker = OnboardingTracker(tmp_path / "test.sqlite3")
    lead_id = tracker.add_lead("Demo Client")
    tracker.update_status(lead_id, "documents_pending")
    assert tracker.get_lead(lead_id)["status"] == "documents_pending"
    with pytest.raises(ValueError):
        tracker.update_status(lead_id, "approved")


def test_followup_due_filter(tmp_path):
    tracker = OnboardingTracker(tmp_path / "test.sqlite3")
    due_id = tracker.add_lead("Due", next_follow_up="2026-12-01")
    tracker.add_lead("Future", next_follow_up="2026-12-20")
    tracker.update_status(due_id, "completed")
    assert tracker.due_followups(as_of="2026-12-10") == []


def test_checklist_completion(tmp_path):
    tracker = OnboardingTracker(tmp_path / "test.sqlite3")
    lead_id = tracker.add_lead("Demo Client")
    item_id = tracker.add_checklist_item(lead_id, "Application form received")
    tracker.set_checklist_item(lead_id, item_id, completed=True)
    assert tracker.get_checklist(lead_id)[0]["completed"] == 1


def test_duplicate_checklist_label_rejected(tmp_path):
    tracker = OnboardingTracker(tmp_path / "test.sqlite3")
    lead_id = tracker.add_lead("Demo Client")
    tracker.add_checklist_item(lead_id, "Application form")
    with pytest.raises(ValueError):
        tracker.add_checklist_item(lead_id, "Application form")


def test_invalid_date_rejected(tmp_path):
    tracker = OnboardingTracker(tmp_path / "test.sqlite3")
    with pytest.raises(ValueError):
        tracker.add_lead("Demo Client", next_follow_up="not-a-date")


def test_unknown_lead_raises(tmp_path):
    tracker = OnboardingTracker(tmp_path / "test.sqlite3")
    with pytest.raises(KeyError):
        tracker.get_lead(42)


def test_due_followup_is_returned(tmp_path):
    tracker = OnboardingTracker(tmp_path / "test.sqlite3")
    due_id = tracker.add_lead("Needs a call", next_follow_up="2026-12-09")
    future_id = tracker.add_lead("Later call", next_follow_up="2026-12-20")
    due = tracker.due_followups(as_of="2026-12-09")
    assert [item["id"] for item in due] == [due_id]
    assert future_id not in [item["id"] for item in due]
