from collections import defaultdict
import csv
from pathlib import Path

from flask import Flask, render_template_string, request


MAX_FAILED_ATTEMPTS = 3
RETRYABLE_OUTCOMES = {"CUSTOMER_UNREACHABLE", "ADDRESS_ISSUE"}
KNOWN_OUTCOMES = RETRYABLE_OUTCOMES | {"DELIVERED", "DAMAGED", "REFUSED"}
CSV_PATH = Path(__file__).parent / "p1_delivery_attempts.csv"

app = Flask(__name__)


def normalise_outcome(value):
    return "_".join(value.strip().upper().split())


def load_shipments():
    attempts_by_shipment = defaultdict(set)
    with CSV_PATH.open(newline="", encoding="utf-8-sig") as source:
        for row in csv.DictReader(source):
            # Exact duplicate rows are a single logged attempt.
            attempts_by_shipment[row["shipment_id"]].add(tuple(row.get(k, "") or "" for k in (
                "shipment_id", "attempted_at", "outcome", "hub", "payment_mode", "cod_amount"
            )))

    shipments = []
    delivered_count = 0
    for shipment_id, rows in attempts_by_shipment.items():
        attempts = []
        for shipment, attempted_at, outcome, hub, payment_mode, cod_amount in rows:
            attempts.append({
                "shipment_id": shipment,
                "attempted_at": attempted_at,
                "outcome_raw": outcome,
                "outcome": normalise_outcome(outcome),
                "hub": hub.strip() or "UNKNOWN",
                "payment_mode": payment_mode.strip().upper(),
                "cod_amount": cod_amount.strip(),
            })
        attempts.sort(key=lambda item: item["attempted_at"])
        outcomes = [a["outcome"] for a in attempts]
        last = attempts[-1]
        if "DELIVERED" in outcomes[:-1]:
            decision, reason = "Escalate to support", "Attempt logged after DELIVERED"
        elif last["outcome"] == "DELIVERED":
            delivered_count += 1
            continue
        elif last["outcome"] == "DAMAGED":
            decision, reason = "Escalate to support", "Parcel damaged"
        elif last["outcome"] == "REFUSED":
            decision, reason = "Return to seller", "Customer refused parcel"
        elif last["outcome"] not in KNOWN_OUTCOMES:
            decision, reason = "Escalate to support", f"Unknown outcome '{last['outcome']}'"
        else:
            failures = sum(outcome in RETRYABLE_OUTCOMES for outcome in outcomes)
            if failures >= MAX_FAILED_ATTEMPTS:
                decision = "Return to seller"
                reason = f"{failures} failed attempts, limit {MAX_FAILED_ATTEMPTS} reached"
                if failures > MAX_FAILED_ATTEMPTS:
                    reason += " (exceeded)"
            else:
                decision = "Retry tomorrow"
                reason = f"{last['outcome']}; failed attempt {failures} of {MAX_FAILED_ATTEMPTS}"
                if failures > 1 and all(o == "ADDRESS_ISSUE" for o in outcomes):
                    reason += "; confirm address with customer"

        notes = []
        modes = {a["payment_mode"] for a in attempts if a["payment_mode"]}
        if len(modes) > 1:
            notes.append("Payment mode changed")
        if any(a["payment_mode"] == "COD" and a["cod_amount"] == "0" for a in attempts):
            notes.append("COD amount is 0")
        shipments.append({
            "shipment_id": shipment_id,
            "hub": last["hub"],
            "attempts": len(attempts),
            "last_outcome": last["outcome"],
            "last_attempt": last["attempted_at"],
            "decision": decision,
            "reason": reason,
            "notes": "; ".join(notes) or "—",
        })
    shipments.sort(key=lambda item: item["shipment_id"])
    return shipments, delivered_count


PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>P1 Failed Delivery Triage</title></head>
<body><h1>P1 Failed Delivery Triage</h1>
<form method="get"><label for="hub">Hub:</label>
<select id="hub" name="hub" onchange="this.form.submit()">
<option value="">All</option>{% for option in hubs %}<option value="{{ option }}" {% if option == selected_hub %}selected{% endif %}>{{ option }}</option>{% endfor %}
</select><noscript><button type="submit">Filter</button></noscript></form>
<p>Retry tomorrow: {{ counts['Retry tomorrow'] }} | Return to seller: {{ counts['Return to seller'] }} | Escalate to support: {{ counts['Escalate to support'] }} | Delivered: {{ delivered_count }}</p>
<table border="1"><thead><tr><th>Shipment</th><th>Hub</th><th>Attempts</th><th>Last outcome</th><th>Last attempt time</th><th>Decision</th><th>Reason</th><th>Data notes</th></tr></thead>
<tbody>{% for row in rows %}<tr><td>{{ row.shipment_id }}</td><td>{{ row.hub }}</td><td>{{ row.attempts }}</td><td>{{ row.last_outcome }}</td><td>{{ row.last_attempt }}</td><td>{{ row.decision }}</td><td>{{ row.reason }}</td><td>{{ row.notes }}</td></tr>{% endfor %}</tbody></table>
</body></html>"""


@app.get("/")
def index():
    shipments, delivered_count = load_shipments()
    hubs = sorted({row["hub"] for row in shipments})
    selected_hub = request.args.get("hub", "")
    rows = [row for row in shipments if not selected_hub or row["hub"] == selected_hub]
    counts = {decision: sum(row["decision"] == decision for row in rows) for decision in (
        "Retry tomorrow", "Return to seller", "Escalate to support"
    )}
    return render_template_string(PAGE, rows=rows, hubs=hubs, selected_hub=selected_hub,
                                  counts=counts, delivered_count=delivered_count)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
