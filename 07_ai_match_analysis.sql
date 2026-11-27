-- 07_ai_match_analysis.sql
-- AI Match Analysis tables. Safe to run many times. Existing tables are not changed.
-- Run:  psql -U postgres -d football_league -f 07_ai_match_analysis.sql

CREATE TABLE IF NOT EXISTS match_video_analyses (
    analysis_id         SERIAL PRIMARY KEY,
    match_id            INT NULL,
    video_name          VARCHAR(255) NOT NULL,
    created_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    duration_seconds    NUMERIC(10,2) CHECK (duration_seconds >= 0),
    players_detected    INT CHECK (players_detected >= 0),
    passes_detected     INT CHECK (passes_detected >= 0),
    avg_speed_kmh       NUMERIC(6,2),
    max_speed_kmh       NUMERIC(6,2),
    total_distance_m    NUMERIC(10,2),
    average_pass_length_m NUMERIC(8,2),
    longest_pass_m      NUMERIC(8,2),
    FOREIGN KEY (match_id) REFERENCES matches(match_id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS video_player_metrics (
    metric_id       SERIAL PRIMARY KEY,
    analysis_id     INT NOT NULL,
    track_id        INT NOT NULL,
    avg_speed_kmh   NUMERIC(6,2),
    max_speed_kmh   NUMERIC(6,2),
    distance_m      NUMERIC(10,2),
    frames_tracked  INT,
    FOREIGN KEY (analysis_id) REFERENCES match_video_analyses(analysis_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS coach_recommendations (
    recommendation_id SERIAL PRIMARY KEY,
    analysis_id       INT NOT NULL,
    recommendation    TEXT NOT NULL,
    source            VARCHAR(20) DEFAULT 'rules',
    FOREIGN KEY (analysis_id) REFERENCES match_video_analyses(analysis_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_video_analyses_match ON match_video_analyses(match_id);
CREATE INDEX IF NOT EXISTS idx_video_metrics_analysis ON video_player_metrics(analysis_id);
CREATE INDEX IF NOT EXISTS idx_coach_rec_analysis ON coach_recommendations(analysis_id);
