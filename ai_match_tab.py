"""Streamlit tab: AI Match Analysis (video analysis + AI Coach + save to PostgreSQL)."""
import os
import tempfile

import pandas as pd
import streamlit as st

import ai_coach
import ai_video_analysis as ava


def _match_options(read):
    df = read("""SELECT m.match_id, m.match_date, h.name AS home, a.name AS away
                 FROM matches m
                 JOIN teams h ON h.team_id = m.home_team_id
                 JOIN teams a ON a.team_id = m.away_team_id
                 ORDER BY m.match_date DESC, m.match_id DESC""")
    opts = {"No match (standalone video)": None}
    for r in df.itertuples():
        opts[f"#{r.match_id} · {r.match_date} · {r.home} vs {r.away}"] = int(r.match_id)
    return opts


def _save_analysis(get_connection, PH, match_id, video_name, res, tips, source):
    """Save everything in ONE transaction. Returns (analysis_id, error)."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(f"""INSERT INTO match_video_analyses
            (match_id, video_name, duration_seconds, players_detected, passes_detected, avg_speed_kmh,
             max_speed_kmh, total_distance_m, average_pass_length_m, longest_pass_m)
            VALUES ({", ".join([PH] * 10)}) RETURNING analysis_id""",
                    (match_id, video_name[:255], res["duration_seconds"], res["players_detected"],
                     res["passes_detected"], res["avg_speed_kmh"], res["max_speed_kmh"],
                     res["total_distance_m"], res["average_pass_length_m"], res["longest_pass_m"]))
        aid = cur.fetchone()[0]
        for p in res["players"]:
            cur.execute(f"""INSERT INTO video_player_metrics
                (analysis_id, track_id, avg_speed_kmh, max_speed_kmh, distance_m, frames_tracked)
                VALUES ({", ".join([PH] * 6)})""",
                        (aid, p["track_id"], p["avg_speed_kmh"], p["max_speed_kmh"],
                         p["distance_m"], p["frames_tracked"]))
        for t in tips:
            cur.execute(f"""INSERT INTO coach_recommendations (analysis_id, recommendation, source)
                            VALUES ({PH}, {PH}, {PH})""", (aid, t, source))
        conn.commit()
        return aid, None
    except Exception as e:
        conn.rollback()
        return None, str(e)
    finally:
        conn.close()


def _run_analysis(uploaded):
    """Save upload to a temp file, analyse, return (result, video_bytes). Temp files are removed."""
    tmp_in = tempfile.NamedTemporaryFile(suffix=".mp4", delete=False)
    tmp_out = tempfile.NamedTemporaryFile(suffix=".mp4", delete=False)
    tmp_in.write(uploaded.getvalue())
    tmp_in.close()
    tmp_out.close()
    bar = st.progress(0.0, text="Starting...")
    try:
        res = ava.analyze_video(tmp_in.name, tmp_out.name,
                                progress=lambda f, t: bar.progress(f, text=t))
        with open(tmp_out.name, "rb") as f:
            return res, f.read()
    finally:
        bar.empty()
        for p in (tmp_in.name, tmp_out.name):
            try:
                os.remove(p)
            except OSError:
                pass


def render(read, get_connection, PH, use_postgres=True):
    st.subheader("🤖 AI Match Analysis")
    st.caption("Upload a short football video (.mp4). YOLO detects and tracks players and the ball; "
               "AI Coach then gives simple recommendations.")

    if not ava.yolo_available():
        st.warning("Video analysis needs OpenCV, onnxruntime and the model file `models/yolov8n.onnx`. "
                   "Run `pip install onnxruntime` and restart the app. "
                   "The saved analyses below are still available.")

    try:
        options = _match_options(read)
    except Exception:
        options = {"No match (standalone video)": None}

    c1, c2 = st.columns([2, 3])
    uploaded = c1.file_uploader("Football video (.mp4)", type=["mp4"], key="ai_video")
    match_label = c2.selectbox("Link to a match (optional)", list(options), key="ai_match")
    c2.caption(f"Only the first {ava.MAX_SECONDS} s are analysed, every {ava.FRAME_STEP}nd frame, "
               f"frames are resized to max {ava.MAX_WIDTH}px. CPU is enough.")

    if st.button("Analyze video", type="primary", disabled=uploaded is None or not ava.yolo_available()):
        st.session_state.pop("ai_result", None)
        try:
            res, video_bytes = _run_analysis(uploaded)
            tips, source = ai_coach.get_recommendations(res)
            st.session_state["ai_result"] = {
                "res": res, "video": video_bytes, "tips": tips, "source": source,
                "name": uploaded.name, "match_id": options[match_label]}
        except ava.AnalysisError as e:
            st.error(str(e))
        except Exception as e:
            st.error(f"Could not analyse this video: {e}")

    data = st.session_state.get("ai_result")
    if data:
        res = data["res"]
        st.markdown("#### Processed video")
        st.video(data["video"])
        st.download_button("Download processed video", data["video"], "analyzed.mp4", "video/mp4")

        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric("Players detected", res["players_detected"])
        m2.metric("Passes detected", res["passes_detected"])
        m3.metric("Average estimated speed", f"{res['avg_speed_kmh']:.1f} km/h")
        m4.metric("Maximum estimated speed", f"{res['max_speed_kmh']:.1f} km/h")
        m5.metric("Estimated total distance", f"{res['total_distance_m']:.0f} m")
        st.caption("Estimated speed — Speed is an approximate visual estimate and is not GPS-level measurement.")

        if res["players"]:
            table = pd.DataFrame(res["players"]).rename(columns={
                "track_id": "Player ID", "avg_speed_kmh": "Avg speed (km/h)",
                "max_speed_kmh": "Max speed (km/h)", "distance_m": "Distance (m)",
                "frames_tracked": "Frames tracked"})[
                ["Player ID", "Avg speed (km/h)", "Max speed (km/h)", "Distance (m)", "Frames tracked"]]
            st.dataframe(table, use_container_width=True, hide_index=True)
        else:
            st.info("No players were tracked long enough. Try a clearer video.")

        st.markdown("#### Ball / Passing analysis")
        if res["ball_detected_ratio"] == 0:
            st.info("The ball was not detected in this video, so passes cannot be counted.")
        b1, b2, b3, b4 = st.columns(4)
        b1.metric("Passes", res["passes_detected"])
        b2.metric("Average pass length", f"{res['average_pass_length_m']:.1f} m")
        b3.metric("Longest pass", f"{res['longest_pass_m']:.1f} m")
        b4.metric("Ball visible", f"{res['ball_detected_ratio'] * 100:.0f}% of frames")
        if res["passes"]:
            st.dataframe(pd.DataFrame(res["passes"]).rename(columns={
                "from_id": "From player", "to_id": "To player", "time_s": "Time (s)",
                "length_m": "Length (m)"}), use_container_width=True, hide_index=True)

        st.markdown("#### 🧠 AI Coach")
        for t in data["tips"]:
            st.markdown(f"- {t}")
        st.caption("Source: OpenAI language model" if data["source"] == "openai"
                   else "Source: local rule-based coach (no API key needed)")

        if st.button("Save analysis to database"):
            if not use_postgres:
                st.error("Saving requires PostgreSQL (run 07_ai_match_analysis.sql first).")
            else:
                aid, err = _save_analysis(get_connection, PH, data["match_id"], data["name"], res,
                                          data["tips"], data["source"])
                if err:
                    st.error(f"Could not save. Did you run 07_ai_match_analysis.sql? Details: {err}")
                else:
                    st.success("Analysis saved successfully.")

    st.markdown("---")
    st.markdown("#### Previous analyses")
    try:
        prev = read("""SELECT a.analysis_id AS "ID",
                              COALESCE(h.name || ' vs ' || t.name, '—') AS "Match",
                              a.video_name AS "Video",
                              to_char(a.created_at, 'YYYY-MM-DD HH24:MI') AS "Date",
                              a.players_detected AS "Players", a.passes_detected AS "Passes",
                              a.avg_speed_kmh AS "Avg speed (km/h)"
                       FROM match_video_analyses a
                       LEFT JOIN matches m ON m.match_id = a.match_id
                       LEFT JOIN teams h ON h.team_id = m.home_team_id
                       LEFT JOIN teams t ON t.team_id = m.away_team_id
                       ORDER BY a.created_at DESC, a.analysis_id DESC LIMIT 10""")
        if prev.empty:
            st.caption("No saved analyses yet.")
        else:
            st.dataframe(prev, use_container_width=True, hide_index=True)
    except Exception:
        st.caption("Saved analyses are not available yet. Run `07_ai_match_analysis.sql` in PostgreSQL.")
