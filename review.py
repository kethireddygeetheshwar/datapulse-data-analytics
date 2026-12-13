"""Generate a shareable aggregate handoff and record review decisions."""

import json
from datetime import date, datetime, timezone
from hashlib import sha256


def packet(d, owner, reviewer, due, question):
    owner, reviewer, question = [s.strip() for s in (owner, reviewer, question)]
    if not all([owner, reviewer, question]) or owner.casefold() == reviewer.casefold():
        raise ValueError("Enter a question and two distinct names or handles.")
    if date.fromisoformat(due) < date.today():
        raise ValueError("Choose a deadline today or later.")
    scoped = d[
        ["order_id", "region", "category", "purchased", "sales", "late", "review"]
    ].sort_values("order_id")
    key = sha256(scoped.to_csv(index=False).encode()).hexdigest()[:16]
    timed = int(d.late.count())
    return {
        "snapshot": key,
        "owner": owner,
        "reviewer": reviewer,
        "due": due,
        "question": question,
        "from": str(d.purchased.min().date()),
        "through": str(d.purchased.max().date()),
        "regions": int(d.region.nunique()),
        "categories": int(d.category.nunique()),
        "orders": len(d),
        "timed": timed,
        "late": int(d.late.sum()),
        "sales": round(float(d.sales.sum()), 2) if d.sales.count() else None,
        "status": "Pending review",
        "history": [],
    }


def decide(p, actor, action, note):
    routes = {
        ("Pending review", "Approve"): ("reviewer", "Approved"),
        ("Pending review", "Request changes"): ("reviewer", "Changes requested"),
        ("Changes requested", "Resubmit"): ("owner", "Pending review"),
    }
    route = routes.get((p["status"], action))
    if (
        not route
        or actor.strip().casefold() != p[route[0]].casefold()
        or not note.strip()
    ):
        raise ValueError("Check the assigned role, current stage and decision note.")
    event = {
        "at": datetime.now(timezone.utc).isoformat(),
        "by": actor.strip(),
        "action": action,
        "note": note.strip(),
    }
    return {**p, "status": route[1], "history": [*p["history"], event]}


def brief(p):
    rate = f"{p['late']/p['timed']:.2%}" if p["timed"] else "N/A"
    sales = f"R$ {p['sales']:,.2f}" if p["sales"] is not None else "N/A"
    rows = [
        f"# Delivery review · {p['snapshot']}",
        f"**{p['status']}** · Due {p['due']}",
        f"Owner {p['owner']} · Reviewer {p['reviewer']}",
        p["question"],
        f"Purchase dates {p['from']} to {p['through']} · {p['regions']} regions · {p['categories']} categories",
        f"{p['orders']:,} orders · Sales {sales} · {p['late']:,} late out of {p['timed']:,} timed ({rate})",
        "Check the filters, how many deliveries had dates and whether any months are incomplete. Write down your decision and the next step.",
    ]
    return "\n\n".join(
        rows
        + [
            f"- {e['at']} · {e['by']} · {e['action']} · {e['note']}"
            for e in p["history"]
        ]
    )


def panel(st, d):
    from datetime import timedelta

    st.write(
        "Share a summary without individual order details. Add a question and choose who should check the report."
    )
    upload = st.file_uploader("Continue a review from JSON", type="json")
    try:
        if upload is None:
            with st.form("new-review"):
                owner = st.text_input("Analyst")
                reviewer = st.text_input("Reviewer")
                due = st.date_input("Due date", date.today() + timedelta(days=3))
                question = st.text_area("Question for review")
                if st.form_submit_button("Create handoff"):
                    st.session_state["case"] = packet(
                        d, owner, reviewer, due.isoformat(), question
                    )
        elif st.button("Load handoff"):
            incoming = json.loads(upload.getvalue())
            brief(incoming)
            st.session_state["case"] = incoming
        p = st.session_state.get("case")
        if not p:
            return
        st.caption(
            "Changing filters will not change this saved report. Anyone can type a name here. Use GitHub to confirm who reviewed it."
        )
        if p["status"] != "Approved":
            with st.form("decision"):
                actor = st.text_input("Your name or handle")
                action = st.selectbox(
                    "Next step",
                    (
                        ["Resubmit"]
                        if p["status"] == "Changes requested"
                        else ["Approve", "Request changes"]
                    ),
                )
                note = st.text_area("Decision and follow-up")
                if st.form_submit_button("Record decision"):
                    st.session_state["case"] = decide(p, actor, action, note)
                    st.rerun()
        st.code(brief(p), language="markdown")
        st.download_button("Download handoff", json.dumps(p, indent=2), "review.json")
        st.download_button("Download decision notes", brief(p), "review.md")
    except (ValueError, KeyError, TypeError, AttributeError, IndexError):
        st.error(
            "Check the JSON, deadline, assigned names and required text. Use distinct analyst and reviewer names."
        )
