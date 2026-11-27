CREATE TABLE venues (
    venue_id INT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    city VARCHAR(60) NOT NULL,
    capacity INT CHECK (capacity > 0)
);

CREATE TABLE teams (
    team_id INT PRIMARY KEY,
    venue_id INT NOT NULL,
    name VARCHAR(100) NOT NULL,
    city VARCHAR(60) NOT NULL,
    founded_year INT CHECK (founded_year >= 1800),
    FOREIGN KEY (venue_id) REFERENCES venues(venue_id)
);

CREATE TABLE players (
    player_id INT PRIMARY KEY,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    birth_date DATE NOT NULL,
    position VARCHAR(30) NOT NULL,
    nationality VARCHAR(50) NOT NULL
);

CREATE TABLE leagues (
    league_id INT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    country VARCHAR(50) NOT NULL
);

CREATE TABLE seasons (
    season_id INT PRIMARY KEY,
    year INT NOT NULL,
    name VARCHAR(50) NOT NULL
);

CREATE TABLE league_seasons (
    league_season_id INT PRIMARY KEY,
    league_id INT NOT NULL,
    season_id INT NOT NULL,
    tier INT NOT NULL,
    FOREIGN KEY (league_id) REFERENCES leagues(league_id),
    FOREIGN KEY (season_id) REFERENCES seasons(season_id)
);

CREATE TABLE team_seasons (
    team_season_id INT PRIMARY KEY,
    league_season_id INT NOT NULL,
    team_id INT NOT NULL,
    FOREIGN KEY (league_season_id) REFERENCES league_seasons(league_season_id),
    FOREIGN KEY (team_id) REFERENCES teams(team_id)
);

CREATE TABLE matches (
    match_id INT PRIMARY KEY,
    league_season_id INT NOT NULL,
    home_team_id INT NOT NULL,
    away_team_id INT NOT NULL,
    venue_id INT NOT NULL,
    match_date DATE NOT NULL,
    home_score INT CHECK (home_score >= 0),
    away_score INT CHECK (away_score >= 0),
    FOREIGN KEY (league_season_id) REFERENCES league_seasons(league_season_id),
    FOREIGN KEY (home_team_id) REFERENCES teams(team_id),
    FOREIGN KEY (away_team_id) REFERENCES teams(team_id),
    FOREIGN KEY (venue_id) REFERENCES venues(venue_id)
);

CREATE TABLE player_transfers (
    transfer_id INT PRIMARY KEY,
    player_id INT NOT NULL,
    team_id INT NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE,
    jersey_number INT CHECK (jersey_number BETWEEN 1 AND 99),
    FOREIGN KEY (player_id) REFERENCES players(player_id),
    FOREIGN KEY (team_id) REFERENCES teams(team_id)
);

CREATE TABLE player_match_stats (
    stat_id INT PRIMARY KEY,
    match_id INT NOT NULL,
    player_id INT NOT NULL,
    goals INT CHECK (goals >= 0),
    assists INT CHECK (assists >= 0),
    yellow_cards INT CHECK (yellow_cards >= 0),
    minutes_played INT CHECK (minutes_played BETWEEN 0 AND 120),
    FOREIGN KEY (match_id) REFERENCES matches(match_id),
    FOREIGN KEY (player_id) REFERENCES players(player_id)
);
