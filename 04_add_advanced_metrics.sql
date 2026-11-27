CREATE TABLE IF NOT EXISTS player_advanced_metrics (
    player_id INT PRIMARY KEY,
    top_speed_kmh DECIMAL(5,2) CHECK (top_speed_kmh BETWEEN 15 AND 45),
    sprints_p90 DECIMAL(6,2) CHECK (sprints_p90 BETWEEN 0 AND 60),
    shot_accuracy_pct DECIMAL(5,2) CHECK (shot_accuracy_pct BETWEEN 0 AND 100),
    pass_accuracy_pct DECIMAL(5,2) CHECK (pass_accuracy_pct BETWEEN 0 AND 100),
    dribble_success_pct DECIMAL(5,2) CHECK (dribble_success_pct BETWEEN 0 AND 100),
    tackles_p90 DECIMAL(5,2) CHECK (tackles_p90 BETWEEN 0 AND 15),
    interceptions_p90 DECIMAL(5,2) CHECK (interceptions_p90 BETWEEN 0 AND 12),
    duel_win_pct DECIMAL(5,2) CHECK (duel_win_pct BETWEEN 0 AND 100),
    data_source VARCHAR(30) NOT NULL DEFAULT 'manual',
    FOREIGN KEY (player_id) REFERENCES players(player_id) ON DELETE CASCADE
);
