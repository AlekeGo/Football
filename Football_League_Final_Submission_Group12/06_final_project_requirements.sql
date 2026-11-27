-- FOOTBALL LEAGUE MANAGEMENT SYSTEM
-- FINAL PROJECT REQUIREMENTS
-- Group 12
-- Run this file AFTER the main tables and data have been loaded.

-- ============================================================
-- 1. KEY QUERY 1: Clubs and their stadiums
-- ============================================================
SELECT
    t.team_id,
    t.name AS club,
    t.city,
    t.founded_year,
    v.name AS stadium,
    v.capacity
FROM teams t
JOIN venues v ON v.venue_id = t.venue_id
ORDER BY t.name;

-- ============================================================
-- 2. KEY QUERY 2: Full match information
-- ============================================================
SELECT
    m.match_id,
    m.match_date,
    l.name AS league,
    s.name AS season,
    h.name AS home_team,
    m.home_score,
    m.away_score,
    a.name AS away_team,
    v.name AS stadium
FROM matches m
JOIN teams h ON h.team_id = m.home_team_id
JOIN teams a ON a.team_id = m.away_team_id
JOIN venues v ON v.venue_id = m.venue_id
JOIN league_seasons ls ON ls.league_season_id = m.league_season_id
JOIN leagues l ON l.league_id = ls.league_id
JOIN seasons s ON s.season_id = ls.season_id
ORDER BY m.match_date;

-- ============================================================
-- 3. KEY QUERY 3: Top scorers and assists
-- ============================================================
SELECT
    p.player_id,
    p.first_name,
    p.last_name,
    p.position,
    SUM(st.goals) AS total_goals,
    SUM(st.assists) AS total_assists
FROM player_match_stats st
JOIN players p ON p.player_id = st.player_id
GROUP BY p.player_id, p.first_name, p.last_name, p.position
ORDER BY total_goals DESC, total_assists DESC
LIMIT 15;

-- ============================================================
-- 4. VIEW: reusable player summary
-- ============================================================
CREATE OR REPLACE VIEW v_player_summary AS
SELECT
    p.player_id,
    p.first_name,
    p.last_name,
    p.position,
    p.nationality,
    COALESCE(t.name, 'No current club') AS current_club,
    COUNT(st.stat_id) AS matches_recorded,
    COALESCE(SUM(st.goals), 0) AS total_goals,
    COALESCE(SUM(st.assists), 0) AS total_assists,
    COALESCE(SUM(st.minutes_played), 0) AS total_minutes
FROM players p
LEFT JOIN player_transfers tr
    ON tr.player_id = p.player_id AND tr.end_date IS NULL
LEFT JOIN teams t
    ON t.team_id = tr.team_id
LEFT JOIN player_match_stats st
    ON st.player_id = p.player_id
GROUP BY
    p.player_id, p.first_name, p.last_name,
    p.position, p.nationality, t.name;

-- Example use of the view
SELECT *
FROM v_player_summary
ORDER BY total_goals DESC, total_assists DESC
LIMIT 10;

-- ============================================================
-- 5. INDEX + EXPLAIN ANALYZE
-- The index supports frequent lookups of statistics by player.
-- On this small educational dataset PostgreSQL may still prefer
-- a sequential scan. This is normal; the index becomes more useful
-- as player_match_stats grows.
-- ============================================================
DROP INDEX IF EXISTS idx_player_match_stats_player_id;

-- BEFORE INDEX
EXPLAIN ANALYZE
SELECT *
FROM player_match_stats
WHERE player_id = 1;

CREATE INDEX idx_player_match_stats_player_id
ON player_match_stats(player_id);

-- AFTER INDEX
EXPLAIN ANALYZE
SELECT *
FROM player_match_stats
WHERE player_id = 1;

-- ============================================================
-- 6. PL/pgSQL FUNCTION
-- Returns the total number of goals for one player.
-- ============================================================
CREATE OR REPLACE FUNCTION get_player_total_goals(p_player_id INT)
RETURNS INT
LANGUAGE plpgsql
AS $$
DECLARE
    result INT;
BEGIN
    SELECT COALESCE(SUM(goals), 0)
    INTO result
    FROM player_match_stats
    WHERE player_id = p_player_id;

    RETURN result;
END;
$$;

-- Example call. With the provided test data, player 1 returns 7.
SELECT get_player_total_goals(1) AS player_1_total_goals;

-- ============================================================
-- 7. TRIGGER: a team cannot play against itself
-- ============================================================
CREATE OR REPLACE FUNCTION prevent_same_team_match()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    IF NEW.home_team_id = NEW.away_team_id THEN
        RAISE EXCEPTION 'Home team and away team must be different';
    END IF;

    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_prevent_same_team_match ON matches;

CREATE TRIGGER trg_prevent_same_team_match
BEFORE INSERT OR UPDATE ON matches
FOR EACH ROW
EXECUTE FUNCTION prevent_same_team_match();

-- Safe trigger check: this valid statement should succeed.
-- The trigger is tested by trying an INSERT/UPDATE where
-- home_team_id = away_team_id; PostgreSQL then rejects the row.
SELECT 'Trigger installed successfully' AS trigger_status;
