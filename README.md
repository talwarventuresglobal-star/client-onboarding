# Nivesh Core Client Onboarding Tracker

A lightweight, local-first Python starter for tracking prospect onboarding stages, follow-up dates and document checklist items.

It is designed as a small operational prototype, not a full CRM or a regulated record-keeping system.

## Features

- Create and list client/prospect records.
- Track a simple onboarding stage.
- Set and review due follow-up dates.
- Add checklist labels and mark them complete.
- Store data in a local SQLite database.
- Command-line interface and Python API.
- Automated tests using temporary databases.

## Onboarding stages

- `new`
- `contacted`
- `documents_pending`
- `under_review`
- `completed`
- `on_hold`

These are configurable starter stages, not regulatory classifications.

## Quick start

Requires Python 3.10+.

```bash
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest
```

## CLI examples

```bash
# Add a prospect
niveshcore-onboarding add --name "Sample Client" --email "sample@example.com" --follow-up 2026-12-15

# List records
niveshcore-onboarding list

# Change onboarding stage
niveshcore-onboarding status 1 documents_pending

# Add a checklist label
niveshcore-onboarding checklist-add 1 "Application form received"

# View checklist
niveshcore-onboarding checklist 1

# Mark a checklist item complete
niveshcore-onboarding checklist-complete 1 1

# View follow-ups due on or before a date
niveshcore-onboarding followups --as-of 2026-12-15
```

The default database is `niveshcore_onboarding.sqlite3` in the current working directory. Use `--db /path/to/file.sqlite3` to select another local database.

## Python API

```python
from niveshcore_onboarding import OnboardingTracker

tracker = OnboardingTracker("demo.sqlite3")
lead_id = tracker.add_lead(
    name="Sample Client",
    email="sample@example.com",
    next_follow_up="2026-12-15",
)
tracker.update_status(lead_id, "documents_pending")
item_id = tracker.add_checklist_item(lead_id, "Application form received")
tracker.set_checklist_item(lead_id, item_id, completed=True)

print(tracker.get_lead(lead_id))
print(tracker.get_checklist(lead_id))
print(tracker.due_followups(as_of="2026-12-15"))
```

## Data and privacy notes

- This starter stores records locally in SQLite; it does not upload data to a server.
- The database is unencrypted by default. Protect the device and database file, restrict access, and use an approved secure system for production client information.
- Do not store PAN, Aadhaar, bank account details, passwords, account credentials, scans, or other sensitive documents in this prototype.
- Checklist entries are labels/statuses only; the tool does not store document files.
- Use synthetic data in demos and tests.
- Before production use, assess applicable privacy, information-security, retention, consent and financial-services compliance requirements.

## Limitations

This prototype does not send emails or reminders, perform KYC verification, store document uploads, integrate with AMCs/brokers, or determine client eligibility/suitability. Follow-up dates are tracked but no notifications are sent.

## License

MIT. See [LICENSE](LICENSE).