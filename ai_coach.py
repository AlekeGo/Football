"""AI Coach: short football recommendations from the video analysis result.

Mode 1 (optional): OpenAI API, only if the OPENAI_API_KEY environment variable exists.
Mode 2 (always works): local rule-based fallback.
The API key is never stored in code.
"""
import json
import os
import urllib.request


def rule_based_recommendations(s):
    """Simple, explainable rules. Returns 3-5 short sentences."""
    tips = []
    players = s.get("players", [])
    passes = s.get("passes", [])
    n_pass = s.get("passes_detected", 0)

    if n_pass == 0:
        if s.get("ball_detected_ratio", 0) < 0.3:
            tips.append("The ball was visible in only a small part of the video, so passing could not be "
                        "judged. A clearer camera angle would give a better analysis.")
        else:
            tips.append("No clear passes were detected. The team could create more short passing options "
                        "around the ball carrier.")
    else:
        avg_len, longest = s.get("average_pass_length_m", 0), s.get("longest_pass_m", 0)
        if avg_len < 8:
            tips.append("The team relied on short passes. A wider passing option could help progress "
                        "the ball faster.")
        elif avg_len > 18:
            tips.append("Passes were mostly long. Adding a few short passes could keep possession safer.")
        else:
            tips.append("Passing length was balanced between short and medium passes, which is a good "
                        "base for build-up play.")
        if longest >= 15:
            tips.append(f"The longest pass (about {longest:.0f} m) created a quick transition to "
                        "another area of the pitch.")

    if len(players) >= 2:
        low = min(players, key=lambda p: p["distance_m"])
        high = max(players, key=lambda p: p["distance_m"])
        if high["distance_m"] > 0 and low["distance_m"] < 0.5 * high["distance_m"]:
            tips.append(f"Player #{low['track_id']} covered less distance than the other tracked players "
                        "and could offer more movement off the ball.")
        fast = max(players, key=lambda p: p["max_speed_kmh"])
        if fast["max_speed_kmh"] >= 22:
            tips.append(f"Player #{fast['track_id']} reached the highest estimated speed "
                        f"(about {fast['max_speed_kmh']:.0f} km/h) and can be used in fast attacks.")

        fw = s.get("frame_width_m", 50) or 50
        if s.get("spread_x_m", 0) < 0.12 * fw:
            tips.append("Player movement was concentrated in one area. More width could improve spacing.")
        else:
            tips.append("Players used different areas of the pitch, which helps keep good spacing.")
    elif len(players) == 1:
        tips.append("Only one player was tracked reliably, so team spacing could not be analysed.")
    else:
        tips.append("No players were tracked reliably. Try a clearer or closer video.")

    if s.get("avg_speed_kmh", 0) and s["avg_speed_kmh"] < 4:
        tips.append("The overall tempo was low. Quicker movement into free space could raise the intensity.")

    # keep 3-5 tips
    fillers = ["Keep good distances between players so the ball carrier always has a passing option.",
               "Work on quick first touches to keep the attack moving."]
    for f in fillers:
        if len(tips) >= 3:
            break
        tips.append(f)
    return tips[:5]


def _openai_recommendations(s, api_key):
    """Ask OpenAI for 3-5 short tips. Raises on any problem (caller falls back)."""
    brief = {k: s[k] for k in ("duration_seconds", "players_detected", "passes_detected", "avg_speed_kmh",
                               "max_speed_kmh", "total_distance_m", "average_pass_length_m",
                               "longest_pass_m", "ball_travel_m", "ball_detected_ratio",
                               "spread_x_m", "spread_y_m") if k in s}
    brief["players"] = [{k: p[k] for k in ("track_id", "avg_speed_kmh", "max_speed_kmh", "distance_m",
                                           "mean_x_m", "mean_y_m")} for p in s.get("players", [])][:15]
    brief["passes"] = s.get("passes", [])[:15]
    body = {
        "model": os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
        "temperature": 0.4,
        "messages": [
            {"role": "system", "content": "You are a friendly football coach for a student project. "
             "Speeds and distances are rough visual estimates. Give 3 to 5 short, simple recommendations "
             "(one sentence each) based only on the data. Return a JSON array of strings, nothing else."},
            {"role": "user", "content": json.dumps(brief)},
        ],
    }
    req = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions", data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"})
    with urllib.request.urlopen(req, timeout=25) as resp:
        text = json.loads(resp.read().decode("utf-8"))["choices"][0]["message"]["content"].strip()
    if text.startswith("```"):
        text = text.strip("`")
        text = text[text.find("["):]
    tips = [str(t).strip() for t in json.loads(text) if str(t).strip()]
    if not 1 <= len(tips) <= 8:
        raise ValueError("unexpected answer")
    return tips[:5]


def get_recommendations(summary):
    """Returns (list_of_tips, source) where source is 'openai' or 'rules'."""
    key = os.environ.get("OPENAI_API_KEY")
    if key:
        try:
            return _openai_recommendations(summary, key), "openai"
        except Exception:
            pass  # no internet, bad key, bad answer -> local fallback
    return rule_based_recommendations(summary), "rules"
