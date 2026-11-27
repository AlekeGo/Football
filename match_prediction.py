"""AI Match Prediction: simple, deterministic weighted scoring model (no ML, no random).

Pipeline:  history stats (PostgreSQL)  +  optional video metrics  ->  team strength 0..1
           -> strength difference -> win / draw / loss probabilities and a predicted score.
This module has NO Streamlit code, so every formula can be tested and explained separately.
"""
import math

# ---------------------------------------------------------------- weights (edit here)
HISTORY_WEIGHT = 0.65          # share of history in the final team score (when video exists)
VIDEO_WEIGHT = 0.35            # share of video analysis (a team without video uses history 100%)

# inside the history score (sum = 1.0)
H_POINTS_PER_GAME = 0.40
H_GOAL_DIFFERENCE = 0.25
H_GOALS_SCORED = 0.15
H_GOALS_CONCEDED = 0.20        # fewer conceded goals = better

# inside the video score (sum = 1.0). Ball visibility is NOT used: it is only a confidence hint.
V_PASSING = 0.30
V_AVG_SPEED = 0.20
V_MAX_SPEED = 0.15
V_DISTANCE = 0.25
V_PASS_LENGTH = 0.10

# normalisation ranges: value is mapped to 0..1 and clamped
PPG_MAX = 3.0                  # points per game 0..3
GD_RANGE = 2.0                 # goal difference per match -2..+2
GOALS_MAX = 3.5                # goals scored / conceded per match 0..3.5
PASSES_PER_MIN_MAX = 40.0
AVG_SPEED_MAX = 15.0           # km/h
MAX_SPEED_MAX = 36.0           # km/h (the video module ignores faster values)
DIST_PER_PLAYER_MIN_MAX = 120.0  # metres per tracked player per minute
PASS_LENGTH_MAX = 25.0         # metres

# probabilities
LOGISTIC_K = 5.0               # how strongly a strength difference moves the win chance
DRAW_BASE, DRAW_EXTRA, DRAW_WIDTH = 0.18, 0.12, 0.25   # draw = 18% .. 30%, highest for equal teams
P_MIN, P_MAX = 0.05, 0.80      # a win probability is never below 5% or above 80%

# predicted score
SCORE_ADJUST = 0.6             # goals added to the favourite / removed from the underdog (x strength diff)
MAX_GOALS = 5


def _norm(value, low, high):
    return max(0.0, min(1.0, (value - low) / (high - low)))


# ---------------------------------------------------------------- history from PostgreSQL
def get_team_history(read, ph, team_id):
    """Real statistics from table `matches` (home and away games with a result)."""
    df = read(f"""
        WITH g AS (
            SELECT home_team_id AS tid, home_score AS gf, away_score AS ga FROM matches
            WHERE home_score IS NOT NULL AND away_score IS NOT NULL
            UNION ALL
            SELECT away_team_id, away_score, home_score FROM matches
            WHERE home_score IS NOT NULL AND away_score IS NOT NULL)
        SELECT COUNT(*) AS played,
               COALESCE(SUM(CASE WHEN gf > ga THEN 1 ELSE 0 END), 0) AS wins,
               COALESCE(SUM(CASE WHEN gf = ga THEN 1 ELSE 0 END), 0) AS draws,
               COALESCE(SUM(CASE WHEN gf < ga THEN 1 ELSE 0 END), 0) AS losses,
               COALESCE(SUM(gf), 0) AS gf, COALESCE(SUM(ga), 0) AS ga
        FROM g WHERE tid = {ph}""", (int(team_id),))
    return history_from_counts(*(int(df.iloc[0][c]) for c in ("played", "wins", "draws", "losses", "gf", "ga")))


def history_from_counts(played, wins, draws, losses, gf, ga):
    n = max(played, 1)
    return {"played": played, "wins": wins, "draws": draws, "losses": losses,
            "goals_for": gf, "goals_against": ga, "goal_diff": gf - ga,
            "avg_for": gf / n if played else 0.0, "avg_against": ga / n if played else 0.0,
            "ppg": (3 * wins + draws) / n if played else 0.0}


def get_league_average(read):
    """Average goals per team per match, used as a fallback for a team with no matches."""
    df = read("SELECT COALESCE(AVG(home_score), 1.3) AS h, COALESCE(AVG(away_score), 1.1) AS a FROM matches")
    return float(df.iloc[0]["h"] + df.iloc[0]["a"]) / 2


# ---------------------------------------------------------------- scores
def history_score(h):
    """0..1 from points per game, goal difference, goals scored and goals conceded."""
    if h["played"] == 0:
        return 0.5, {}
    parts = {
        "points per game": _norm(h["ppg"], 0, PPG_MAX),
        "goal difference": _norm(h["goal_diff"] / h["played"], -GD_RANGE, GD_RANGE),
        "goals scored": _norm(h["avg_for"], 0, GOALS_MAX),
        "defence (goals conceded)": 1 - _norm(h["avg_against"], 0, GOALS_MAX),
    }
    w = (H_POINTS_PER_GAME, H_GOAL_DIFFERENCE, H_GOALS_SCORED, H_GOALS_CONCEDED)
    return sum(p * x for p, x in zip(parts.values(), w)), parts


def video_summary(res):
    """Pick the needed numbers out of the result of ai_video_analysis.analyze_video()."""
    minutes = max(float(res.get("duration_seconds") or 0), 1.0) / 60
    players = max(int(res.get("players_detected") or 0), 1)
    passes = int(res.get("passes_detected") or 0)
    distance = float(res.get("total_distance_m") or 0)
    return {"passes": passes,
            "passes_per_min": passes / minutes,
            "avg_speed": float(res.get("avg_speed_kmh") or 0),
            "max_speed": float(res.get("max_speed_kmh") or 0),
            "distance": distance,
            "dist_per_player_min": distance / players / minutes,
            "avg_pass_len": float(res.get("average_pass_length_m") or 0),
            "longest_pass": float(res.get("longest_pass_m") or 0),
            "players": int(res.get("players_detected") or 0),
            "ball_visible": float(res.get("ball_detected_ratio") or 0)}


def video_score(v):
    """0..1 from passing activity, speed, distance and pass length."""
    parts = {
        "passing activity": _norm(v["passes_per_min"], 0, PASSES_PER_MIN_MAX),
        "average speed": _norm(v["avg_speed"], 0, AVG_SPEED_MAX),
        "maximum speed": _norm(v["max_speed"], 0, MAX_SPEED_MAX),
        "movement / distance": _norm(v["dist_per_player_min"], 0, DIST_PER_PLAYER_MIN_MAX),
        "pass length": _norm(v["avg_pass_len"], 0, PASS_LENGTH_MAX),
    }
    w = (V_PASSING, V_AVG_SPEED, V_MAX_SPEED, V_DISTANCE, V_PASS_LENGTH)
    return sum(p * x for p, x in zip(parts.values(), w)), parts


def video_confidence(v):
    """Ball visibility only tells how reliable the video numbers are - it is not a strength value."""
    if v is None:
        return None
    r = v["ball_visible"]
    return "High" if r >= 0.6 else "Medium" if r >= 0.3 else "Low"


def team_strength(hist, video):
    """Final score 0..1.  No video -> history 100%.  With video -> 65% history + 35% video."""
    h, _ = history_score(hist)
    if video is None:
        return {"history": h, "video": None, "final": h, "history_weight": 1.0, "video_weight": 0.0}
    v, _ = video_score(video)
    return {"history": h, "video": v, "final": HISTORY_WEIGHT * h + VIDEO_WEIGHT * v,
            "history_weight": HISTORY_WEIGHT, "video_weight": VIDEO_WEIGHT}


# ---------------------------------------------------------------- probabilities and score
def probabilities(score_a, score_b):
    """Returns whole percents (A win, draw, B win) that always add up to 100."""
    diff = score_a - score_b
    a_no_draw = 1 / (1 + math.exp(-LOGISTIC_K * diff))
    draw = DRAW_BASE + DRAW_EXTRA * math.exp(-(diff / DRAW_WIDTH) ** 2)
    pa = min(max((1 - draw) * a_no_draw, P_MIN), P_MAX)
    pb = min(max((1 - draw) * (1 - a_no_draw), P_MIN), P_MAX)
    a, b = round(pa * 100), round(pb * 100)
    return a, 100 - a - b, b


def predicted_score(hist_a, hist_b, score_a, score_b, league_avg=1.2):
    """Expected goals = average of (own scoring, opponent conceding) + small strength adjustment."""
    def avg_for(h):
        return h["avg_for"] if h["played"] else league_avg

    def avg_against(h):
        return h["avg_against"] if h["played"] else league_avg
    diff = score_a - score_b
    ga = (avg_for(hist_a) + avg_against(hist_b)) / 2 + SCORE_ADJUST * diff
    gb = (avg_for(hist_b) + avg_against(hist_a)) / 2 - SCORE_ADJUST * diff

    def clip(x):
        return max(0, min(MAX_GOALS, int(math.floor(x + 0.5))))
    return clip(ga), clip(gb)


# ---------------------------------------------------------------- explanations
def _better(name_a, name_b, va, vb, fmt, higher_better=True, eps=0.05):
    """(winner, loser, winner_value, loser_value) or None when the values are almost equal."""
    if abs(va - vb) < eps:
        return None
    a_wins = (va > vb) == higher_better
    win, lose = (name_a, name_b) if a_wins else (name_b, name_a)
    wv, lv = (va, vb) if a_wins else (vb, va)
    return win, lose, fmt.format(wv), fmt.format(lv)


def reasons(name_a, name_b, hist_a, hist_b, vid_a, vid_b, st_a, st_b):
    """3-5 sentences; each one is created only from numbers that were really calculated."""
    hist, vid = [], []
    if hist_a["played"] and hist_b["played"]:
        c = _better(name_a, name_b, hist_a["ppg"], hist_b["ppg"], "{:.2f}")
        if c:
            hist.append(f"{c[0]} has a higher historical points-per-game value ({c[2]} vs {c[3]}).")
        c = _better(name_a, name_b, hist_a["avg_against"], hist_b["avg_against"], "{:.2f}", higher_better=False)
        if c:
            hist.append(f"{c[1]} concedes more goals on average ({c[3]} vs {c[2]} per match).")
        c = _better(name_a, name_b, hist_a["avg_for"], hist_b["avg_for"], "{:.2f}")
        if c:
            hist.append(f"{c[0]} scores more goals per match ({c[2]} vs {c[3]}).")
    else:
        hist.append("At least one team has no recorded matches, so league-average values were used for it.")
    if vid_a and vid_b:
        # only real values from the clips (no passes-per-minute estimate)
        c = _better(name_a, name_b, vid_a["passes"], vid_b["passes"], "{:d}", eps=1)
        if c:
            word = "slightly more" if abs(vid_a["passes"] - vid_b["passes"]) <= 3 else "more"
            vid.append(f"{c[0]} recorded {word} detected passes in the uploaded clip ({c[2]} vs {c[3]}).")
        if vid_a["avg_pass_len"] > 0 and vid_b["avg_pass_len"] > 0:
            c = _better(name_a, name_b, vid_a["avg_pass_len"], vid_b["avg_pass_len"], "{:.1f} m",
                        higher_better=False, eps=1.0)
            if c:
                vid.append(f"{c[0]} showed shorter average passing distances ({c[2]} vs {c[3]}).")
        c = _better(name_a, name_b, vid_a["distance"], vid_b["distance"], "{:.0f} m",
                    eps=0.05 * max(vid_a["distance"], vid_b["distance"], 1))
        if c:
            vid.append(f"{c[0]} covered more estimated total distance ({c[2]} vs {c[3]}).")
        c = _better(name_a, name_b, vid_a["avg_speed"], vid_b["avg_speed"], "{:.1f} km/h", eps=0.5)
        if c:
            vid.append(f"{c[0]} had a higher average estimated speed ({c[2]} vs {c[3]}).")
        c = _better(name_a, name_b, vid_a["max_speed"], vid_b["max_speed"], "{:.1f} km/h", eps=0.5)
        if c:
            vid.append(f"{c[0]} had a higher maximum estimated speed ({c[2]} vs {c[3]}).")
    elif vid_a or vid_b:
        who = name_a if vid_a else name_b
        vid.append(f"Video metrics were available only for {who}; the other team is rated by history alone.")
    if abs(st_a["final"] - st_b["final"]) < 0.03:
        last = "The final strength scores are very close, so a draw is a realistic outcome."
    else:
        fav = name_a if st_a["final"] > st_b["final"] else name_b
        last = (f"{fav} has the higher overall strength score "
                f"({max(st_a['final'], st_b['final']):.2f} vs {min(st_a['final'], st_b['final']):.2f}).")
    return hist[:3 if not vid else 2] + vid[:2] + [last]


def main_reason(name_a, name_b, st_a, st_b):
    """One sentence for the summary card, built from the already calculated scores."""
    if abs(st_a["final"] - st_b["final"]) < 0.03:
        return "The two teams are very close in strength."
    a_fav = st_a["final"] > st_b["final"]
    fav, s_f, s_o = (name_a, st_a, st_b) if a_fav else (name_b, st_b, st_a)
    text = f"{fav} has stronger historical results" if s_f["history"] > s_o["history"] else f"{fav} has the higher overall score"
    if s_f["video"] is not None and s_o["video"] is not None and s_f["video"] > s_o["video"]:
        text += " and higher overall video performance"
    return text + "."


def key_advantages(hist, vid, hist_opp, vid_opp):
    """Football advantages only (goals, points, passes, speed, distance). Ball visibility is NOT one."""
    out = []
    if hist["played"] and hist_opp["played"]:
        if hist["avg_for"] > hist_opp["avg_for"] + 0.2:
            out.append("Stronger attack")
        if hist["avg_against"] < hist_opp["avg_against"] - 0.2:
            out.append("Better defensive record")
        if hist["ppg"] > hist_opp["ppg"] + 0.2:
            out.append("Better results (points per game)")
    if vid and vid_opp:
        if vid["passes"] > vid_opp["passes"]:
            out.append("More detected passes")
        if vid["avg_speed"] > vid_opp["avg_speed"] + 0.5:
            out.append("Higher average speed")
        elif abs(vid["avg_speed"] - vid_opp["avg_speed"]) <= 0.5 and vid["max_speed"] > vid_opp["max_speed"] + 0.5:
            out.append("Higher maximum speed")
        if vid["distance"] > vid_opp["distance"] * 1.05:
            out.append("More movement (estimated distance)")
    return out


def win_needs(hist, vid, hist_opp, vid_opp):
    """2 short rule-based points: what the team should do to win."""
    tips = []
    if hist["played"] and hist_opp["played"]:
        if hist["avg_against"] > hist_opp["avg_against"] + 0.2:
            tips.append("Reduce defensive space because the team concedes more goals.")
        if hist["avg_for"] < hist_opp["avg_for"] - 0.2:
            tips.append("Create more chances: scoring output is below the opponent's.")
        elif hist["avg_for"] > hist_opp["avg_for"] + 0.2:
            tips.append("Maintain current attacking output.")
    if vid and vid_opp:
        if vid["avg_pass_len"] > vid_opp["avg_pass_len"] + 3:
            tips.append("Use shorter passing options to maintain possession.")
        if vid["passes"] < vid_opp["passes"]:
            tips.append("Get more players involved in passing: fewer passes were detected than for the opponent.")
        if vid["max_speed"] > vid_opp["max_speed"] + 1:
            tips.append("Use its speed advantage for quick transitions.")
        if vid["distance"] < vid_opp["distance"] * 0.95:
            tips.append("Increase movement off the ball: estimated distance covered is lower.")
    for f in ("Keep a compact shape and avoid conceding the first goal.",
              "Take the chances that are created."):
        if len(tips) >= 2:
            break
        tips.append(f)
    return tips[:2]


def prediction_confidence(hist_a, hist_b, conf_a, conf_b, name_a, name_b):
    """Quality of the INPUT data (not a statistical certainty). Returns (level, explanation)."""
    least = min(hist_a["played"], hist_b["played"])
    history = "good" if least >= 3 else "limited" if least >= 2 else "poor"
    confs = [(n, c) for n, c in ((name_a, conf_a), (name_b, conf_b)) if c]
    usable = [c for _, c in confs if c in ("Medium", "High")]
    weak = [n for n, c in confs if c == "Low"]
    h_text = {"good": "Both teams have enough historical matches",
              "limited": "Historical data is limited (a team has only 2 matches)",
              "poor": "At least one team has fewer than 2 historical matches"}[history]
    if history == "poor":
        level, why = "Low", h_text + "."
    elif not confs:
        if history == "good":
            level, why = "Medium", h_text + "; no video was uploaded, so the prediction uses history only."
        else:
            level, why = "Low", h_text + ", and no video was uploaded."
    elif len(confs) == 2 and len(usable) == 2:
        if history == "good":
            level, why = "High", h_text + " and both videos have Medium/High detection confidence."
        else:
            level, why = "Medium", h_text + ", although both videos have Medium/High detection confidence."
    elif len(usable) >= 1:
        level = "Medium"
        if len(confs) == 1:
            why = h_text + ", but only one video was uploaded."
        else:
            why = h_text + f", but the {weak[0]} video has Low detection confidence."
    else:
        level, why = "Low", h_text + ", but the uploaded video(s) have Low detection confidence."
    return level, why


def coach_notes(hist, vid, hist_opp, vid_opp):
    """3 short rule-based remarks for one team (in the spirit of ai_coach.py)."""
    tips = []
    if hist["played"] and hist_opp["played"]:
        if hist["avg_against"] > hist_opp["avg_against"] + 0.2:
            tips.append("Reduce space between the lines: the team concedes more goals than the opponent.")
        elif hist["avg_against"] < hist_opp["avg_against"] - 0.2:
            tips.append("The defensive record is stronger - keep the current compact shape.")
        if hist["avg_for"] < hist_opp["avg_for"] - 0.2:
            tips.append("Create more chances: scoring output is below the opponent's.")
        elif hist["avg_for"] > hist_opp["avg_for"] + 0.2:
            tips.append("Attack is a strength - use it early in the match.")
        if hist["ppg"] < 1.0:
            tips.append("Results are weak so far - focus on not conceding the first goal.")
    if vid:
        if vid["passes_per_min"] < 10:
            tips.append("Improve ball circulation: few passes were detected in the video.")
        elif vid_opp and vid["passes_per_min"] > vid_opp["passes_per_min"]:
            tips.append("Maintain the current passing tempo.")
        if vid["avg_pass_len"] > 18:
            tips.append("Passes were long - add short options to keep possession safer.")
        elif 0 < vid["avg_pass_len"] < 8:
            tips.append("Passes were short - use wide areas more often to progress the ball.")
        if vid["max_speed"] >= 22:
            tips.append("Use the fastest players in quick transitions.")
        elif vid["avg_speed"] < 4:
            tips.append("Raise the tempo: movement in the video was low.")
    fillers = ["Keep good distances between players so the ball carrier always has an option.",
               "Avoid relying only on fast transitions; mix in patient build-up.",
               "Work on quick first touches to keep attacks moving."]
    for f in fillers:
        if len(tips) >= 3:
            break
        tips.append(f)
    return tips[:3]


# ---------------------------------------------------------------- one call for the UI
def predict(read, ph, team_a, team_b, name_a, name_b, res_a=None, res_b=None):
    """team_a/team_b = team ids; res_a/res_b = results of ai_video_analysis (or None)."""
    if team_a == team_b:
        raise ValueError("Team A and Team B must be different.")
    hist_a, hist_b = get_team_history(read, ph, team_a), get_team_history(read, ph, team_b)
    vid_a = video_summary(res_a) if res_a else None
    vid_b = video_summary(res_b) if res_b else None
    st_a, st_b = team_strength(hist_a, vid_a), team_strength(hist_b, vid_b)
    pa, pdraw, pb = probabilities(st_a["final"], st_b["final"])
    prob_history = probabilities(st_a["history"], st_b["history"])  # same formula, video score left out
    conf_level, conf_why = prediction_confidence(hist_a, hist_b, video_confidence(vid_a),
                                                 video_confidence(vid_b), name_a, name_b)
    goals = predicted_score(hist_a, hist_b, st_a["final"], st_b["final"], get_league_average(read))
    return {"name_a": name_a, "name_b": name_b, "team_a": team_a, "team_b": team_b,
            "hist_a": hist_a, "hist_b": hist_b, "vid_a": vid_a, "vid_b": vid_b,
            "st_a": st_a, "st_b": st_b,
            "vid_parts_a": video_score(vid_a)[1] if vid_a else {},
            "vid_parts_b": video_score(vid_b)[1] if vid_b else {},
            "prob": (pa, pdraw, pb), "goals": goals, "prob_history": prob_history,
            "confidence": conf_level, "confidence_why": conf_why,
            "main_reason": main_reason(name_a, name_b, st_a, st_b),
            "adv_a": key_advantages(hist_a, vid_a, hist_b, vid_b),
            "adv_b": key_advantages(hist_b, vid_b, hist_a, vid_a),
            "needs_a": win_needs(hist_a, vid_a, hist_b, vid_b),
            "needs_b": win_needs(hist_b, vid_b, hist_a, vid_a),
            "reasons": reasons(name_a, name_b, hist_a, hist_b, vid_a, vid_b, st_a, st_b),
            "coach_a": coach_notes(hist_a, vid_a, hist_b, vid_b),
            "coach_b": coach_notes(hist_b, vid_b, hist_a, vid_a),
            "conf_a": video_confidence(vid_a), "conf_b": video_confidence(vid_b)}
