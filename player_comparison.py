"""Streamlit section: Player Comparison.

It does NOT have its own rating system. Values come from the same functions as the Player Card:
load_player_table()  -> player data,   compute_player_card()  -> PAC/SHO/PAS/DRI/DEF/PHY and OVR.
"""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

STAT_KEYS = ["PAC", "SHO", "PAS", "DRI", "DEF", "PHY"]
METRICS = ["OVR"] + STAT_KEYS


def _data(player, ratings, overall):
    club = player["club_name"] if pd.notna(player["club_name"]) else "Free agent"
    return {"name": f"{player['first_name']} {player['last_name']}", "club": club,
            "position": player["position"], "age": int(player["age"]), "OVR": int(overall),
            **{k: int(ratings[k]) for k in STAT_KEYS},
            "goals": int(player["goals"]), "assists": int(player["assists"]),
            "matches": int(player["matches"]), "height": float(player["height_cm"]),
            "weight": float(player["weight_kg"])}


def _card(d, color):
    with st.container(border=True):
        st.markdown(f"<h3 style='margin:0;color:{color}'>{d['name']}</h3>", unsafe_allow_html=True)
        st.caption(f"{d['position']} · {d['club']} · age {d['age']}")
        c = st.columns(7)
        for col, k in zip(c, METRICS):
            col.metric(k, d[k])
        c = st.columns(5)
        c[0].metric("Goals", d["goals"])
        c[1].metric("Assists", d["assists"])
        c[2].metric("Matches", d["matches"])
        c[3].metric("Height", f"{d['height']:.0f} cm")
        c[4].metric("Weight", f"{d['weight']:.0f} kg")


def _radar(a, b):
    fig = go.Figure()
    for d, color in ((a, "#1f77b4"), (b, "#e4572e")):
        vals = [d[k] for k in STAT_KEYS]
        fig.add_trace(go.Scatterpolar(r=vals + vals[:1], theta=STAT_KEYS + STAT_KEYS[:1], fill="toself",
                                      name=d["name"], line=dict(color=color), opacity=0.55))
    fig.update_layout(polar=dict(radialaxis=dict(visible=True, range=[30, 100])), height=420,
                      margin=dict(l=40, r=40, t=30, b=30), legend=dict(orientation="h", y=-0.08))
    return fig


SKILL_WORDS = {"PAC": "pace", "SHO": "shooting", "PAS": "passing", "DRI": "dribbling",
               "DEF": "defending", "PHY": "physical strength"}


def _lead_list(x, y, min_gap):
    """Skills where x is better than y by at least min_gap, biggest gap first."""
    gaps = sorted(((x[k] - y[k], k) for k in STAT_KEYS if x[k] - y[k] >= min_gap), reverse=True)
    return [k for _, k in gaps]


def _join(words):
    return " and ".join(words) if len(words) <= 2 else ", ".join(words[:-1]) + " and " + words[-1]


def _coach_note(a, b):
    """Rule-based remarks built from the real rating differences (no contradictions possible)."""
    notes = []
    for x, y in ((a, b), (b, a)):
        lead = _lead_list(x, y, 3)[:2]
        if lead:
            notes.append(f"{x['name']} is stronger in {_join([SKILL_WORDS[k] for k in lead])}.")
    diff = a["OVR"] - b["OVR"]
    if diff == 0:
        notes.append("Both players have the same overall rating.")
    else:
        lead, size = (a, "a small") if abs(diff) <= 3 else (a, "a clear")
        if diff < 0:
            lead = b
        notes.append(f"{lead['name']} has {size} overall advantage (OVR {max(a['OVR'], b['OVR'])} "
                     f"vs {min(a['OVR'], b['OVR'])}).")
    if len(notes) == 1:
        notes.insert(0, "The two players have a very similar rating profile.")
    return notes


def _verdict(a, b, wins_a, wins_b):
    """(kind, text) for the overall badge. Small differences are never called a clear win."""
    ovr_gap = abs(a["OVR"] - b["OVR"])
    win_gap = abs(wins_a - wins_b)
    if a["OVR"] != b["OVR"]:
        leader = a if a["OVR"] > b["OVR"] else b
    elif wins_a != wins_b:
        leader = a if wins_a > wins_b else b
    else:
        return "info", "Very close comparison"
    if ovr_gap <= 2 and win_gap <= 1:
        return "info", "Very close comparison"
    if ovr_gap < 4 and win_gap < 3:
        return "info", f"{leader['name']} has a small overall advantage"
    return "success", f"{leader['name']} wins the comparison"


def _best_use(x, y):
    lead = _lead_list(x, y, 2)
    return [f"Better {SKILL_WORDS[k]}" for k in lead] or ["No clear advantage in the compared ratings"]


def render(load_player_table, compute_player_card):
    st.subheader("⚔️ Player Comparison")
    st.caption("Compares the stored project metrics of two players. The values are identical to the Player Card.")

    players = load_player_table()
    labels = players["label"].tolist()
    c1, c2 = st.columns(2)
    la = c1.selectbox("Player A", labels, index=0, key="cmp_a")
    lb = c2.selectbox("Player B", labels, index=min(1, len(labels) - 1), key="cmp_b")
    if la == lb:
        st.warning("Please choose two different players.")
        return

    pa, pb = players.iloc[labels.index(la)], players.iloc[labels.index(lb)]
    a = _data(pa, *compute_player_card(pa))
    b = _data(pb, *compute_player_card(pb))

    left, mid, right = st.columns([10, 1, 10])
    with left:
        _card(a, "#1f77b4")
    mid.markdown("<h3 style='text-align:center;margin-top:90px'>VS</h3>", unsafe_allow_html=True)
    with right:
        _card(b, "#e4572e")

    if a["position"] == b["position"]:
        st.info(f"Both players are {a['position']}s, so the comparison is positionally relevant.")
    else:
        st.info("The players have different positions, so some attributes may not be directly comparable.")

    rows, wins_a, wins_b = [], 0, 0
    for k in METRICS:
        if a[k] > b[k]:
            better, wins_a = "Player A", wins_a + 1
        elif b[k] > a[k]:
            better, wins_b = "Player B", wins_b + 1
        else:
            better = "Equal"
        gap = abs(a[k] - b[k])
        rows.append({"Metric": k, "Player A": a[k], "Player B": b[k], "Better": better,
                     "Difference": f"+{gap}" if gap else "0"})
    table = pd.DataFrame(rows)

    def highlight(row):
        green = "background-color:#c8f0d8;color:#0b5a2a;font-weight:700"
        styles = ["", "", "", "", ""]
        if row["Better"] == "Player A":
            styles[1] = green
        elif row["Better"] == "Player B":
            styles[2] = green
        return styles
    st.markdown("#### 🏆 Overall comparison")
    kind, text = _verdict(a, b, wins_a, wins_b)
    (st.success if kind == "success" else st.info)(
        f"{text} - categories won: {a['name']} {wins_a}, {b['name']} {wins_b}, equal {len(METRICS) - wins_a - wins_b}.")
    st.caption("This only compares data stored in the project; it is not proof of who is the better footballer.")

    use_a, use_b = st.columns(2)
    for col, d_, other in ((use_a, a, b), (use_b, b, a)):
        with col:
            st.markdown(f"**Best use - {d_['name']}**")
            for t in _best_use(d_, other):
                st.markdown(f"- {t}")

    st.markdown("#### Comparison")
    try:
        st.dataframe(table.style.apply(highlight, axis=1), use_container_width=True, hide_index=True)
    except Exception:  # Styler needs jinja2; the plain table still works
        st.dataframe(table, use_container_width=True, hide_index=True)

    chart, notes = st.columns([3, 2])
    chart.plotly_chart(_radar(a, b), use_container_width=True, config={"displayModeBar": False})
    with notes:
        st.markdown("#### 🧠 Coach note")
        for n in _coach_note(a, b):
            st.markdown(f"- {n}")
