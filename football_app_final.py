# Settings and database connection
import os
import re
import base64
import sqlite3
from datetime import date
import pandas as pd
import streamlit as st
import numpy as np
import plotly.graph_objects as go


USE_POSTGRES = True
PG_SETTINGS = "dbname=football_league user=postgres password={os.getenv('DB_PASSWORD')} host=localhost"
PH = "%s" if USE_POSTGRES else "?"
HERE = os.path.dirname(os.path.abspath(__file__))
DB_FILE = os.path.join(HERE, "football.db")


def get_connection():
    """Open a database connection."""
    if USE_POSTGRES:
        import psycopg2
        return psycopg2.connect(PG_SETTINGS)
    first_run = not os.path.exists(DB_FILE)
    conn = sqlite3.connect(DB_FILE)
    conn.execute("PRAGMA foreign_keys = ON")
    if first_run:
        for name in ("01_create_tables.sql", "02_insert_data.sql"):
            conn.executescript(open(os.path.join(HERE, name), encoding="utf-8").read())
    return conn


def read(sql, params=()):
    """Run a SELECT query and return a DataFrame."""
    conn = get_connection()
    table = pd.read_sql_query(sql, conn, params=params)
    conn.close()
    return table


def read_optional(sql, params=()):
    """Safe SELECT for optional analytics tables."""
    try:
        return read(sql, params)
    except Exception:
        return pd.DataFrame()


def write(sql, params=()):
    """Run INSERT, UPDATE or DELETE with transaction handling."""
    conn = get_connection()
    try:
        if USE_POSTGRES:
            conn.cursor().execute(sql, params)
        else:
            conn.execute(sql, params)
        conn.commit()
        return None
    except Exception as error:
        conn.rollback()
        return str(error)
    finally:
        conn.close()


def done(text):
    """Show a success message after rerunning the page."""
    st.session_state["msg"] = text
    st.rerun()


# Final player analytics model.
# Physical profile + match statistics + scouting performance metrics.
# Ratings are deterministic and never use player_id as a rating input.
def clamp(value, low=35, high=96):
    return max(low, min(high, int(round(value))))


def scale01(value, low, high):
    if value is None or pd.isna(value):
        return None
    if high <= low:
        return 0.5
    return max(0.0, min(1.0, (float(value) - low) / (high - low)))


def blend(parts, default=0.5):
    usable = [(float(v), float(w)) for v, w in parts if v is not None and not pd.isna(v) and w > 0]
    if not usable:
        return default
    total = sum(w for _, w in usable)
    return sum(v * w for v, w in usable) / total


def default_physical_profile(position):
    defaults = {
        "Goalkeeper": (190.0, 84.0, 49.0, 104.0, "Tall"),
        "Defender": (184.0, 79.0, 47.0, 101.0, "Strong"),
        "Midfielder": (177.0, 70.0, 44.0, 97.0, "Balanced"),
        "Forward": (181.0, 74.0, 45.0, 99.0, "Balanced"),
    }
    h, w, s, l, body = defaults.get(position, defaults["Midfielder"])
    return {
        "height_cm": h, "weight_kg": w, "shoulder_width_cm": s,
        "leg_length_cm": l, "body_type": body, "data_source": "profile"
    }


def build_player_ratings(position, matches, goals, assists, yellow_cards, minutes, physical, advanced=None):
    """Calculate PAC/SHO/PAS/DRI/DEF/PHY and OVR from stored player data.

    The model combines three evidence groups:
    1) physical profile (height, weight, shoulder width, leg length, body type),
    2) recorded match output (goals, assists, cards, minutes),
    3) scouting performance metrics (speed, accuracy, dribbling, defending, duels).

    Small match samples are stabilized with position priors so one unusual match cannot
    create an unrealistic rating. No player identifier participates in the formulas.
    """
    advanced = advanced or {}
    matches = int(matches or 0)
    goals = int(goals or 0)
    assists = int(assists or 0)
    yellow_cards = int(yellow_cards or 0)
    minutes = int(minutes or 0)

    matches_safe = max(matches, 1)
    nineties = max(minutes / 90.0, 0.0)
    minutes_share = min(minutes / (90.0 * matches_safe), 1.0) if matches else 0.0
    yellow_rate = yellow_cards / matches_safe if matches else 0.0
    discipline = max(0.0, 1.0 - min(yellow_rate, 0.50) / 0.50)

    h = float(physical["height_cm"])
    w = float(physical["weight_kg"])
    shoulder = float(physical["shoulder_width_cm"])
    leg = float(physical["leg_length_cm"])
    body_type = str(physical.get("body_type", "Balanced"))

    bmi = w / ((h / 100.0) ** 2)
    leg_ratio = leg / h
    shoulder_ratio = shoulder / h
    leg_score = scale01(leg_ratio, 0.50, 0.59)
    shoulder_score = scale01(shoulder_ratio, 0.22, 0.30)
    height_score = scale01(h, 165, 200)
    weight_score = scale01(w, 55, 100)
    lean_score = max(0.0, min(1.0, 1.0 - abs(bmi - 22.4) / 7.0))
    compact_score = max(0.0, min(1.0, 1.0 - abs(h - 176.0) / 34.0))

    body_strength_bonus = {"Lean": -0.05, "Balanced": 0.00, "Strong": 0.09, "Tall": 0.04}.get(body_type, 0.0)
    body_agility_bonus = {"Lean": 0.05, "Balanced": 0.02, "Strong": -0.03, "Tall": -0.02}.get(body_type, 0.0)

    speed_body = blend([(leg_score, .47), (lean_score, .35), (compact_score, .18)])
    agility_body = max(0.0, min(1.0, blend([(lean_score, .48), (compact_score, .34), (leg_score, .18)]) + body_agility_bonus))
    strength_body = max(0.0, min(1.0, blend([
        (weight_score, .34), (shoulder_score, .31), (height_score, .20), (minutes_share, .15)
    ]) + body_strength_bonus))

    def adv(name):
        value = advanced.get(name)
        if value is None or pd.isna(value):
            return None
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    # Normalize scouting metrics within realistic professional-football ranges.
    top_speed = scale01(adv("top_speed_kmh"), 24.0, 36.5)
    sprints = scale01(adv("sprints_p90"), 3.0, 34.0)
    shot_acc = scale01(adv("shot_accuracy_pct"), 20.0, 75.0)
    pass_acc = scale01(adv("pass_accuracy_pct"), 55.0, 95.0)
    dribble = scale01(adv("dribble_success_pct"), 25.0, 80.0)
    tackles = scale01(adv("tackles_p90"), 0.3, 4.8)
    interceptions = scale01(adv("interceptions_p90"), 0.2, 3.8)
    duel_win = scale01(adv("duel_win_pct"), 35.0, 75.0)

    # Position priors stabilize sparse recorded match statistics.
    priors = {
        "Goalkeeper": {"g": .005, "a": .015, "g_cap": .05, "a_cap": .08},
        "Defender":   {"g": .05, "a": .07, "g_cap": .25, "a_cap": .30},
        "Midfielder": {"g": .16, "a": .22, "g_cap": .55, "a_cap": .65},
        "Forward":    {"g": .38, "a": .20, "g_cap": .95, "a_cap": .60},
    }.get(position, {"g": .16, "a": .18, "g_cap": .60, "a_cap": .60})

    def stabilized_rate(count, prior, cap):
        prior_nineties = 8.0
        adjusted = (count + prior * prior_nineties) / (nineties + prior_nineties)
        return min(adjusted, cap)

    goals_p90 = stabilized_rate(goals, priors["g"], priors["g_cap"])
    assists_p90 = stabilized_rate(assists, priors["a"], priors["a_cap"])
    goal_signal = min(goals_p90 / max(priors["g_cap"], .01), 1.0)
    assist_signal = min(assists_p90 / max(priors["a_cap"], .01), 1.0)

    # Position calibration. It changes role emphasis, not the underlying data.
    position_bias = {
        "Goalkeeper": {"PAC": -.08, "SHO": -.18, "PAS": -.04, "DRI": -.10, "DEF": .12, "PHY": .08},
        "Defender":   {"PAC": -.01, "SHO": -.07, "PAS": -.01, "DRI": -.04, "DEF": .10, "PHY": .07},
        "Midfielder": {"PAC": .01, "SHO": .00, "PAS": .07, "DRI": .06, "DEF": .01, "PHY": .00},
        "Forward":    {"PAC": .05, "SHO": .08, "PAS": .00, "DRI": .06, "DEF": -.12, "PHY": .02},
    }.get(position, {k: 0.0 for k in ("PAC", "SHO", "PAS", "DRI", "DEF", "PHY")})

    pac_signal = blend([(top_speed, .55), (sprints, .20), (speed_body, .25)])
    sho_signal = blend([(shot_acc, .43), (goal_signal, .38), (strength_body, .11), (minutes_share, .08)])
    pas_signal = blend([(pass_acc, .58), (assist_signal, .27), (minutes_share, .15)])
    dri_signal = blend([(dribble, .62), (agility_body, .23), (top_speed, .10), (minutes_share, .05)])
    if position == "Goalkeeper":
        # For goalkeepers DEF represents defensive/goalkeeping presence because the schema
        # does not store saves or post-shot xG. Height, strength, aerial duels and discipline
        # therefore carry more weight than field-player tackling volume.
        def_signal = blend([(height_score, .30), (strength_body, .27), (duel_win, .26), (discipline, .12), (pass_acc, .05)])
    else:
        def_signal = blend([(tackles, .31), (interceptions, .29), (duel_win, .22), (discipline, .10), (strength_body, .08)])
    phy_signal = blend([(strength_body, .46), (duel_win, .29), (minutes_share, .15), (height_score, .10)])

    signals = {
        "PAC": max(0.0, min(1.0, pac_signal + position_bias["PAC"])),
        "SHO": max(0.0, min(1.0, sho_signal + position_bias["SHO"])),
        "PAS": max(0.0, min(1.0, pas_signal + position_bias["PAS"])),
        "DRI": max(0.0, min(1.0, dri_signal + position_bias["DRI"])),
        "DEF": max(0.0, min(1.0, def_signal + position_bias["DEF"])),
        "PHY": max(0.0, min(1.0, phy_signal + position_bias["PHY"])),
    }

    # 38-94 is broad enough to differentiate players without unrealistic extremes.
    ratings = {key: clamp(38 + 56 * signal, 35, 94) for key, signal in signals.items()}
    if position == "Goalkeeper":
        # Keep field-player-style attributes realistic for the goalkeeper role.
        ratings["PAC"] = min(ratings["PAC"], 68)
        ratings["SHO"] = min(ratings["SHO"], 50)
        ratings["PAS"] = min(ratings["PAS"], 80)
        ratings["DRI"] = min(ratings["DRI"], 65)
        ratings["DEF"] = max(65, ratings["DEF"])
        ratings["PHY"] = max(65, ratings["PHY"])

    weights_by_position = {
        "Forward":    {"PAC": .19, "SHO": .30, "PAS": .13, "DRI": .20, "DEF": .03, "PHY": .15},
        "Midfielder": {"PAC": .12, "SHO": .13, "PAS": .28, "DRI": .21, "DEF": .11, "PHY": .15},
        "Defender":   {"PAC": .11, "SHO": .04, "PAS": .13, "DRI": .08, "DEF": .38, "PHY": .26},
        "Goalkeeper": {"PAC": .07, "SHO": .02, "PAS": .12, "DRI": .06, "DEF": .43, "PHY": .30},
    }
    weights = weights_by_position.get(position, weights_by_position["Midfielder"])
    overall = clamp(sum(ratings[k] * weights[k] for k in ratings), 40, 92)

    details = {
        "goals_p90": goals_p90,
        "assists_p90": assists_p90,
        "bmi": bmi,
        "speed_body": speed_body,
        "agility_body": agility_body,
        "strength_body": strength_body,
        "discipline": discipline,
    }
    return ratings, overall, details


def tier_from_rating(overall):
    if overall >= 86:
        return "ELITE", "#6ee7b7", "#064e3b"
    if overall >= 78:
        return "GOLD", "#f6c85f", "#5f4200"
    if overall >= 68:
        return "SILVER", "#cbd5e1", "#334155"
    return "BRONZE", "#d89b6d", "#5f321a"


def radar_image(ratings):
    import math
    labels = list(ratings.keys())
    values = [ratings[k] for k in labels]
    cx, cy, radius = 180, 155, 102
    angles = [-math.pi / 2 + i * 2 * math.pi / 6 for i in range(6)]

    def point(angle, r):
        return cx + math.cos(angle) * r, cy + math.sin(angle) * r

    grid = []
    for level in (0.25, 0.5, 0.75, 1.0):
        pts = " ".join(f"{point(a, radius * level)[0]:.1f},{point(a, radius * level)[1]:.1f}" for a in angles)
        grid.append(f'<polygon points="{pts}" fill="none" stroke="#d9e3ea" stroke-width="1.3"/>')
    axes = []
    for a in angles:
        x, y = point(a, radius)
        axes.append(f'<line x1="{cx}" y1="{cy}" x2="{x:.1f}" y2="{y:.1f}" stroke="#dfe7ed" stroke-width="1.1"/>')
    data_pts = " ".join(
        f"{point(a, radius * (v / 100))[0]:.1f},{point(a, radius * (v / 100))[1]:.1f}"
        for a, v in zip(angles, values)
    )
    text = []
    for label, value, a in zip(labels, values, angles):
        x, y = point(a, radius + 29)
        anchor = "middle" if abs(x - cx) <= 25 else ("end" if x < cx else "start")
        text.append(
            f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" fill="#22364a" '
            f'font-family="Arial, sans-serif" font-size="13" font-weight="800">{label} {value}</text>'
        )
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 360 310">'
        f'<rect width="360" height="310" rx="20" fill="#fbfcfd"/>{"".join(grid)}{"".join(axes)}'
        f'<polygon points="{data_pts}" fill="#79d8bd" fill-opacity="0.28" stroke="#2fb78e" stroke-width="4" stroke-linejoin="round"/>'
        f'{"".join(text)}<circle cx="{cx}" cy="{cy}" r="4.5" fill="#2fb78e"/></svg>'
    )
    encoded = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{encoded}"


def render_player_card(player, ratings, overall):
    full_name = f"{player['first_name']} {player['last_name']}"
    initials = (str(player['first_name'])[:1] + str(player['last_name'])[:1]).upper()
    tier, tier_color, tier_text = tier_from_rating(overall)
    club = player['club_name'] if pd.notna(player['club_name']) else "Free agent"
    jersey = f"#{int(player['jersey_number'])}" if pd.notna(player['jersey_number']) else "—"
    age = int(player['age'])
    matches = int(player['matches'])
    goals = int(player['goals'])
    assists = int(player['assists'])
    yellows = int(player['yellow_cards'])
    minutes = int(player['minutes'])
    gpm = goals / matches if matches else 0
    apm = assists / matches if matches else 0
    contribution = (goals + assists) / matches if matches else 0
    avg_minutes = minutes / matches if matches else 0

    stat_bars = "".join(
        f"""<div class="rating-row"><div class="rating-label"><span>{label}</span><b>{value}</b></div>
        <div class="rating-track"><div class="rating-fill" style="width:{value}%"></div></div></div>"""
        for label, value in ratings.items()
    )

    html = f"""
    <div class="player-shell"><div class="hero-card"><div class="identity-side">
    <div class="profile-topline"><span class="tier-pill" style="background:{tier_color};color:{tier_text}">{tier}</span><span class="player-id">PLAYER #{int(player['player_id']):03d}</span></div>
    <div class="profile-main"><div class="avatar">{initials}</div><div class="name-block"><div class="player-name">{full_name}</div><div class="player-role">{player['position']} · {club}</div></div><div class="overall-badge"><b>{overall}</b><span>OVR</span></div></div>
    <div class="identity-grid"><div><span>Nationality</span><b>{player['nationality']}</b></div><div><span>Age</span><b>{age}</b></div><div><span>Number</span><b>{jersey}</b></div><div><span>Club</span><b>{club}</b></div></div>
    <div class="physical-strip"><div><span>HEIGHT</span><b>{float(player['height_cm']):.0f} cm</b></div><div><span>WEIGHT</span><b>{float(player['weight_kg']):.0f} kg</b></div><div><span>BODY TYPE</span><b>{player['body_type']}</b></div><div><span>LEG LENGTH</span><b>{float(player['leg_length_cm']):.0f} cm</b></div></div>
    <div class="quick-performance"><div class="performance-ring" style="--score:{overall}"><div><b>{overall}</b><span>rating</span></div></div><div class="performance-copy"><span class="eyebrow">PLAYER SNAPSHOT</span><b>{goals + assists} goal contributions</b><small>{contribution:.2f} per match · {avg_minutes:.0f} average minutes</small></div></div></div>
    <div class="analysis-side"><div class="chart-box"><div class="panel-title">Skill profile</div><img class="radar-img" src="{radar_image(ratings)}" alt="Player skill radar chart"></div><div class="rating-box"><div class="panel-title">Core attributes</div>{stat_bars}</div></div></div>
    <div class="mini-grid"><div class="mini-card"><span>Appearances</span><b>{matches}</b><small>recorded matches</small></div><div class="mini-card"><span>Goals</span><b>{goals}</b><small>{gpm:.2f} per match</small></div><div class="mini-card"><span>Assists</span><b>{assists}</b><small>{apm:.2f} per match</small></div><div class="mini-card"><span>Minutes</span><b>{minutes}</b><small>{avg_minutes:.0f} average</small></div><div class="mini-card"><span>Yellow cards</span><b>{yellows}</b><small>discipline</small></div><div class="mini-card accent"><span>G+A / match</span><b>{contribution:.2f}</b><small>goal contribution</small></div></div></div>
    """
    html = re.sub(r">\s+<", "><", html.strip())
    if hasattr(st, "html"):
        st.html(html)
    else:
        st.markdown(html, unsafe_allow_html=True)


def _ellipsoid(cx, cy, cz, rx, ry, rz, nu=30, nv=22):
    import numpy as np
    u = np.linspace(0, 2 * np.pi, nu)
    v = np.linspace(0, np.pi, nv)
    x = cx + rx * np.outer(np.cos(u), np.sin(v))
    y = cy + ry * np.outer(np.sin(u), np.sin(v))
    z = cz + rz * np.outer(np.ones_like(u), np.cos(v))
    return x, y, z


def _segment(p1, p2, radius, n=26, m=12):
    import numpy as np
    p1 = np.array(p1, dtype=float)
    p2 = np.array(p2, dtype=float)
    axis = p2 - p1
    length = np.linalg.norm(axis)
    if length == 0:
        return _ellipsoid(*p1, radius, radius, radius)
    w = axis / length
    ref = np.array([0.0, 0.0, 1.0]) if abs(w[2]) < .9 else np.array([0.0, 1.0, 0.0])
    u = np.cross(w, ref); u /= np.linalg.norm(u)
    v = np.cross(w, u)
    t = np.linspace(0, 1, n)
    theta = np.linspace(0, 2 * np.pi, m)
    tt, th = np.meshgrid(t, theta)
    center = p1[:, None, None] + axis[:, None, None] * tt[None, :, :]
    ring = radius * (u[:, None, None] * np.cos(th)[None, :, :] + v[:, None, None] * np.sin(th)[None, :, :])
    pts = center + ring
    return pts[0], pts[1], pts[2]


def build_player_3d_figure(player):
    """Interactive proportional footballer generated from the stored physical profile."""
    import numpy as np
    import plotly.graph_objects as go

    h = float(player["height_cm"])
    w = float(player["weight_kg"])
    shoulder_cm = float(player["shoulder_width_cm"])
    leg_cm = float(player["leg_length_cm"])
    body_type = str(player.get("body_type", "Balanced"))
    position = str(player.get("position", "Midfielder"))

    scale = h / 180.0
    bmi = w / ((h / 100.0) ** 2)
    mass = max(.84, min(1.20, 1.0 + (bmi - 22.4) * .026))
    shoulder_scale = max(.84, min(1.22, shoulder_cm / 45.0))
    leg_fraction = max(.48, min(.60, leg_cm / h))

    total_z = 1.84 * scale
    ankle_z = .105 * scale
    hip_z = total_z * (1.0 - leg_fraction) + .12 * scale
    hip_z = max(.73 * scale, min(1.00 * scale, hip_z))
    shoulder_z = hip_z + .54 * scale
    neck_z = shoulder_z + .18 * scale
    head_z = neck_z + .16 * scale

    type_width = {"Lean": .92, "Balanced": 1.00, "Strong": 1.10, "Tall": .96}.get(body_type, 1.0)
    torso_width = .215 * scale * shoulder_scale * type_width
    torso_depth = .105 * scale * mass
    pelvis_width = torso_width * (.73 if body_type != "Strong" else .77)

    if position == "Goalkeeper":
        jersey, jersey2, shorts, sock = "#1e6f5c", "#2a8c72", "#173d35", "#ecf7f3"
    else:
        jersey, jersey2, shorts, sock = "#2457a7", "#3475cf", "#172b4d", "#f4f7fb"
    palette = {
        "skin": "#d9a27f", "skin_shadow": "#c28b6c", "jersey": jersey, "jersey2": jersey2,
        "shorts": shorts, "sock": sock, "boot": "#20242b", "line": "#8fa2ad", "hair": "#322922"
    }

    traces = []
    def surf(x, y, z, color, opacity=1.0):
        traces.append(go.Surface(
            x=x, y=y, z=z, showscale=False, hoverinfo="skip", opacity=opacity,
            colorscale=[[0, color], [1, color]], surfacecolor=np.zeros_like(x),
            lighting=dict(ambient=.58, diffuse=.72, roughness=.88, specular=.12, fresnel=.08),
            lightposition=dict(x=3, y=-4, z=5)
        ))

    # Torso is layered to create shoulders, chest, waist and kit rather than a single block.
    surf(*_ellipsoid(0, 0, shoulder_z - .13 * scale, torso_width * 1.05, torso_depth * 1.03, .22 * scale), palette["jersey"])
    surf(*_ellipsoid(0, .002, hip_z + .20 * scale, torso_width * .86, torso_depth * .94, .27 * scale), palette["jersey2"])
    surf(*_ellipsoid(0, 0, hip_z, pelvis_width, torso_depth * .96, .15 * scale), palette["shorts"])

    # Neck, head, subtle jaw and hair cap.
    surf(*_segment((0, 0, shoulder_z + .02 * scale), (0, 0, neck_z), .055 * scale * mass), palette["skin_shadow"])
    surf(*_ellipsoid(0, 0, head_z, .112 * scale, .105 * scale, .145 * scale), palette["skin"])
    surf(*_ellipsoid(0, .006 * scale, head_z + .080 * scale, .107 * scale, .102 * scale, .070 * scale), palette["hair"], .98)

    # Arms in a natural relaxed athletic stance.
    arm_x = torso_width * .95
    elbow_z = shoulder_z - .30 * scale
    hand_z = shoulder_z - .62 * scale
    upper_arm_r = .052 * scale * mass * type_width
    forearm_r = .043 * scale * mass
    for side in (-1, 1):
        sx = side * arm_x
        ex = side * (arm_x + .060 * scale)
        hx = side * (arm_x + .078 * scale)
        shoulder_pt = (sx, 0, shoulder_z - .02 * scale)
        sleeve_end = (side * (arm_x + .032 * scale), 0, shoulder_z - .18 * scale)
        elbow_pt = (ex, 0, elbow_z)
        hand_pt = (hx, -.005 * scale, hand_z)
        surf(*_segment(shoulder_pt, sleeve_end, upper_arm_r * 1.12), palette["jersey"])
        surf(*_segment(sleeve_end, elbow_pt, upper_arm_r * .92), palette["skin"])
        surf(*_segment(elbow_pt, hand_pt, forearm_r), palette["skin"])
        surf(*_ellipsoid(hx, -.010 * scale, hand_z - .025 * scale, .046 * scale, .034 * scale, .070 * scale), palette["skin"])

    # Legs use the actual leg-length proportion; stronger profiles receive thicker thighs/calves.
    knee_z = ankle_z + (hip_z - ankle_z) * .49
    thigh_r = .080 * scale * mass * (1.06 if body_type == "Strong" else 1.0)
    calf_r = .061 * scale * mass
    for side in (-1, 1):
        x = side * pelvis_width * .53
        kx = x * 1.04
        sock_top = ankle_z + (knee_z - ankle_z) * .44
        surf(*_segment((x, 0, hip_z - .05 * scale), (kx, 0, knee_z), thigh_r), palette["shorts"])
        surf(*_segment((kx, 0, knee_z), (x * 1.02, 0, sock_top), calf_r), palette["skin"])
        surf(*_segment((x * 1.02, 0, sock_top), (x * 1.01, 0, ankle_z), calf_r * .88), palette["sock"])
        surf(*_ellipsoid(x * 1.01, -.080 * scale, ankle_z - .026 * scale, .073 * scale, .168 * scale, .043 * scale), palette["boot"])

    # Small chest number marker and body measurement guides.
    traces.append(go.Scatter3d(
        x=[0], y=[-torso_depth * 1.05], z=[shoulder_z - .12 * scale], mode="text",
        text=[str(int(player.get("jersey_number"))) if pd.notna(player.get("jersey_number")) else ""],
        textfont=dict(size=18, color="white"), hoverinfo="skip", showlegend=False
    ))
    traces.append(go.Scatter3d(
        x=[-torso_width, torso_width], y=[.01, .01], z=[shoulder_z, shoulder_z], mode="lines",
        line=dict(width=4, color="#8ab6a9"), hoverinfo="skip", showlegend=False
    ))
    traces.append(go.Scatter3d(
        x=[-.47 * scale, -.47 * scale], y=[.24 * scale, .24 * scale], z=[0, total_z], mode="lines+text",
        line=dict(width=3, color=palette["line"]), text=["", f"{h:.0f} cm"],
        textposition="top center", textfont=dict(size=12, color="#52636c"), hoverinfo="skip", showlegend=False
    ))

    theta = np.linspace(0, 2 * np.pi, 100)
    traces.append(go.Scatter3d(
        x=.42 * scale * np.cos(theta), y=.23 * scale * np.sin(theta), z=np.zeros_like(theta), mode="lines",
        line=dict(width=2, color="#dce5e8"), hoverinfo="skip", showlegend=False
    ))

    fig = go.Figure(data=traces)
    fig.update_layout(
        height=560, margin=dict(l=0, r=0, t=48, b=0), showlegend=False,
        title=dict(text=f"Interactive 3D Body Profile · {body_type}", x=.5, font=dict(size=15, color="#233746")),
        scene=dict(
            xaxis=dict(visible=False), yaxis=dict(visible=False), zaxis=dict(visible=False),
            aspectmode="data", bgcolor="rgba(0,0,0,0)",
            camera=dict(eye=dict(x=1.45, y=1.42, z=1.08))
        ),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)"
    )
    return fig

def load_player_table():
    """All players with club, physical profile, season totals, age and label (used by Player Card and Player Comparison)."""
    player_df = read("""
        SELECT p.player_id, p.first_name, p.last_name, p.birth_date, p.position, p.nationality,
               tr.team_id, tr.jersey_number, t.name AS club_name,
               pp.height_cm, pp.weight_kg, pp.shoulder_width_cm, pp.leg_length_cm, pp.body_type, pp.data_source,
               COUNT(st.stat_id) AS matches,
               COALESCE(SUM(st.goals), 0) AS goals,
               COALESCE(SUM(st.assists), 0) AS assists,
               COALESCE(SUM(st.yellow_cards), 0) AS yellow_cards,
               COALESCE(SUM(st.minutes_played), 0) AS minutes
        FROM players p
        LEFT JOIN player_transfers tr ON tr.player_id = p.player_id AND tr.end_date IS NULL
        LEFT JOIN teams t ON t.team_id = tr.team_id
        LEFT JOIN player_physical_profiles pp ON pp.player_id = p.player_id
        LEFT JOIN player_match_stats st ON st.player_id = p.player_id
        GROUP BY p.player_id, p.first_name, p.last_name, p.birth_date, p.position, p.nationality,
                 tr.team_id, tr.jersey_number, t.name, pp.height_cm, pp.weight_kg, pp.shoulder_width_cm,
                 pp.leg_length_cm, pp.body_type, pp.data_source
        ORDER BY p.player_id
    """)

    today = date.today()
    player_df["birth_date"] = pd.to_datetime(player_df["birth_date"]).dt.date
    player_df["age"] = player_df["birth_date"].apply(
        lambda b: today.year - b.year - ((today.month, today.day) < (b.month, b.day))
    )
    for idx, row in player_df.iterrows():
        if pd.isna(row["height_cm"]):
            fallback = default_physical_profile(str(row["position"]))
            for key, value in fallback.items():
                player_df.at[idx, key] = value
    player_df["label"] = player_df.apply(
        lambda r: f"#{int(r['player_id']):03d}  {r['first_name']} {r['last_name']}  ·  {r['position']}", axis=1
    )
    return player_df


def compute_player_card(player):
    """Same calculation as the Player Card: returns (ratings, overall). Used by Player Comparison."""
    physical = {
        "height_cm": float(player["height_cm"]), "weight_kg": float(player["weight_kg"]),
        "shoulder_width_cm": float(player["shoulder_width_cm"]), "leg_length_cm": float(player["leg_length_cm"]),
        "body_type": str(player["body_type"]), "data_source": str(player["data_source"]),
    }
    advanced_df = read_optional(
        f"SELECT * FROM player_advanced_metrics WHERE player_id = {PH}", (int(player["player_id"]),)
    )
    advanced = advanced_df.iloc[0].to_dict() if not advanced_df.empty else {}
    ratings, overall, _ = build_player_ratings(
        str(player["position"]), int(player["matches"]), int(player["goals"]),
        int(player["assists"]), int(player["yellow_cards"]), int(player["minutes"]), physical, advanced
    )
    return ratings, overall


# Interface
st.set_page_config(page_title="Football League", page_icon="⚽", layout="wide")
st.title("⚽ Football League Management System")


st.markdown("""
<style>
:root {
  --pc-card: #ffffff;
  --pc-line: #dce5ec;
  --pc-text: #152233;
  --pc-muted: #6d7d90;
  --pc-accent: #22b78a;
}

.player-shell { margin-top: 14px; }

.hero-card {
  display: grid;
  grid-template-columns: minmax(330px, .92fr) minmax(520px, 1.35fr);
  gap: 22px;
  padding: 22px;
  border: 1px solid var(--pc-line);
  border-radius: 24px;
  background: var(--pc-card);
  box-shadow: 0 14px 34px rgba(40, 61, 83, .10);
}

.identity-side,
.analysis-side { min-width: 0; }

.profile-topline {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
}

.tier-pill {
  padding: 6px 12px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 900;
  letter-spacing: .13em;
}

.player-id {
  color: #8190a2;
  font-size: 11px;
  font-weight: 800;
  letter-spacing: .11em;
}

.profile-main {
  display: grid;
  grid-template-columns: 82px minmax(0, 1fr) 76px;
  gap: 15px;
  align-items: center;
}

.avatar {
  width: 82px;
  height: 82px;
  border-radius: 22px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(145deg, #edf8f5, #eaf4fb);
  border: 1px solid #cfe0e8;
  color: #183346;
  font-size: 27px;
  font-weight: 900;
  letter-spacing: -.04em;
}

.player-name {
  color: var(--pc-text);
  font-size: 29px;
  line-height: 1.02;
  font-weight: 900;
  letter-spacing: -.035em;
}

.player-role {
  margin-top: 7px;
  color: var(--pc-muted);
  font-size: 14px;
  font-weight: 700;
}

.overall-badge {
  width: 76px;
  height: 76px;
  border-radius: 20px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  background: #f3faf7;
  border: 1px solid #caeadd;
}

.overall-badge b {
  color: #15956f;
  font-size: 28px;
  line-height: 1;
  font-weight: 900;
}

.overall-badge span {
  margin-top: 5px;
  color: #718194;
  font-size: 10px;
  font-weight: 900;
  letter-spacing: .13em;
}

.identity-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 9px;
  margin-top: 18px;
}

.identity-grid div {
  min-height: 61px;
  padding: 12px 14px;
  border: 1px solid var(--pc-line);
  border-radius: 15px;
  background: #fbfcfd;
}

.identity-grid span,
.eyebrow {
  display: block;
  margin-bottom: 5px;
  color: #8190a2;
  font-size: 10px;
  font-weight: 900;
  letter-spacing: .10em;
  text-transform: uppercase;
}

.identity-grid b {
  color: #26374b;
  font-size: 13px;
  font-weight: 800;
}

.physical-strip {
  display:grid;
  grid-template-columns:repeat(4,1fr);
  gap:8px;
  margin-top:12px;
}
.physical-strip div { padding:9px 10px; border:1px solid var(--pc-line); border-radius:13px; background:#fbfcfd; }
.physical-strip span { display:block; color:#8190a2; font-size:9px; font-weight:900; letter-spacing:.08em; }
.physical-strip b { display:block; margin-top:4px; color:#26374b; font-size:12px; font-weight:900; }

.quick-performance {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-top: 13px;
  padding: 13px 14px;
  border: 1px solid #d7e8e1;
  border-radius: 17px;
  background: #f7fbf9;
}

.performance-ring {
  --score: 70;
  width: 66px;
  height: 66px;
  flex: 0 0 66px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  background: conic-gradient(var(--pc-accent) calc(var(--score) * 1%), #dfe8e5 0);
  position: relative;
}

.performance-ring::after {
  content: "";
  position: absolute;
  inset: 7px;
  border-radius: 50%;
  background: #fff;
}

.performance-ring > div {
  position: relative;
  z-index: 1;
  text-align: center;
  line-height: 1;
}

.performance-ring b {
  display: block;
  color: #173449;
  font-size: 19px;
  font-weight: 900;
}

.performance-ring span {
  display: block;
  margin-top: 4px;
  color: #8292a3;
  font-size: 8px;
  font-weight: 800;
  text-transform: uppercase;
}

.performance-copy b {
  display: block;
  color: #26374b;
  font-size: 14px;
  font-weight: 900;
}

.performance-copy small {
  display: block;
  margin-top: 4px;
  color: #748598;
  font-size: 11px;
  font-weight: 600;
}

.analysis-side {
  display: grid;
  grid-template-columns: minmax(320px, 1.05fr) minmax(240px, .75fr);
  gap: 14px;
  align-items: stretch;
}

.chart-box,
.rating-box {
  border: 1px solid var(--pc-line);
  border-radius: 19px;
  background: #fbfcfd;
}

.chart-box { padding: 14px 16px 12px; }
.radar-img { display:block; width:100%; max-width:390px; margin:4px auto 0; }
.rating-box { padding: 14px 16px; }

.panel-title {
  margin-bottom: 7px;
  color: #22364a;
  font-size: 13px;
  font-weight: 900;
}

.rating-row { margin-bottom: 11px; }
.rating-row:last-child { margin-bottom: 0; }

.rating-label {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 5px;
  color: #56697f;
  font-size: 11px;
  font-weight: 900;
}

.rating-label b {
  color: #203247;
  font-size: 12px;
}

.rating-track {
  height: 7px;
  overflow: hidden;
  border-radius: 999px;
  background: #e5edf2;
}

.rating-fill {
  height: 100%;
  border-radius: 999px;
  background: linear-gradient(90deg, #48a9e6, #34c49a);
}

.mini-grid {
  display: grid;
  grid-template-columns: repeat(6, 1fr);
  gap: 10px;
  margin-top: 10px;
}

.mini-card {
  min-height: 94px;
  padding: 14px;
  border: 1px solid var(--pc-line);
  border-radius: 17px;
  background: #ffffff;
  box-shadow: 0 8px 20px rgba(40, 61, 83, .05);
}

.mini-card span {
  display: block;
  margin-bottom: 10px;
  color: #7d8ea1;
  font-size: 10px;
  font-weight: 900;
  letter-spacing: .06em;
  text-transform: uppercase;
}

.mini-card b {
  display: block;
  color: #1c2e42;
  font-size: 24px;
  line-height: 1;
  font-weight: 900;
}

.mini-card small {
  display: block;
  margin-top: 7px;
  color: #8292a3;
  font-size: 10px;
  font-weight: 600;
}

.mini-card.accent {
  border-color: #c8e7da;
  background: #f3faf7;
}

.mini-card.accent b { color: #168c69; }

.player-selector-title {
  margin-bottom: -8px;
  color: #7b8b9d;
  font-size: 11px;
  font-weight: 900;
  letter-spacing: .10em;
  text-transform: uppercase;
}

@media (max-width: 1100px) {
  .hero-card { grid-template-columns: 1fr; }
  .mini-grid { grid-template-columns: repeat(3, 1fr); }
}

@media (max-width: 760px) {
  .analysis-side { grid-template-columns: 1fr; }
  .mini-grid { grid-template-columns: repeat(2, 1fr); }
  .profile-main { grid-template-columns: 70px 1fr; }
  .overall-badge { grid-column: 1 / -1; width: 100%; height: 58px; flex-direction: row; gap: 8px; }
  .avatar { width: 70px; height: 70px; }
  .player-name { font-size: 24px; }
  .identity-grid { grid-template-columns: 1fr; }
  .physical-strip { grid-template-columns: repeat(2, 1fr); }
  .hero-card { padding: 16px; }
}
</style>
""", unsafe_allow_html=True)

if "msg" in st.session_state:
    st.success(st.session_state.pop("msg"))


teams = read("SELECT team_id, name FROM teams ORDER BY name")
team_ids = dict(zip(teams["name"], teams["team_id"]))
leagues = read("SELECT league_id, name FROM leagues ORDER BY name")
league_ids = dict(zip(leagues["name"], leagues["league_id"]))

tab_view, tab_manage, tab_ai, tab_pred = st.tabs(["📊 Overview", "✏️ Manage", "🤖 AI Match Analysis", "🔮 AI Match Prediction"])


# Data overview
with tab_view:

    totals = read("""SELECT (SELECT COUNT(*) FROM teams),
                            (SELECT COUNT(*) FROM players),
                            (SELECT COUNT(*) FROM matches),
                            (SELECT COALESCE(SUM(goals), 0) FROM player_match_stats)""")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Clubs", int(totals.iloc[0, 0]))
    c2.metric("Players", int(totals.iloc[0, 1]))
    c3.metric("Matches", int(totals.iloc[0, 2]))
    c4.metric("Goals", int(totals.iloc[0, 3]))

    section = st.radio("View:", ["Clubs", "Players", "Matches", "Leagues", "Top Scorers", "⭐ Player Card", "⚔️ Player Comparison"], horizontal=True)

    if section == "Clubs":
        st.subheader("Clubs and stadiums")

        df = read("""SELECT t.team_id AS "ID", t.name AS "Club", t.city AS "City", t.founded_year AS "Founded",
                            v.name AS "Stadium", v.capacity AS "Capacity"
                     FROM teams t JOIN venues v ON v.venue_id = t.venue_id
                     ORDER BY t.name""")
        st.dataframe(df, use_container_width=True, hide_index=True)

    elif section == "Players":
        st.subheader("Players")
        club = st.selectbox("Filter by club:", ["All players"] + list(team_ids))
        if club == "All players":

            df = read("""SELECT player_id AS "ID", first_name AS "First name", last_name AS "Last name",
                                birth_date AS "Birth date", position AS "Position", nationality AS "Nationality"
                         FROM players ORDER BY last_name""")
        else:

            df = read(f"""SELECT p.first_name AS "First name", p.last_name AS "Last name", p.position AS "Position",
                                 tr.jersey_number AS "Number", tr.start_date AS "From", tr.end_date AS "To"
                          FROM player_transfers tr JOIN players p ON p.player_id = tr.player_id
                          WHERE tr.team_id = {PH} ORDER BY p.last_name""", (int(team_ids[club]),))
        st.dataframe(df, use_container_width=True, hide_index=True)

    elif section == "Matches":
        st.subheader("Matches")
        lg = st.selectbox("Filter by league:", ["All leagues"] + list(league_ids))
        lg_id = 0 if lg == "All leagues" else int(league_ids[lg])

        df = read(f"""SELECT m.match_id AS "ID", m.match_date AS "Date", l.name AS "League", s.name AS "Season",
                             h.name AS "Home", m.home_score AS "Home score", m.away_score AS "Away score",
                             a.name AS "Away", v.name AS "Stadium"
                      FROM matches m
                      JOIN teams h ON h.team_id = m.home_team_id
                      JOIN teams a ON a.team_id = m.away_team_id
                      JOIN venues v ON v.venue_id = m.venue_id
                      JOIN league_seasons ls ON ls.league_season_id = m.league_season_id
                      JOIN leagues l ON l.league_id = ls.league_id
                      JOIN seasons s ON s.season_id = ls.season_id
                      WHERE ({PH} = 0 OR l.league_id = {PH})
                      ORDER BY m.match_date""", (lg_id, lg_id))
        st.dataframe(df, use_container_width=True, hide_index=True)

    elif section == "Leagues":
        st.subheader("Leagues by season")

        df = read("""SELECT l.name AS "League", l.country AS "Country", s.name AS "Season",
                            ls.tier AS "Tier", COUNT(ts.team_id) AS "Teams"
                     FROM league_seasons ls
                     JOIN leagues l ON l.league_id = ls.league_id
                     JOIN seasons s ON s.season_id = ls.season_id
                     LEFT JOIN team_seasons ts ON ts.league_season_id = ls.league_season_id
                     GROUP BY l.name, l.country, s.name, s.year, ls.tier
                     ORDER BY l.name, s.year""")
        st.dataframe(df, use_container_width=True, hide_index=True)

    elif section == "Top Scorers":
        st.subheader("Top scorers (Top 15)")

        df = read("""SELECT p.first_name AS "First name", p.last_name AS "Last name", p.position AS "Position",
                            SUM(st.goals) AS "Goals", SUM(st.assists) AS "Assists"
                     FROM player_match_stats st JOIN players p ON p.player_id = st.player_id
                     GROUP BY p.player_id, p.first_name, p.last_name, p.position
                     ORDER BY SUM(st.goals) DESC, SUM(st.assists) DESC LIMIT 15""")
        st.dataframe(df, use_container_width=True, hide_index=True)

    elif section == "⚔️ Player Comparison":
        try:
            import player_comparison
            player_comparison.render(load_player_table, compute_player_card)
        except Exception as error:
            st.error(f"Player Comparison is unavailable: {error}")

    else:
        st.markdown('<div class="player-selector-title">Interactive player analysis</div>', unsafe_allow_html=True)
        st.subheader("⭐ Player Card")
        st.caption("Physical profile, recorded match statistics and scouting metrics are combined into one transparent player rating model.")

        player_df = load_player_table()

        labels = player_df["label"].tolist()
        if "player_card_index" not in st.session_state:
            st.session_state["player_card_index"] = 0
        st.session_state["player_card_index"] = max(0, min(st.session_state["player_card_index"], len(labels) - 1))

        def go_previous_player():
            idx = (st.session_state.get("player_card_index", 0) - 1) % len(labels)
            st.session_state["player_card_index"] = idx
            st.session_state["player_card_select"] = labels[idx]

        def go_next_player():
            idx = (st.session_state.get("player_card_index", 0) + 1) % len(labels)
            st.session_state["player_card_index"] = idx
            st.session_state["player_card_select"] = labels[idx]

        prev_col, select_col, next_col = st.columns([1, 8, 1])
        with prev_col:
            st.button("←", use_container_width=True, help="Previous player", on_click=go_previous_player)
        with select_col:
            selected_label = st.selectbox(
                "Player", labels, index=st.session_state["player_card_index"],
                label_visibility="collapsed", key="player_card_select"
            )
        with next_col:
            st.button("→", use_container_width=True, help="Next player", on_click=go_next_player)

        selected_index = labels.index(selected_label)
        st.session_state["player_card_index"] = selected_index
        player = player_df.iloc[selected_index]

        physical = {
            "height_cm": float(player["height_cm"]), "weight_kg": float(player["weight_kg"]),
            "shoulder_width_cm": float(player["shoulder_width_cm"]), "leg_length_cm": float(player["leg_length_cm"]),
            "body_type": str(player["body_type"]), "data_source": str(player["data_source"]),
        }
        advanced_df = read_optional(
            f"SELECT * FROM player_advanced_metrics WHERE player_id = {PH}", (int(player["player_id"]),)
        )
        advanced = advanced_df.iloc[0].to_dict() if not advanced_df.empty else {}

        ratings, overall, rating_details = build_player_ratings(
            str(player["position"]), int(player["matches"]), int(player["goals"]),
            int(player["assists"]), int(player["yellow_cards"]), int(player["minutes"]), physical, advanced
        )
        render_player_card(player, ratings, overall)

        model_col, explain_col = st.columns([1.02, .98])
        with model_col:
            try:
                from player_viewer import render_player_glb
                glb_shown = render_player_glb(player)
            except Exception:
                glb_shown = False
            if not glb_shown:
                st.plotly_chart(build_player_3d_figure(player), use_container_width=True, config={"displayModeBar": False})
        with explain_col:
            st.subheader("Rating model")
            st.caption("The rating is calculated from body proportions, match output and football performance metrics. Player ID is never used in the formula.")
            explanation = pd.DataFrame([
                ["PAC", "Top speed + sprints + body proportions", ratings["PAC"]],
                ["SHO", "Shot accuracy + goals/90 + power", ratings["SHO"]],
                ["PAS", "Pass accuracy + assists/90", ratings["PAS"]],
                ["DRI", "Dribble success + agility + speed", ratings["DRI"]],
                ["DEF", "Tackles + interceptions + duels", ratings["DEF"]],
                ["PHY", "Body strength + duels + workload", ratings["PHY"]],
            ], columns=["Attribute", "Main inputs", "Score"])
            st.dataframe(explanation, hide_index=True, use_container_width=True)

            m1, m2, m3 = st.columns(3)
            m1.metric("BMI", f"{rating_details['bmi']:.1f}")
            m2.metric("Goals / 90", f"{rating_details['goals_p90']:.2f}")
            m3.metric("Assists / 90", f"{rating_details['assists_p90']:.2f}")

            st.markdown("**Physical profile**")
            p1, p2, p3, p4 = st.columns(4)
            p1.metric("Height", f"{float(player['height_cm']):.0f} cm")
            p2.metric("Weight", f"{float(player['weight_kg']):.0f} kg")
            p3.metric("Shoulders", f"{float(player['shoulder_width_cm']):.1f} cm")
            p4.metric("Leg length", f"{float(player['leg_length_cm']):.1f} cm")

            st.markdown("**Performance metrics**")
            def fmt_metric(name, suffix="", decimals=1):
                value = advanced.get(name)
                if value is None or pd.isna(value):
                    return "—"
                return f"{float(value):.{decimals}f}{suffix}"
            a1, a2, a3, a4 = st.columns(4)
            a1.metric("Top speed", fmt_metric("top_speed_kmh", " km/h"))
            a2.metric("Pass accuracy", fmt_metric("pass_accuracy_pct", "%"))
            a3.metric("Shot accuracy", fmt_metric("shot_accuracy_pct", "%"))
            a4.metric("Dribble success", fmt_metric("dribble_success_pct", "%"))
            b1, b2, b3, b4 = st.columns(4)
            b1.metric("Sprints / 90", fmt_metric("sprints_p90"))
            b2.metric("Tackles / 90", fmt_metric("tackles_p90"))
            b3.metric("Interceptions / 90", fmt_metric("interceptions_p90"))
            b4.metric("Duels won", fmt_metric("duel_win_pct", "%"))

        history = read(f"""
            SELECT m.match_date AS "Date", h.name AS "Home", a.name AS "Away",
                   m.home_score || ' : ' || m.away_score AS "Score",
                   st.goals AS "Goals", st.assists AS "Assists", st.yellow_cards AS "YC",
                   st.minutes_played AS "Minutes"
            FROM player_match_stats st
            JOIN matches m ON m.match_id = st.match_id
            JOIN teams h ON h.team_id = m.home_team_id
            JOIN teams a ON a.team_id = m.away_team_id
            WHERE st.player_id = {PH}
            ORDER BY m.match_date DESC
            LIMIT 8
        """, (int(player["player_id"]),))

        with st.expander("📈 Recent recorded matches", expanded=False):
            if history.empty:
                st.info("No recorded match statistics are available for this player yet.")
            else:
                st.dataframe(history, use_container_width=True, hide_index=True)


# Data management
with tab_manage:
    action = st.radio("Action:", ["Add Player", "Physical Profile", "Performance Metrics", "Add Match", "Edit Match Score", "Delete Match"], horizontal=True)


    mt = read("""SELECT m.match_id, m.match_id || ': ' || h.name || ' - ' || a.name || ' (' || m.match_date || ')' AS label
                 FROM matches m JOIN teams h ON h.team_id = m.home_team_id JOIN teams a ON a.team_id = m.away_team_id
                 ORDER BY m.match_id""")
    match_ids = dict(zip(mt["label"], mt["match_id"]))

    if action == "Add Player":
        with st.form("new_player"):
            first = st.text_input("First name")
            last = st.text_input("Last name")
            birth = st.date_input("Birth date", value=date(2000, 1, 1), min_value=date(1960, 1, 1))
            pos = st.selectbox("Position", ["Goalkeeper", "Defender", "Midfielder", "Forward"])
            country = st.text_input("Nationality")
            ok = st.form_submit_button("Save")
        if ok:
            if not first or not last or not country:
                st.error("Enter first name, last name and nationality")
            else:

                new_id = int(read("SELECT COALESCE(MAX(player_id), 0) + 1 AS n FROM players").iloc[0, 0])

                err = write(f"INSERT INTO players (player_id, first_name, last_name, birth_date, position, nationality) "
                            f"VALUES ({PH}, {PH}, {PH}, {PH}, {PH}, {PH})", (new_id, first, last, str(birth), pos, country))
                st.error(err) if err else done(f"Player {first} {last} added (id {new_id})")

    elif action == "Physical Profile":
        player_options = read("SELECT player_id, first_name, last_name, position FROM players ORDER BY player_id")
        player_options["label"] = player_options.apply(lambda r: f"#{int(r['player_id']):03d} {r['first_name']} {r['last_name']} · {r['position']}", axis=1)
        selected_phys = st.selectbox("Player", player_options["label"].tolist())
        pid = int(player_options.loc[player_options["label"] == selected_phys, "player_id"].iloc[0])
        pos_phys = str(player_options.loc[player_options["label"] == selected_phys, "position"].iloc[0])
        current = read(f"SELECT * FROM player_physical_profiles WHERE player_id = {PH}", (pid,))
        d = default_physical_profile(pos_phys) if current.empty else current.iloc[0].to_dict()
        with st.form("physical_profile_form"):
            c1, c2 = st.columns(2)
            with c1:
                height = st.number_input("Height (cm)", 140.0, 220.0, float(d["height_cm"]), 0.5)
                weight = st.number_input("Weight (kg)", 40.0, 150.0, float(d["weight_kg"]), 0.5)
                shoulder = st.number_input("Shoulder width (cm)", 30.0, 70.0, float(d["shoulder_width_cm"]), 0.5)
            with c2:
                leg = st.number_input("Leg length (cm)", 60.0, 130.0, float(d["leg_length_cm"]), 0.5)
                body_types = ["Lean", "Balanced", "Strong", "Tall"]
                current_body = str(d.get("body_type", "Balanced"))
                body = st.selectbox("Body type", body_types, index=body_types.index(current_body) if current_body in body_types else 1)
                source = "manual"
            ok = st.form_submit_button("Save physical profile")
        if ok:
            if USE_POSTGRES:
                sql = f"""INSERT INTO player_physical_profiles
                    (player_id, height_cm, weight_kg, shoulder_width_cm, leg_length_cm, body_type, data_source)
                    VALUES ({PH},{PH},{PH},{PH},{PH},{PH},{PH})
                    ON CONFLICT (player_id) DO UPDATE SET height_cm=EXCLUDED.height_cm, weight_kg=EXCLUDED.weight_kg,
                    shoulder_width_cm=EXCLUDED.shoulder_width_cm, leg_length_cm=EXCLUDED.leg_length_cm,
                    body_type=EXCLUDED.body_type, data_source=EXCLUDED.data_source"""
            else:
                sql = """INSERT INTO player_physical_profiles
                    (player_id, height_cm, weight_kg, shoulder_width_cm, leg_length_cm, body_type, data_source)
                    VALUES (?,?,?,?,?,?,?)
                    ON CONFLICT(player_id) DO UPDATE SET height_cm=excluded.height_cm, weight_kg=excluded.weight_kg,
                    shoulder_width_cm=excluded.shoulder_width_cm, leg_length_cm=excluded.leg_length_cm,
                    body_type=excluded.body_type, data_source=excluded.data_source"""
            err = write(sql, (pid, height, weight, shoulder, leg, body, source))
            st.error(err) if err else done("Physical profile updated")

    elif action == "Performance Metrics":
        st.caption("Performance metrics directly influence speed, shooting, passing, dribbling, defending and physical ratings.")
        player_options = read("SELECT player_id, first_name, last_name, position FROM players ORDER BY player_id")
        player_options["label"] = player_options.apply(
            lambda r: f"#{int(r['player_id']):03d} {r['first_name']} {r['last_name']} · {r['position']}", axis=1
        )
        selected_adv = st.selectbox("Player", player_options["label"].tolist(), key="advanced_player")
        pid_adv = int(player_options.loc[player_options["label"] == selected_adv, "player_id"].iloc[0])
        current_adv = read_optional(
            f"SELECT * FROM player_advanced_metrics WHERE player_id = {PH}", (pid_adv,)
        )
        existing = {} if current_adv.empty else current_adv.iloc[0].to_dict()

        def txt(name, label, placeholder):
            value = existing.get(name)
            initial = "" if value is None or pd.isna(value) else str(round(float(value), 2))
            return st.text_input(label, value=initial, placeholder=placeholder)

        with st.form("advanced_metrics_form"):
            c1, c2 = st.columns(2)
            with c1:
                top_speed_text = txt("top_speed_kmh", "Top speed, km/h", "e.g. 33.4")
                sprints_text = txt("sprints_p90", "Sprints / 90", "e.g. 18.5")
                shot_text = txt("shot_accuracy_pct", "Shot accuracy, %", "e.g. 55")
                pass_text = txt("pass_accuracy_pct", "Pass accuracy, %", "e.g. 86")
            with c2:
                dribble_text = txt("dribble_success_pct", "Dribble success, %", "e.g. 61")
                tackles_text = txt("tackles_p90", "Tackles / 90", "e.g. 2.8")
                interceptions_text = txt("interceptions_p90", "Interceptions / 90", "e.g. 1.7")
                duel_text = txt("duel_win_pct", "Duels won, %", "e.g. 58")
            adv_source = "manual"
            ok_adv = st.form_submit_button("Save performance metrics")

        if ok_adv:
            def parse_optional(text, label, low, high):
                text = text.strip().replace(",", ".")
                if not text:
                    return None
                try:
                    value = float(text)
                except ValueError:
                    raise ValueError(f"{label}: enter a number or leave the field empty")
                if not (low <= value <= high):
                    raise ValueError(f"{label}: allowed range is {low}–{high}")
                return value

            try:
                values = (
                    parse_optional(top_speed_text, "Top speed", 15, 45),
                    parse_optional(sprints_text, "Sprints / 90", 0, 60),
                    parse_optional(shot_text, "Shot accuracy", 0, 100),
                    parse_optional(pass_text, "Pass accuracy", 0, 100),
                    parse_optional(dribble_text, "Dribble success", 0, 100),
                    parse_optional(tackles_text, "Tackles / 90", 0, 15),
                    parse_optional(interceptions_text, "Interceptions / 90", 0, 12),
                    parse_optional(duel_text, "Duels won", 0, 100),
                )
            except ValueError as e:
                st.error(str(e))
            else:
                if USE_POSTGRES:
                    sql = f"""INSERT INTO player_advanced_metrics
                        (player_id, top_speed_kmh, sprints_p90, shot_accuracy_pct, pass_accuracy_pct,
                         dribble_success_pct, tackles_p90, interceptions_p90, duel_win_pct, data_source)
                        VALUES ({PH},{PH},{PH},{PH},{PH},{PH},{PH},{PH},{PH},{PH})
                        ON CONFLICT (player_id) DO UPDATE SET
                        top_speed_kmh=EXCLUDED.top_speed_kmh, sprints_p90=EXCLUDED.sprints_p90,
                        shot_accuracy_pct=EXCLUDED.shot_accuracy_pct, pass_accuracy_pct=EXCLUDED.pass_accuracy_pct,
                        dribble_success_pct=EXCLUDED.dribble_success_pct, tackles_p90=EXCLUDED.tackles_p90,
                        interceptions_p90=EXCLUDED.interceptions_p90, duel_win_pct=EXCLUDED.duel_win_pct,
                        data_source=EXCLUDED.data_source"""
                else:
                    sql = """INSERT INTO player_advanced_metrics
                        (player_id, top_speed_kmh, sprints_p90, shot_accuracy_pct, pass_accuracy_pct,
                         dribble_success_pct, tackles_p90, interceptions_p90, duel_win_pct, data_source)
                        VALUES (?,?,?,?,?,?,?,?,?,?)
                        ON CONFLICT(player_id) DO UPDATE SET
                        top_speed_kmh=excluded.top_speed_kmh, sprints_p90=excluded.sprints_p90,
                        shot_accuracy_pct=excluded.shot_accuracy_pct, pass_accuracy_pct=excluded.pass_accuracy_pct,
                        dribble_success_pct=excluded.dribble_success_pct, tackles_p90=excluded.tackles_p90,
                        interceptions_p90=excluded.interceptions_p90, duel_win_pct=excluded.duel_win_pct,
                        data_source=excluded.data_source"""
                err = write(sql, (pid_adv, *values, adv_source))
                if err:
                    st.error(err)
                else:
                    done("Performance metrics saved — the Player Card is recalculated automatically.")


    elif action == "Add Match":
        ls = read("""SELECT ls.league_season_id, l.name || ' - ' || s.name AS label
                     FROM league_seasons ls JOIN leagues l ON l.league_id = ls.league_id
                     JOIN seasons s ON s.season_id = ls.season_id ORDER BY label""")
        ls_ids = dict(zip(ls["label"], ls["league_season_id"]))
        with st.form("new_match"):
            comp = st.selectbox("League and season", list(ls_ids))
            home = st.selectbox("Home team", list(team_ids))
            away = st.selectbox("Away team", list(team_ids), index=1)
            when = st.date_input("Match date", value=date.today())
            hs = st.number_input("Home goals", min_value=0, value=0, step=1)
            as_ = st.number_input("Away goals", min_value=0, value=0, step=1)
            ok = st.form_submit_button("Save")
        if ok:
            if home == away:
                st.error("Home and away teams must be different")
            else:
                new_id = int(read("SELECT COALESCE(MAX(match_id), 0) + 1 AS n FROM matches").iloc[0, 0])

                venue = int(read(f"SELECT venue_id FROM teams WHERE team_id = {PH}", (int(team_ids[home]),)).iloc[0, 0])

                err = write(f"INSERT INTO matches (match_id, league_season_id, home_team_id, away_team_id, venue_id, match_date, home_score, away_score) "
                            f"VALUES ({PH}, {PH}, {PH}, {PH}, {PH}, {PH}, {PH}, {PH})",
                            (new_id, int(ls_ids[comp]), int(team_ids[home]), int(team_ids[away]), venue, str(when), int(hs), int(as_)))
                st.error(err) if err else done(f"Match {home} - {away} added (id {new_id})")

    elif action == "Edit Match Score":
        with st.form("edit_match"):
            label = st.selectbox("Match", list(match_ids))
            hs = st.number_input("New home score", min_value=0, value=0, step=1)
            as_ = st.number_input("New away score", min_value=0, value=0, step=1)
            ok = st.form_submit_button("Update")
        if ok:

            err = write(f"UPDATE matches SET home_score = {PH}, away_score = {PH} WHERE match_id = {PH}",
                        (int(hs), int(as_), int(match_ids[label])))
            st.error(err) if err else done("Match score updated")

    else:
        with st.form("del_match"):
            label = st.selectbox("Match to delete", list(match_ids))
            ok = st.form_submit_button("Delete")
        if ok:
            mid = int(match_ids[label])

            err = write(f"DELETE FROM player_match_stats WHERE match_id = {PH}", (mid,))

            err = err or write(f"DELETE FROM matches WHERE match_id = {PH}", (mid,))
            st.error(err) if err else done("Match deleted")


# AI Match Analysis (video analysis + AI Coach), see ai_match_tab.py
with tab_ai:
    try:
        import ai_match_tab
        ai_match_tab.render(read, get_connection, PH, USE_POSTGRES)
    except Exception as error:
        st.error(f"AI Match Analysis is unavailable: {error}")


# AI Match Prediction (weighted scoring model), see match_prediction.py and match_prediction_tab.py
with tab_pred:
    try:
        import match_prediction_tab
        match_prediction_tab.render(read, get_connection, PH, teams, USE_POSTGRES)
    except Exception as error:
        st.error(f"AI Match Prediction is unavailable: {error}")
