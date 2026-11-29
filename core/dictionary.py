"""What the data contains, how metrics are defined, and what it cannot answer.
Fed to the copilot so it can say 'the data does not support that'."""

TABLES = {
    "daily_marketing": "One row per campaign per day: impressions, clicks, reported_reach, landing_page_sessions, "
                       "registration_starts (anonymous events, NOT unique people), marketing_spend_inr (net ledger, "
                       "negative = vendor credit). Fields: activity_date, campaign_id, owner_id, platform.",
    "people": "One row per identified person: person_type (external/internal/staff/test), first_seen_at, "
              "first_touch_source (campaign/walk_in/internal_registration/event_access), first_campaign_id.",
    "interactions": "Identified engagement events: event_type in page_visit, brochure_download, registration_start, "
                    "event_question_submitted, nurture_email_sent/opened/clicked, opted_out. campaign_id = context.",
    "registrations": "One per registration: registered_at, person_id, campaign_id (acquisition source). "
                     "Query adds status_as_of (latest status at the as-of date) and attended (verified admission).",
    "registration_history": "Full-state status versions: interested, confirmed, cancelled, waitlisted. Use latest per registration.",
    "check_ins": "Admission attempts: result (admitted/denied/pending), verification (verified/unverified), source "
                 "(scanner/manual). Only admitted+verified counts; several attempts can belong to one person.",
    "campaigns": "7 campaigns C01-C07 with channel, owner, planned dates, objective.",
    "targets": "Dated target versions: identified, registration, unique visitor goals and approved marketing budget.",
}

DEFINITIONS = {
    "identified": "distinct external person_id first seen on or before the as-of date",
    "registered": "distinct external person_id with a registration created on or before the as-of date",
    "confirmed": "registrations whose latest status on the as-of date is 'confirmed'",
    "visitors": "distinct external person_id with an admitted AND verified check-in (walk-ins included)",
    "walk-ins": "verified external visitors with no registration",
    "attribution": "registrations are credited to registrations.campaign_id; identified people to people.first_campaign_id",
    "cost per visitor": "campaign spend / verified visitors who registered through that campaign (walk-ins are unattributed)",
    "as-of": "every number is computed as at the end of the selected day in IST; later records are excluded",
}

NOT_IN_DATA = [
    "demographics (age, gender, college, year, course) or which college a person attends",
    "city or geography of people; the dataset is fictional and not city-specific",
    "ticket prices, revenue, or sponsor money (sponsorship is a separate dataset not loaded here)",
    "venue capacity or event-day operations data",
    "unique reach across days (reported_reach is per day and cannot be summed into unique people)",
    "cost of team time, ambassador stipends or incentives beyond the marketing ledger",
    "causal impact: campaign attribution is a recorded source, not proof of incremental attendance",
    "the 2026 Mumbai plan's results; plan numbers are model projections and assumptions, not data",
]


def describe(table=None):
    if table:
        return {"table": table, "description": TABLES.get(table, "unknown table")}
    return {"tables": TABLES, "definitions": DEFINITIONS, "not_in_data": NOT_IN_DATA}
