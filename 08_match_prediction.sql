-- 08_match_prediction.sql
-- AI Match Prediction: one table with saved predictions. Safe to run many times.
-- Run:  psql -U postgres -d football_league -f 08_match_prediction.sql
-- (07_ai_match_analysis.sql should be run first: video analysis ids refer to match_video_analyses.)

CREATE TABLE IF NOT EXISTS match_predictions (
    prediction_id            SERIAL PRIMARY KEY,
    team_a_id                INT NOT NULL,
    team_b_id                INT NOT NULL,
    created_at               TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    team_a_probability       DECIMAL(5,2) NOT NULL,
    draw_probability         DECIMAL(5,2) NOT NULL,
    team_b_probability       DECIMAL(5,2) NOT NULL,
    team_a_predicted_goals   INT CHECK (team_a_predicted_goals >= 0),
    team_b_predicted_goals   INT CHECK (team_b_predicted_goals >= 0),
    team_a_strength          DECIMAL(6,4),
    team_b_strength          DECIMAL(6,4),
    team_a_video_analysis_id INT NULL,
    team_b_video_analysis_id INT NULL,
    reason_text              TEXT,
    CHECK (team_a_id <> team_b_id),
    FOREIGN KEY (team_a_id) REFERENCES teams(team_id),
    FOREIGN KEY (team_b_id) REFERENCES teams(team_id),
    FOREIGN KEY (team_a_video_analysis_id) REFERENCES match_video_analyses(analysis_id) ON DELETE SET NULL,
    FOREIGN KEY (team_b_video_analysis_id) REFERENCES match_video_analyses(analysis_id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_match_predictions_created ON match_predictions(created_at);
