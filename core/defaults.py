"""Seed content: the five bets from the strategy deck, starter tasks, settings.
Everything here is editable in the app; 'Reset' returns to these values."""

INITIATIVES = [
    {"id": "I1", "rank": 1, "name": "Lifecycle conversion engine", "owner": "Arjun Verma", "budget_inr": 20000,
     "concept": "WhatsApp registration rescue, QR ticket, D-7/D-1 reminders to cut confirmed no-shows.",
     "kpi_label": "Confirm rate, registrations 7+ days old", "kpi": {"type": "auto", "key": "confirm_rate"},
     "direction": "higher", "scale": 0.943, "stop": 0.919,
     "actions": {"scale": "Extend the ₹49 deposit test to all paid sign-ups.",
                 "change": "New copy, WhatsApp-only, push in the T-1 week.",
                 "stop": "Keep QR ticket + D-1 reminder only; move ₹15k to Squads."},
     "evidence": "2025 baseline 89.3%; +2.6pp is the model break-even, +5pp the scale line."},
    {"id": "I2", "rank": 2, "name": "Referral Flywheel", "owner": "Dev Malhotra", "budget_inr": 29000,
     "concept": "Invite link per confirmed registrant; rewards unlock only when the friend checks in.",
     "kpi_label": "Referred people per registrant (k)", "kpi": {"type": "auto", "key": "referral_k"},
     "direction": "higher", "scale": 0.20, "stop": 0.12,
     "actions": {"scale": "Add a squad-of-3 reward tier.", "change": "Reward at 1 friend; link inside the confirmation.",
                 "stop": "Organic referrals only; money to Squads."},
     "evidence": "2025 final k = 0.146 without incentives; plan needs 0.236."},
    {"id": "I3", "rank": 3, "name": "College Squad Passes", "owner": "Meera Iyer", "budget_inr": 40000,
     "concept": "Clubs register squads of 10+ with a reserved zone, competition slots and a meet-up point.",
     "kpi_label": "College Partnerships confirm rate", "kpi": {"type": "auto", "key": "college_confirm_rate"},
     "direction": "higher", "scale": 0.80, "stop": 0.65,
     "actions": {"scale": "Second partnerships owner; open to all colleges.", "change": "Better perks: slots, transport.",
                 "stop": "Serve signed colleges only."},
     "evidence": "College channel had the best show-up in 2025 (85.6% of registrants)."},
    {"id": "I4", "rank": 4, "name": "Day-of walk-in capture", "owner": "Nisha Rao", "budget_inr": 8000,
     "concept": "Gate QR registration desk and day passes at nearby colleges and stations.",
     "kpi_label": "Day-1 occupancy (manual)", "kpi": {"type": "manual"}, "manual_value": None,
     "direction": "lower", "scale": 0.70, "stop": 0.80,
     "actions": {"scale": "Push day passes at 5 colleges and stations.", "change": "Gate QR desk only.",
                 "stop": "Switch off: venue near capacity or queues over 15 min."},
     "evidence": "125 unprompted walk-ins in 2025. Venue capacity is an assumption (4,000)."},
    {"id": "I5", "rank": 5, "name": "Ambassador League", "owner": "Meera Iyer", "budget_inr": 29000,
     "concept": "More campuses, pay per verified attendee, weekly leaderboard.",
     "kpi_label": "Ambassadors ₹ per confirmed registration", "kpi": {"type": "auto", "key": "ambassador_cpc"},
     "direction": "lower", "scale": 90, "stop": 184,
     "actions": {"scale": "Give top-quartile ambassadors more campuses.", "change": "Coach the middle; per-attendee pay.",
                 "stop": "Cut bottom quartile; first budget to cut."},
     "evidence": "Highest marginal cost of the five bets (₹157 per extra visitor)."},
]

TASKS = [
    {"id": "T1", "title": "Build WhatsApp reminder flow (D-7, D-1, morning-of)", "owner": "Arjun Verma",
     "due": "2025-02-10", "status": "done", "priority": "high", "initiative_id": "I1", "campaign_id": ""},
    {"id": "T2", "title": "Set up 10% holdout group for reminder test", "owner": "Arjun Verma",
     "due": "2025-02-14", "status": "done", "priority": "high", "initiative_id": "I1", "campaign_id": ""},
    {"id": "T3", "title": "Launch referral links for confirmed registrants", "owner": "Dev Malhotra",
     "due": "2025-02-12", "status": "done", "priority": "high", "initiative_id": "I2", "campaign_id": "C05"},
    {"id": "T4", "title": "Sign 5 pilot colleges for Squad Passes", "owner": "Meera Iyer",
     "due": "2025-02-05", "status": "done", "priority": "high", "initiative_id": "I3", "campaign_id": "C04"},
    {"id": "T5", "title": "Review Paid Social creative and audience after opt-out spike", "owner": "Arjun Verma",
     "due": "2025-03-14", "status": "in_progress", "priority": "high", "initiative_id": "", "campaign_id": "C02"},
    {"id": "T6", "title": "Move micro-creators to pay-per-verified-attendee", "owner": "Nisha Rao",
     "due": "2025-03-20", "status": "todo", "priority": "medium", "initiative_id": "", "campaign_id": "C03"},
    {"id": "T7", "title": "Recruit ambassadors for 5 new campuses", "owner": "Meera Iyer",
     "due": "2025-03-01", "status": "in_progress", "priority": "medium", "initiative_id": "I5", "campaign_id": "C01"},
    {"id": "T8", "title": "Book gate QR desk and volunteers for walk-ins", "owner": "Nisha Rao",
     "due": "2025-04-05", "status": "todo", "priority": "medium", "initiative_id": "I4", "campaign_id": ""},
    {"id": "T9", "title": "Weekly scale/change/stop review with owners", "owner": "Dev Malhotra",
     "due": "2025-03-17", "status": "todo", "priority": "medium", "initiative_id": "", "campaign_id": ""},
]

CAMPAIGN_META = {
    "C01": {"status": "active", "budget_inr": 45000}, "C02": {"status": "active", "budget_inr": 90000},
    "C03": {"status": "active", "budget_inr": 60000}, "C04": {"status": "active", "budget_inr": 35000},
    "C05": {"status": "active", "budget_inr": 25000}, "C06": {"status": "active", "budget_inr": 15000},
    "C07": {"status": "active", "budget_inr": 20000},
}

SETTINGS = {"thresholds": {}, "default_as_of": "2025-04-20"}


def defaults():
    import copy
    return {"tables": {}, "campaign_meta": copy.deepcopy(CAMPAIGN_META), "tasks": copy.deepcopy(TASKS),
            "initiatives": copy.deepcopy(INITIATIVES), "settings": copy.deepcopy(SETTINGS), "log": []}
