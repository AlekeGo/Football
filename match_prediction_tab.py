"""Streamlit tab: AI Match Prediction (UI only; all calculations are in match_prediction.py)."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import ai_coach
import ai_match_tab
import ai_video_analysis as ava
import match_prediction as mp


def _analyse(uploaded, label):
    """Run the EXISTING video pipeline once per file (cached in session_state)."""
    key = (uploaded.name, uploaded.size)
    cache = st.session_state.setdefault("pred_video_cache", {})
    if key not in cache:
        st.write(f"Analysing {label} video...")
        cache[key], _ = ai_match_tab._run_analysis(uploaded)
    return cache[key]


def _history_table(r):
    ha, hb = r["hist_a"], r["hist_b"]
    rows = [("Matches played", "played", "{:d}"), ("Wins", "wins", "{:d}"), ("Draws", "draws", "{:d}"),
            ("Losses", "losses", "{:d}"), ("Goals scored", "goals_for", "{:d}"),
            ("Goals conceded", "goals_against", "{:d}"), ("Goal difference", "goal_diff", "{:+d}"),
            ("Avg goals scored", "avg_for", "{:.2f}"), ("Avg goals conceded", "avg_against", "{:.2f}"),
            ("Points per game", "ppg", "{:.2f}")]
    return pd.DataFrame([{"Statistic": t, r["name_a"]: f.format(ha[k]), r["name_b"]: f.format(hb[k])}
                         for t, k, f in rows])


def _video_table(r):
    va, vb = r["vid_a"], r["vid_b"]
    rows = [("Avg estimated speed (km/h)", "avg_speed", "{:.1f}"), ("Max estimated speed (km/h)", "max_speed", "{:.1f}"),
            ("Estimated total distance (m)", "distance", "{:.0f}"), ("Passes detected", "passes", "{:d}"),
            ("Average pass length (m)", "avg_pass_len", "{:.1f}"), ("Longest pass (m)", "longest_pass", "{:.1f}"),
            ("Tracking IDs detected", "players", "{:d}"), ("Ball visibility (confidence only)", "ball_visible", "{:.0%}")]

    def cell(v, k, f):
        return f.format(v[k]) if v else "—"
    out = [{"Metric": t, r["name_a"]: cell(va, k, f), r["name_b"]: cell(vb, k, f)} for t, k, f in rows]
    out.append({"Metric": "Video confidence", r["name_a"]: r["conf_a"] or "—", r["name_b"]: r["conf_b"] or "—"})
    return pd.DataFrame(out)


def _strength_chart(r):
    names = [r["name_a"], r["name_b"]]
    fig = go.Figure()
    fig.add_bar(name="History score", x=names, y=[r["st_a"]["history"], r["st_b"]["history"]], marker_color="#7a9cc6")
    fig.add_bar(name="Video score", x=names, y=[r["st_a"]["video"], r["st_b"]["video"]], marker_color="#f2a65a")
    fig.add_bar(name="Final strength", x=names, y=[r["st_a"]["final"], r["st_b"]["final"]], marker_color="#2f9e6e")
    fig.update_layout(barmode="group", yaxis=dict(range=[0, 1], title="score 0-1"), height=340,
                      margin=dict(l=10, r=10, t=20, b=10), legend=dict(orientation="h", y=-0.2))
    return fig


def _save(get_connection, PH, r, res_a, res_b):
    """Save the prediction (and the uploaded video analyses, so the foreign keys are real)."""
    ids = {}
    for side, res, vid_name in (("a", res_a, r.get("file_a")), ("b", res_b, r.get("file_b"))):
        ids[side] = None
        if res:
            tips = ai_coach.rule_based_recommendations(res)
            aid, err = ai_match_tab._save_analysis(get_connection, PH, None, vid_name or "prediction video",
                                                   res, tips, "rules")
            if err:
                return err
            ids[side] = aid
    pa, pdraw, pb = r["prob"]
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(f"""INSERT INTO match_predictions
            (team_a_id, team_b_id, team_a_probability, draw_probability, team_b_probability,
             team_a_predicted_goals, team_b_predicted_goals, team_a_strength, team_b_strength,
             team_a_video_analysis_id, team_b_video_analysis_id, reason_text)
            VALUES ({", ".join([PH] * 12)})""",
                    (r["team_a"], r["team_b"], pa, pdraw, pb, r["goals"][0], r["goals"][1],
                     round(r["st_a"]["final"], 4), round(r["st_b"]["final"], 4), ids["a"], ids["b"],
                     " | ".join(r["reasons"])))
        conn.commit()
        return None
    except Exception as e:
        conn.rollback()
        return str(e)
    finally:
        conn.close()


def render(read, get_connection, PH, teams, use_postgres=True):
    st.subheader("🔮 AI Match Prediction")
    st.caption("This is an educational estimate based on project statistics and video analysis. "
               "It is not a professional or betting prediction.")

    names = list(teams["name"])
    ids = dict(zip(teams["name"], teams["team_id"]))
    c1, mid, c2 = st.columns([10, 1, 10])
    name_a = c1.selectbox("Team A", names, index=0, key="pred_team_a")
    mid.markdown("<h3 style='text-align:center;margin-top:28px'>VS</h3>", unsafe_allow_html=True)
    name_b = c2.selectbox("Team B", names, index=min(1, len(names) - 1), key="pred_team_b")
    same = name_a == name_b
    if same:
        st.warning("Please choose two different teams.")

    if not same:
        with st.expander("Historical comparison (from PostgreSQL table `matches`)", expanded=True):
            ha = mp.get_team_history(read, PH, ids[name_a])
            hb = mp.get_team_history(read, PH, ids[name_b])
            st.dataframe(_history_table({"hist_a": ha, "hist_b": hb, "name_a": name_a, "name_b": name_b}),
                         use_container_width=True, hide_index=True)

    st.markdown("##### Optional: upload a video for each team (.mp4)")
    v1, v2 = st.columns(2)
    vid_a = v1.file_uploader("Team A video", type=["mp4"], key="pred_video_a")
    vid_b = v2.file_uploader("Team B video", type=["mp4"], key="pred_video_b")
    st.caption("Without video the prediction uses only historical statistics. "
               f"Each video is analysed by the existing AI Match Analysis (first {ava.MAX_SECONDS} s).")
    uploads_ok = ava.yolo_available() or (vid_a is None and vid_b is None)
    if not uploads_ok:
        st.warning("Video analysis needs onnxruntime and models/yolov8n.onnx. Prediction without video still works.")

    if st.button("Analyze & Predict", type="primary", disabled=same or not uploads_ok):
        st.session_state.pop("pred_saved", None)
        try:
            res_a = _analyse(vid_a, "Team A") if vid_a else None
            res_b = _analyse(vid_b, "Team B") if vid_b else None
            r = mp.predict(read, PH, int(ids[name_a]), int(ids[name_b]), name_a, name_b, res_a, res_b)
            r.update(file_a=vid_a.name if vid_a else None, file_b=vid_b.name if vid_b else None)
            st.session_state["pred_result"] = {"r": r, "res_a": res_a, "res_b": res_b}
        except ava.AnalysisError as e:
            st.error(str(e))
        except Exception as e:
            st.error(f"Could not make the prediction: {e}")

    data = st.session_state.get("pred_result")
    if data and not same:
        r = data["r"]
        if (r["name_a"], r["name_b"]) != (name_a, name_b):
            st.info("Teams changed - press **Analyze & Predict** to update the prediction.")
        else:
            _show(r, data, get_connection, PH, use_postgres)

    st.markdown("---")
    st.markdown("#### Previous predictions")
    try:
        prev = read("""SELECT to_char(p.created_at, 'YYYY-MM-DD HH24:MI') AS "Date",
                              a.name AS "Team A", b.name AS "Team B",
                              p.team_a_probability || '% / ' || p.draw_probability || '% / '
                                  || p.team_b_probability || '%' AS "Win A / Draw / Win B",
                              p.team_a_predicted_goals || ' : ' || p.team_b_predicted_goals AS "Predicted score"
                       FROM match_predictions p
                       JOIN teams a ON a.team_id = p.team_a_id
                       JOIN teams b ON b.team_id = p.team_b_id
                       ORDER BY p.created_at DESC, p.prediction_id DESC LIMIT 10""")
        if prev.empty:
            st.caption("No saved predictions yet.")
        else:
            st.dataframe(prev, use_container_width=True, hide_index=True)
    except Exception:
        st.caption("Saved predictions are not available yet. Run `08_match_prediction.sql` in PostgreSQL.")

    st.markdown("---")
    st.caption("ℹ️ Limits: the prediction is deterministic and educational (same input = same result). "
               "Video speed and passing metrics are approximate. Not intended for betting or professional scouting.")


def _video_effect(r):
    """History only vs History + Video: the SAME probability formula, used twice."""
    st.markdown("#### How video changed the prediction")
    ha, hd, hb = r["prob_history"]
    fa, fd, fb = r["prob"]
    c1, c2 = st.columns(2)
    with c1.container(border=True):
        st.caption("History only")
        st.markdown(f"**{r['name_a']} {ha}%** | Draw {hd}% | **{r['name_b']} {hb}%**")
    with c2.container(border=True):
        st.caption("History + video analysis")
        st.markdown(f"**{r['name_a']} {fa}%** | Draw {fd}% | **{r['name_b']} {fb}%**")
    change_a, change_b = fa - ha, fb - hb
    if max(abs(change_a), abs(change_b)) < 3:
        st.info("Video analysis did not significantly change the prediction.")
    else:
        name, pts = (r["name_a"], change_a) if change_a >= change_b else (r["name_b"], change_b)
        st.info(f"Video analysis increased {name}'s predicted win probability by {pts} percentage points.")


def _show(r, data, get_connection, PH, use_postgres):
    pa, pdraw, pb = r["prob"]
    ga, gb = r["goals"]
    st.markdown("---")
    n_videos = (r["vid_a"] is not None) + (r["vid_b"] is not None)

    # summary card
    is_draw = ga == gb
    if not is_draw:
        winner = "No clear favourite" if abs(pa - pb) < 5 else (r["name_a"] if pa > pb else r["name_b"])
    with st.container(border=True):
        s1, s2, s3 = st.columns([3, 3, 2])
        if is_draw:
            s1.caption("Predicted result")
            s1.subheader("Draw")
            fav, fp = (r["name_a"], pa) if pa >= pb else (r["name_b"], pb)
            s1.caption(f"Higher win probability: {fav} - {fp}%")
        else:
            s1.caption("🏆 Predicted winner")
            s1.subheader(winner)
        s2.caption("Predicted score")
        s2.subheader(f"{r['name_a']} {ga} : {gb} {r['name_b']}")
        s3.caption("Prediction confidence")
        s3.subheader(r["confidence"])
        st.markdown(f"**Main reason:** {r['main_reason']}")
        st.caption(f"Prediction confidence: {r['confidence']}. {r['confidence_why']} "
                   "This rates the quality of the input data, not statistical certainty.")

    m1, m2, m3 = st.columns(3)
    m1.metric(f"{r['name_a']} win", f"{pa}%")
    m2.metric("Draw", f"{pdraw}%")
    m3.metric(f"{r['name_b']} win", f"{pb}%")
    st.progress(pa / 100)

    if n_videos:
        _video_effect(r)

    st.caption({0: "Based on historical statistics only (100% history).",
                1: "History + video for one team (65% history / 35% video for that team; the other team uses history only).",
                2: "History + video for both teams (65% history / 35% video)."}[n_videos])

    st.markdown("#### Team strength comparison")
    s1, s2 = st.columns([3, 2])
    if n_videos:
        s1.plotly_chart(_strength_chart(r), use_container_width=True, config={"displayModeBar": False})
    else:
        fig = go.Figure(go.Bar(x=[r["name_a"], r["name_b"]], y=[r["st_a"]["final"], r["st_b"]["final"]],
                               marker_color=["#1f77b4", "#e4572e"]))
        fig.update_layout(yaxis=dict(range=[0, 1], title="history strength 0-1"), height=300,
                          margin=dict(l=10, r=10, t=20, b=10))
        s1.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
    s2.dataframe(pd.DataFrame({
        "": ["History score", "Video score", "Final strength"],
        r["name_a"]: [f"{r['st_a']['history']:.3f}", "—" if r["st_a"]["video"] is None else f"{r['st_a']['video']:.3f}",
                      f"{r['st_a']['final']:.3f}"],
        r["name_b"]: [f"{r['st_b']['history']:.3f}", "—" if r["st_b"]["video"] is None else f"{r['st_b']['video']:.3f}",
                      f"{r['st_b']['final']:.3f}"]}), use_container_width=True, hide_index=True)
    if n_videos:
        with st.expander("Video metrics used"):
            st.dataframe(_video_table(r), use_container_width=True, hide_index=True)
            st.caption("Ball visibility is not a strength value; it only shows how reliable the video numbers are.")

    st.markdown("#### Why this prediction?")
    for t in r["reasons"]:
        st.markdown(f"- {t}")

    st.markdown("#### 🧠 Coach view")
    k1, k2 = st.columns(2)
    for col, name, tips in ((k1, r["name_a"], r["coach_a"]), (k2, r["name_b"], r["coach_b"])):
        with col:
            st.markdown(f"**{name}**")
            for t in tips:
                st.markdown(f"- {t}")

    st.markdown("#### Key advantages")
    adv1, adv2 = st.columns(2)
    for col, name, adv, vid in ((adv1, r["name_a"], r["adv_a"], r["vid_a"]), (adv2, r["name_b"], r["adv_b"], r["vid_b"])):
        with col:
            st.markdown(f"**{name}**")
            for t in adv or ["No clear advantage in the compared data"]:
                st.markdown(f"{'✅' if adv else '➖'} {t}")
            if vid:
                st.caption(f"Video data quality: {r['conf_a'] if vid is r['vid_a'] else r['conf_b']}")
    if n_videos < 2:
        st.caption("Passing, speed and movement advantages need a video for both teams.")

    st.markdown("#### What each team needs to win")
    w1, w2 = st.columns(2)
    for col, name, tips in ((w1, r["name_a"], r["needs_a"]), (w2, r["name_b"], r["needs_b"])):
        with col:
            st.markdown(f"**{name}**")
            for t in tips:
                st.markdown(f"- {t}")

    st.caption("This is an educational prediction based on project statistics and approximate video analysis. "
               "It is not intended for betting or professional scouting.")

    if st.button("Save prediction to database"):
        if not use_postgres:
            st.error("Saving requires PostgreSQL (run 08_match_prediction.sql first).")
        else:
            err = _save(get_connection, PH, r, data["res_a"], data["res_b"])
            if err:
                st.error(f"Could not save. Did you run 08_match_prediction.sql? Details: {err}")
            else:
                st.success("Prediction saved successfully.")
