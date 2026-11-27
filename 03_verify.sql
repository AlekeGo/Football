-- WEEK 6: simple checks after loading data

-- 1) Count rows in every table
SELECT 'venues' AS table_name, COUNT(*) AS rows FROM venues
UNION ALL SELECT 'teams', COUNT(*) FROM teams
UNION ALL SELECT 'players', COUNT(*) FROM players
UNION ALL SELECT 'leagues', COUNT(*) FROM leagues
UNION ALL SELECT 'seasons', COUNT(*) FROM seasons
UNION ALL SELECT 'league_seasons', COUNT(*) FROM league_seasons
UNION ALL SELECT 'team_seasons', COUNT(*) FROM team_seasons
UNION ALL SELECT 'matches', COUNT(*) FROM matches
UNION ALL SELECT 'player_transfers', COUNT(*) FROM player_transfers
UNION ALL SELECT 'player_match_stats', COUNT(*) FROM player_match_stats;

-- 2) Show some teams
SELECT * FROM teams LIMIT 10;

-- 3) Show some players
SELECT * FROM players LIMIT 10;

-- 4) Show some matches
SELECT * FROM matches LIMIT 10;
