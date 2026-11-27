-- FOOTBALL LEAGUE MANAGEMENT SYSTEM
-- COMPLETE DATABASE SCRIPT - GROUP 12
-- Run on a new/empty PostgreSQL database.


-- ============================================================
-- 01 - Core tables
-- ============================================================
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


-- ============================================================
-- 02 - Base test data
-- ============================================================
INSERT INTO venues (venue_id, name, city, capacity) VALUES
    (1, 'Almaty Central Arena', 'Almaty', 13379),
    (2, 'Almaty Olympic Arena', 'Almaty', 14758),
    (3, 'Astana Central Arena', 'Astana', 16137),
    (4, 'Astana Olympic Arena', 'Astana', 17516),
    (5, 'Shymkent Central Arena', 'Shymkent', 18895),
    (6, 'Shymkent Olympic Arena', 'Shymkent', 20274),
    (7, 'Karaganda Central Arena', 'Karaganda', 21653),
    (8, 'Karaganda Olympic Arena', 'Karaganda', 23032),
    (9, 'Aktobe Central Arena', 'Aktobe', 24411),
    (10, 'Aktobe Olympic Arena', 'Aktobe', 25790),
    (11, 'Taraz Central Arena', 'Taraz', 27169),
    (12, 'Taraz Olympic Arena', 'Taraz', 28548),
    (13, 'Pavlodar Central Arena', 'Pavlodar', 29927),
    (14, 'Pavlodar Olympic Arena', 'Pavlodar', 31306),
    (15, 'Kostanay Central Arena', 'Kostanay', 32685),
    (16, 'Kostanay Olympic Arena', 'Kostanay', 34064),
    (17, 'Atyrau Central Arena', 'Atyrau', 35443),
    (18, 'Atyrau Olympic Arena', 'Atyrau', 36822),
    (19, 'Oral Central Arena', 'Oral', 38201),
    (20, 'Oral Olympic Arena', 'Oral', 39580),
    (21, 'Kyzylorda Central Arena', 'Kyzylorda', 12959),
    (22, 'Kyzylorda Olympic Arena', 'Kyzylorda', 14338),
    (23, 'Semey Central Arena', 'Semey', 15717),
    (24, 'Semey Olympic Arena', 'Semey', 17096),
    (25, 'Oskemen Central Arena', 'Oskemen', 18475),
    (26, 'Oskemen Olympic Arena', 'Oskemen', 19854),
    (27, 'Turkistan Central Arena', 'Turkistan', 21233),
    (28, 'Turkistan Olympic Arena', 'Turkistan', 22612),
    (29, 'Taldykorgan Central Arena', 'Taldykorgan', 23991),
    (30, 'Taldykorgan Olympic Arena', 'Taldykorgan', 25370),
    (31, 'Bishkek Central Arena', 'Bishkek', 26749),
    (32, 'Bishkek Olympic Arena', 'Bishkek', 28128),
    (33, 'Osh Central Arena', 'Osh', 29507),
    (34, 'Osh Olympic Arena', 'Osh', 30886),
    (35, 'Tashkent Central Arena', 'Tashkent', 32265),
    (36, 'Tashkent Olympic Arena', 'Tashkent', 33644),
    (37, 'Samarkand Central Arena', 'Samarkand', 35023),
    (38, 'Samarkand Olympic Arena', 'Samarkand', 36402),
    (39, 'Bukhara Central Arena', 'Bukhara', 37781),
    (40, 'Bukhara Olympic Arena', 'Bukhara', 39160),
    (41, 'Dushanbe Central Arena', 'Dushanbe', 12539),
    (42, 'Dushanbe Olympic Arena', 'Dushanbe', 13918),
    (43, 'Khujand Central Arena', 'Khujand', 15297),
    (44, 'Khujand Olympic Arena', 'Khujand', 16676),
    (45, 'Ashgabat Central Arena', 'Ashgabat', 18055),
    (46, 'Ashgabat Olympic Arena', 'Ashgabat', 19434),
    (47, 'Baku Central Arena', 'Baku', 20813),
    (48, 'Baku Olympic Arena', 'Baku', 22192),
    (49, 'Tbilisi Central Arena', 'Tbilisi', 23571),
    (50, 'Tbilisi Olympic Arena', 'Tbilisi', 24950);

INSERT INTO teams (team_id, venue_id, name, city, founded_year) VALUES
    (1, 1, 'Almaty United', 'Almaty', 1957),
    (2, 2, 'Almaty City', 'Almaty', 1964),
    (3, 3, 'Astana United', 'Astana', 1971),
    (4, 4, 'Astana City', 'Astana', 1978),
    (5, 5, 'Shymkent United', 'Shymkent', 1985),
    (6, 6, 'Shymkent City', 'Shymkent', 1992),
    (7, 7, 'Karaganda United', 'Karaganda', 1999),
    (8, 8, 'Karaganda City', 'Karaganda', 2006),
    (9, 9, 'Aktobe United', 'Aktobe', 2013),
    (10, 10, 'Aktobe City', 'Aktobe', 1950),
    (11, 11, 'Taraz United', 'Taraz', 1957),
    (12, 12, 'Taraz City', 'Taraz', 1964),
    (13, 13, 'Pavlodar United', 'Pavlodar', 1971),
    (14, 14, 'Pavlodar City', 'Pavlodar', 1978),
    (15, 15, 'Kostanay United', 'Kostanay', 1985),
    (16, 16, 'Kostanay City', 'Kostanay', 1992),
    (17, 17, 'Atyrau United', 'Atyrau', 1999),
    (18, 18, 'Atyrau City', 'Atyrau', 2006),
    (19, 19, 'Oral United', 'Oral', 2013),
    (20, 20, 'Oral City', 'Oral', 1950),
    (21, 21, 'Kyzylorda United', 'Kyzylorda', 1957),
    (22, 22, 'Kyzylorda City', 'Kyzylorda', 1964),
    (23, 23, 'Semey United', 'Semey', 1971),
    (24, 24, 'Semey City', 'Semey', 1978),
    (25, 25, 'Oskemen United', 'Oskemen', 1985),
    (26, 26, 'Oskemen City', 'Oskemen', 1992),
    (27, 27, 'Turkistan United', 'Turkistan', 1999),
    (28, 28, 'Turkistan City', 'Turkistan', 2006),
    (29, 29, 'Taldykorgan United', 'Taldykorgan', 2013),
    (30, 30, 'Taldykorgan City', 'Taldykorgan', 1950),
    (31, 31, 'Bishkek United', 'Bishkek', 1957),
    (32, 32, 'Bishkek City', 'Bishkek', 1964),
    (33, 33, 'Osh United', 'Osh', 1971),
    (34, 34, 'Osh City', 'Osh', 1978),
    (35, 35, 'Tashkent United', 'Tashkent', 1985),
    (36, 36, 'Tashkent City', 'Tashkent', 1992),
    (37, 37, 'Samarkand United', 'Samarkand', 1999),
    (38, 38, 'Samarkand City', 'Samarkand', 2006),
    (39, 39, 'Bukhara United', 'Bukhara', 2013),
    (40, 40, 'Bukhara City', 'Bukhara', 1950),
    (41, 41, 'Dushanbe United', 'Dushanbe', 1957),
    (42, 42, 'Dushanbe City', 'Dushanbe', 1964),
    (43, 43, 'Khujand United', 'Khujand', 1971),
    (44, 44, 'Khujand City', 'Khujand', 1978),
    (45, 45, 'Ashgabat United', 'Ashgabat', 1985),
    (46, 46, 'Ashgabat City', 'Ashgabat', 1992),
    (47, 47, 'Baku United', 'Baku', 1999),
    (48, 48, 'Baku City', 'Baku', 2006),
    (49, 49, 'Tbilisi United', 'Tbilisi', 2013),
    (50, 50, 'Tbilisi City', 'Tbilisi', 1950);

INSERT INTO players (player_id, first_name, last_name, birth_date, position, nationality) VALUES
    (1, 'Ayan', 'Akhmetov', '1998-08-12', 'Goalkeeper', 'Kazakhstan'),
    (2, 'Daniyar', 'Bekov', '2003-03-23', 'Defender', 'Kyrgyzstan'),
    (3, 'Arman', 'Tulegenov', '1997-10-07', 'Midfielder', 'Uzbekistan'),
    (4, 'Nursultan', 'Serikov', '2002-05-18', 'Forward', 'Tajikistan'),
    (5, 'Ali', 'Yusupov', '1996-12-02', 'Goalkeeper', 'Turkmenistan'),
    (6, 'Timur', 'Rakhimov', '2001-07-13', 'Defender', 'Azerbaijan'),
    (7, 'Miras', 'Aliev', '1995-02-24', 'Midfielder', 'Georgia'),
    (8, 'Dias', 'Sadykov', '2000-09-08', 'Forward', 'Kazakhstan'),
    (9, 'Eldar', 'Isayev', '1994-04-19', 'Goalkeeper', 'Kyrgyzstan'),
    (10, 'Ruslan', 'Omarov', '1999-11-03', 'Defender', 'Uzbekistan'),
    (11, 'Bekzat', 'Kassenov', '1993-06-14', 'Midfielder', 'Tajikistan'),
    (12, 'Adil', 'Ibragimov', '1998-01-25', 'Forward', 'Turkmenistan'),
    (13, 'Sanzhar', 'Tursunov', '2003-08-09', 'Goalkeeper', 'Azerbaijan'),
    (14, 'Ilyas', 'Nazarov', '1997-03-20', 'Defender', 'Georgia'),
    (15, 'Askar', 'Nurgaliyev', '2002-10-04', 'Midfielder', 'Kazakhstan'),
    (16, 'Maksat', 'Karimov', '1996-05-15', 'Forward', 'Kyrgyzstan'),
    (17, 'Rinat', 'Zhaksybek', '2001-12-26', 'Goalkeeper', 'Uzbekistan'),
    (18, 'Azamat', 'Abdullaev', '1995-07-10', 'Defender', 'Tajikistan'),
    (19, 'Ernar', 'Smagulov', '2000-02-21', 'Midfielder', 'Turkmenistan'),
    (20, 'Sultan', 'Kadirov', '1994-09-05', 'Forward', 'Azerbaijan'),
    (21, 'Ayan', 'Akhmetov', '1999-04-16', 'Goalkeeper', 'Georgia'),
    (22, 'Daniyar', 'Bekov', '1993-11-27', 'Defender', 'Kazakhstan'),
    (23, 'Arman', 'Tulegenov', '1998-06-11', 'Midfielder', 'Kyrgyzstan'),
    (24, 'Nursultan', 'Serikov', '2003-01-22', 'Forward', 'Uzbekistan'),
    (25, 'Ali', 'Yusupov', '1997-08-06', 'Goalkeeper', 'Tajikistan'),
    (26, 'Timur', 'Rakhimov', '2002-03-17', 'Defender', 'Turkmenistan'),
    (27, 'Miras', 'Aliev', '1996-10-01', 'Midfielder', 'Azerbaijan'),
    (28, 'Dias', 'Sadykov', '2001-05-12', 'Forward', 'Georgia'),
    (29, 'Eldar', 'Isayev', '1995-12-23', 'Goalkeeper', 'Kazakhstan'),
    (30, 'Ruslan', 'Omarov', '2000-07-07', 'Defender', 'Kyrgyzstan'),
    (31, 'Bekzat', 'Kassenov', '1994-02-18', 'Midfielder', 'Uzbekistan'),
    (32, 'Adil', 'Ibragimov', '1999-09-02', 'Forward', 'Tajikistan'),
    (33, 'Sanzhar', 'Tursunov', '1993-04-13', 'Goalkeeper', 'Turkmenistan'),
    (34, 'Ilyas', 'Nazarov', '1998-11-24', 'Defender', 'Azerbaijan'),
    (35, 'Askar', 'Nurgaliyev', '2003-06-08', 'Midfielder', 'Georgia'),
    (36, 'Maksat', 'Karimov', '1997-01-19', 'Forward', 'Kazakhstan'),
    (37, 'Rinat', 'Zhaksybek', '2002-08-03', 'Goalkeeper', 'Kyrgyzstan'),
    (38, 'Azamat', 'Abdullaev', '1996-03-14', 'Defender', 'Uzbekistan'),
    (39, 'Ernar', 'Smagulov', '2001-10-25', 'Midfielder', 'Tajikistan'),
    (40, 'Sultan', 'Kadirov', '1995-05-09', 'Forward', 'Turkmenistan'),
    (41, 'Ayan', 'Akhmetov', '2000-12-20', 'Goalkeeper', 'Azerbaijan'),
    (42, 'Daniyar', 'Bekov', '1994-07-04', 'Defender', 'Georgia'),
    (43, 'Arman', 'Tulegenov', '1999-02-15', 'Midfielder', 'Kazakhstan'),
    (44, 'Nursultan', 'Serikov', '1993-09-26', 'Forward', 'Kyrgyzstan'),
    (45, 'Ali', 'Yusupov', '1998-04-10', 'Goalkeeper', 'Uzbekistan'),
    (46, 'Timur', 'Rakhimov', '2003-11-21', 'Defender', 'Tajikistan'),
    (47, 'Miras', 'Aliev', '1997-06-05', 'Midfielder', 'Turkmenistan'),
    (48, 'Dias', 'Sadykov', '2002-01-16', 'Forward', 'Azerbaijan'),
    (49, 'Eldar', 'Isayev', '1996-08-27', 'Goalkeeper', 'Georgia'),
    (50, 'Ruslan', 'Omarov', '2001-03-11', 'Defender', 'Kazakhstan'),
    (51, 'Bekzat', 'Kassenov', '1995-10-22', 'Midfielder', 'Kyrgyzstan'),
    (52, 'Adil', 'Ibragimov', '2000-05-06', 'Forward', 'Uzbekistan'),
    (53, 'Sanzhar', 'Tursunov', '1994-12-17', 'Goalkeeper', 'Tajikistan'),
    (54, 'Ilyas', 'Nazarov', '1999-07-01', 'Defender', 'Turkmenistan'),
    (55, 'Askar', 'Nurgaliyev', '1993-02-12', 'Midfielder', 'Azerbaijan'),
    (56, 'Maksat', 'Karimov', '1998-09-23', 'Forward', 'Georgia'),
    (57, 'Rinat', 'Zhaksybek', '2003-04-07', 'Goalkeeper', 'Kazakhstan'),
    (58, 'Azamat', 'Abdullaev', '1997-11-18', 'Defender', 'Kyrgyzstan'),
    (59, 'Ernar', 'Smagulov', '2002-06-02', 'Midfielder', 'Uzbekistan'),
    (60, 'Sultan', 'Kadirov', '1996-01-13', 'Forward', 'Tajikistan'),
    (61, 'Ayan', 'Akhmetov', '2001-08-24', 'Goalkeeper', 'Turkmenistan'),
    (62, 'Daniyar', 'Bekov', '1995-03-08', 'Defender', 'Azerbaijan'),
    (63, 'Arman', 'Tulegenov', '2000-10-19', 'Midfielder', 'Georgia'),
    (64, 'Nursultan', 'Serikov', '1994-05-03', 'Forward', 'Kazakhstan'),
    (65, 'Ali', 'Yusupov', '1999-12-14', 'Goalkeeper', 'Kyrgyzstan'),
    (66, 'Timur', 'Rakhimov', '1993-07-25', 'Defender', 'Uzbekistan'),
    (67, 'Miras', 'Aliev', '1998-02-09', 'Midfielder', 'Tajikistan'),
    (68, 'Dias', 'Sadykov', '2003-09-20', 'Forward', 'Turkmenistan'),
    (69, 'Eldar', 'Isayev', '1997-04-04', 'Goalkeeper', 'Azerbaijan'),
    (70, 'Ruslan', 'Omarov', '2002-11-15', 'Defender', 'Georgia'),
    (71, 'Bekzat', 'Kassenov', '1996-06-26', 'Midfielder', 'Kazakhstan'),
    (72, 'Adil', 'Ibragimov', '2001-01-10', 'Forward', 'Kyrgyzstan'),
    (73, 'Sanzhar', 'Tursunov', '1995-08-21', 'Goalkeeper', 'Uzbekistan'),
    (74, 'Ilyas', 'Nazarov', '2000-03-05', 'Defender', 'Tajikistan'),
    (75, 'Askar', 'Nurgaliyev', '1994-10-16', 'Midfielder', 'Turkmenistan'),
    (76, 'Maksat', 'Karimov', '1999-05-27', 'Forward', 'Azerbaijan'),
    (77, 'Rinat', 'Zhaksybek', '1993-12-11', 'Goalkeeper', 'Georgia'),
    (78, 'Azamat', 'Abdullaev', '1998-07-22', 'Defender', 'Kazakhstan'),
    (79, 'Ernar', 'Smagulov', '2003-02-06', 'Midfielder', 'Kyrgyzstan'),
    (80, 'Sultan', 'Kadirov', '1997-09-17', 'Forward', 'Uzbekistan'),
    (81, 'Ayan', 'Akhmetov', '2002-04-01', 'Goalkeeper', 'Tajikistan'),
    (82, 'Daniyar', 'Bekov', '1996-11-12', 'Defender', 'Turkmenistan'),
    (83, 'Arman', 'Tulegenov', '2001-06-23', 'Midfielder', 'Azerbaijan'),
    (84, 'Nursultan', 'Serikov', '1995-01-07', 'Forward', 'Georgia'),
    (85, 'Ali', 'Yusupov', '2000-08-18', 'Goalkeeper', 'Kazakhstan'),
    (86, 'Timur', 'Rakhimov', '1994-03-02', 'Defender', 'Kyrgyzstan'),
    (87, 'Miras', 'Aliev', '1999-10-13', 'Midfielder', 'Uzbekistan'),
    (88, 'Dias', 'Sadykov', '1993-05-24', 'Forward', 'Tajikistan'),
    (89, 'Eldar', 'Isayev', '1998-12-08', 'Goalkeeper', 'Turkmenistan'),
    (90, 'Ruslan', 'Omarov', '2003-07-19', 'Defender', 'Azerbaijan'),
    (91, 'Bekzat', 'Kassenov', '1997-02-03', 'Midfielder', 'Georgia'),
    (92, 'Adil', 'Ibragimov', '2002-09-14', 'Forward', 'Kazakhstan'),
    (93, 'Sanzhar', 'Tursunov', '1996-04-25', 'Goalkeeper', 'Kyrgyzstan'),
    (94, 'Ilyas', 'Nazarov', '2001-11-09', 'Defender', 'Uzbekistan'),
    (95, 'Askar', 'Nurgaliyev', '1995-06-20', 'Midfielder', 'Tajikistan'),
    (96, 'Maksat', 'Karimov', '2000-01-04', 'Forward', 'Turkmenistan'),
    (97, 'Rinat', 'Zhaksybek', '1994-08-15', 'Goalkeeper', 'Azerbaijan'),
    (98, 'Azamat', 'Abdullaev', '1999-03-26', 'Defender', 'Georgia'),
    (99, 'Ernar', 'Smagulov', '1993-10-10', 'Midfielder', 'Kazakhstan'),
    (100, 'Sultan', 'Kadirov', '1998-05-21', 'Forward', 'Kyrgyzstan');

INSERT INTO leagues (league_id, name, country) VALUES
    (1, 'Kazakhstan Premier League', 'Kazakhstan'),
    (2, 'Central Asia League', 'International'),
    (3, 'Silk Road League', 'International'),
    (4, 'Caspian League', 'International'),
    (5, 'Regional Champions League', 'International');

INSERT INTO seasons (season_id, year, name) VALUES
    (1, 2022, '2022 Season'),
    (2, 2023, '2023 Season'),
    (3, 2024, '2024 Season'),
    (4, 2025, '2025 Season'),
    (5, 2026, '2026 Season');

INSERT INTO league_seasons (league_season_id, league_id, season_id, tier) VALUES
    (1, 1, 1, 1),
    (2, 2, 1, 2),
    (3, 3, 2, 1),
    (4, 4, 2, 2),
    (5, 5, 3, 1),
    (6, 1, 3, 2),
    (7, 2, 4, 1),
    (8, 3, 4, 2),
    (9, 4, 5, 1),
    (10, 5, 5, 2);

INSERT INTO team_seasons (team_season_id, league_season_id, team_id) VALUES
    (1, 1, 1),
    (2, 1, 2),
    (3, 1, 3),
    (4, 1, 4),
    (5, 1, 5),
    (6, 1, 6),
    (7, 1, 7),
    (8, 1, 8),
    (9, 1, 9),
    (10, 1, 10),
    (11, 2, 11),
    (12, 2, 12),
    (13, 2, 13),
    (14, 2, 14),
    (15, 2, 15),
    (16, 2, 16),
    (17, 2, 17),
    (18, 2, 18),
    (19, 2, 19),
    (20, 2, 20),
    (21, 3, 21),
    (22, 3, 22),
    (23, 3, 23),
    (24, 3, 24),
    (25, 3, 25),
    (26, 3, 26),
    (27, 3, 27),
    (28, 3, 28),
    (29, 3, 29),
    (30, 3, 30),
    (31, 4, 31),
    (32, 4, 32),
    (33, 4, 33),
    (34, 4, 34),
    (35, 4, 35),
    (36, 4, 36),
    (37, 4, 37),
    (38, 4, 38),
    (39, 4, 39),
    (40, 4, 40),
    (41, 5, 41),
    (42, 5, 42),
    (43, 5, 43),
    (44, 5, 44),
    (45, 5, 45),
    (46, 5, 46),
    (47, 5, 47),
    (48, 5, 48),
    (49, 5, 49),
    (50, 5, 50);

INSERT INTO matches (match_id, league_season_id, home_team_id, away_team_id, venue_id, match_date, home_score, away_score) VALUES
    (1, 1, 1, 2, 1, '2026-08-01', 1, 1),
    (2, 1, 2, 5, 2, '2026-08-03', 2, 3),
    (3, 1, 3, 8, 3, '2026-08-05', 3, 1),
    (4, 1, 4, 1, 4, '2026-08-07', 0, 3),
    (5, 1, 5, 4, 5, '2026-08-09', 1, 1),
    (6, 1, 6, 7, 6, '2026-08-11', 2, 3),
    (7, 1, 7, 10, 7, '2026-08-13', 3, 1),
    (8, 1, 8, 3, 8, '2026-08-15', 0, 3),
    (9, 1, 9, 6, 9, '2026-08-17', 1, 1),
    (10, 1, 10, 9, 10, '2026-08-19', 2, 3),
    (11, 1, 1, 2, 1, '2026-08-21', 3, 1),
    (12, 1, 2, 5, 2, '2026-08-23', 0, 3),
    (13, 2, 11, 12, 11, '2026-08-21', 2, 2),
    (14, 2, 12, 15, 12, '2026-08-23', 3, 0),
    (15, 2, 13, 18, 13, '2026-08-25', 0, 2),
    (16, 2, 14, 11, 14, '2026-08-27', 1, 0),
    (17, 2, 15, 14, 15, '2026-08-29', 2, 2),
    (18, 2, 16, 17, 16, '2026-08-31', 3, 0),
    (19, 2, 17, 20, 17, '2026-09-02', 0, 2),
    (20, 2, 18, 13, 18, '2026-09-04', 1, 0),
    (21, 2, 19, 16, 19, '2026-09-06', 2, 2),
    (22, 2, 20, 19, 20, '2026-09-08', 3, 0),
    (23, 2, 11, 12, 11, '2026-09-10', 0, 2),
    (24, 2, 12, 15, 12, '2026-09-12', 1, 0),
    (25, 3, 21, 22, 21, '2026-09-10', 3, 3),
    (26, 3, 22, 25, 22, '2026-09-12', 0, 1),
    (27, 3, 23, 28, 23, '2026-09-14', 1, 3),
    (28, 3, 24, 21, 24, '2026-09-16', 2, 1),
    (29, 3, 25, 24, 25, '2026-09-18', 3, 3),
    (30, 3, 26, 27, 26, '2026-09-20', 0, 1),
    (31, 3, 27, 30, 27, '2026-09-22', 1, 3),
    (32, 3, 28, 23, 28, '2026-09-24', 2, 1),
    (33, 3, 29, 26, 29, '2026-09-26', 3, 3),
    (34, 3, 30, 29, 30, '2026-09-28', 0, 1),
    (35, 3, 21, 22, 21, '2026-09-30', 1, 3),
    (36, 3, 22, 25, 22, '2026-10-02', 2, 1),
    (37, 4, 31, 32, 31, '2026-09-30', 0, 0),
    (38, 4, 32, 35, 32, '2026-10-02', 1, 2),
    (39, 4, 33, 38, 33, '2026-10-04', 2, 0),
    (40, 4, 34, 31, 34, '2026-10-06', 3, 2),
    (41, 4, 35, 34, 35, '2026-10-08', 0, 0),
    (42, 4, 36, 37, 36, '2026-10-10', 1, 2),
    (43, 4, 37, 40, 37, '2026-10-12', 2, 0),
    (44, 4, 38, 33, 38, '2026-10-14', 3, 2),
    (45, 4, 39, 36, 39, '2026-10-16', 0, 0),
    (46, 4, 40, 39, 40, '2026-10-18', 1, 2),
    (47, 4, 31, 32, 31, '2026-10-20', 2, 0),
    (48, 4, 32, 35, 32, '2026-10-22', 3, 2),
    (49, 5, 41, 42, 41, '2026-10-20', 1, 1),
    (50, 5, 42, 45, 42, '2026-10-22', 2, 3),
    (51, 5, 43, 48, 43, '2026-10-24', 3, 1),
    (52, 5, 44, 41, 44, '2026-10-26', 0, 3),
    (53, 5, 45, 44, 45, '2026-10-28', 1, 1),
    (54, 5, 46, 47, 46, '2026-10-30', 2, 3),
    (55, 5, 47, 50, 47, '2026-11-01', 3, 1),
    (56, 5, 48, 43, 48, '2026-11-03', 0, 3),
    (57, 5, 49, 46, 49, '2026-11-05', 1, 1),
    (58, 5, 50, 49, 50, '2026-11-07', 2, 3),
    (59, 5, 41, 42, 41, '2026-11-09', 3, 1),
    (60, 5, 42, 45, 42, '2026-11-11', 0, 3);

INSERT INTO player_transfers (transfer_id, player_id, team_id, start_date, end_date, jersey_number) VALUES
    (1, 1, 1, '2024-07-01', NULL, 8),
    (2, 2, 1, '2024-07-01', NULL, 15),
    (3, 3, 2, '2025-07-01', NULL, 22),
    (4, 4, 2, '2024-07-01', NULL, 29),
    (5, 5, 3, '2024-07-01', NULL, 36),
    (6, 6, 3, '2025-07-01', NULL, 43),
    (7, 7, 4, '2024-07-01', NULL, 50),
    (8, 8, 4, '2024-07-01', NULL, 57),
    (9, 9, 5, '2025-07-01', NULL, 64),
    (10, 10, 5, '2024-07-01', NULL, 71),
    (11, 11, 6, '2024-07-01', NULL, 78),
    (12, 12, 6, '2025-07-01', NULL, 85),
    (13, 13, 7, '2024-07-01', NULL, 92),
    (14, 14, 7, '2024-07-01', NULL, 1),
    (15, 15, 8, '2025-07-01', NULL, 8),
    (16, 16, 8, '2024-07-01', NULL, 15),
    (17, 17, 9, '2024-07-01', NULL, 22),
    (18, 18, 9, '2025-07-01', NULL, 29),
    (19, 19, 10, '2024-07-01', NULL, 36),
    (20, 20, 10, '2024-07-01', NULL, 43),
    (21, 21, 11, '2025-07-01', NULL, 50),
    (22, 22, 11, '2024-07-01', NULL, 57),
    (23, 23, 12, '2024-07-01', NULL, 64),
    (24, 24, 12, '2025-07-01', NULL, 71),
    (25, 25, 13, '2024-07-01', NULL, 78),
    (26, 26, 13, '2024-07-01', NULL, 85),
    (27, 27, 14, '2025-07-01', NULL, 92),
    (28, 28, 14, '2024-07-01', NULL, 1),
    (29, 29, 15, '2024-07-01', NULL, 8),
    (30, 30, 15, '2025-07-01', NULL, 15),
    (31, 31, 16, '2024-07-01', NULL, 22),
    (32, 32, 16, '2024-07-01', NULL, 29),
    (33, 33, 17, '2025-07-01', NULL, 36),
    (34, 34, 17, '2024-07-01', NULL, 43),
    (35, 35, 18, '2024-07-01', NULL, 50),
    (36, 36, 18, '2025-07-01', NULL, 57),
    (37, 37, 19, '2024-07-01', NULL, 64),
    (38, 38, 19, '2024-07-01', NULL, 71),
    (39, 39, 20, '2025-07-01', NULL, 78),
    (40, 40, 20, '2024-07-01', NULL, 85),
    (41, 41, 21, '2024-07-01', NULL, 92),
    (42, 42, 21, '2025-07-01', NULL, 1),
    (43, 43, 22, '2024-07-01', NULL, 8),
    (44, 44, 22, '2024-07-01', NULL, 15),
    (45, 45, 23, '2025-07-01', NULL, 22),
    (46, 46, 23, '2024-07-01', NULL, 29),
    (47, 47, 24, '2024-07-01', NULL, 36),
    (48, 48, 24, '2025-07-01', NULL, 43),
    (49, 49, 25, '2024-07-01', NULL, 50),
    (50, 50, 25, '2024-07-01', NULL, 57),
    (51, 51, 26, '2025-07-01', NULL, 64),
    (52, 52, 26, '2024-07-01', NULL, 71),
    (53, 53, 27, '2024-07-01', NULL, 78),
    (54, 54, 27, '2025-07-01', NULL, 85),
    (55, 55, 28, '2024-07-01', NULL, 92),
    (56, 56, 28, '2024-07-01', NULL, 1),
    (57, 57, 29, '2025-07-01', NULL, 8),
    (58, 58, 29, '2024-07-01', NULL, 15),
    (59, 59, 30, '2024-07-01', NULL, 22),
    (60, 60, 30, '2025-07-01', NULL, 29),
    (61, 61, 31, '2024-07-01', NULL, 36),
    (62, 62, 31, '2024-07-01', NULL, 43),
    (63, 63, 32, '2025-07-01', NULL, 50),
    (64, 64, 32, '2024-07-01', NULL, 57),
    (65, 65, 33, '2024-07-01', NULL, 64),
    (66, 66, 33, '2025-07-01', NULL, 71),
    (67, 67, 34, '2024-07-01', NULL, 78),
    (68, 68, 34, '2024-07-01', NULL, 85),
    (69, 69, 35, '2025-07-01', NULL, 92),
    (70, 70, 35, '2024-07-01', NULL, 1),
    (71, 71, 36, '2024-07-01', NULL, 8),
    (72, 72, 36, '2025-07-01', NULL, 15),
    (73, 73, 37, '2024-07-01', NULL, 22),
    (74, 74, 37, '2024-07-01', NULL, 29),
    (75, 75, 38, '2025-07-01', NULL, 36),
    (76, 76, 38, '2024-07-01', NULL, 43),
    (77, 77, 39, '2024-07-01', NULL, 50),
    (78, 78, 39, '2025-07-01', NULL, 57),
    (79, 79, 40, '2024-07-01', NULL, 64),
    (80, 80, 40, '2024-07-01', NULL, 71),
    (81, 81, 41, '2025-07-01', NULL, 78),
    (82, 82, 41, '2024-07-01', NULL, 85),
    (83, 83, 42, '2024-07-01', NULL, 92),
    (84, 84, 42, '2025-07-01', NULL, 1),
    (85, 85, 43, '2024-07-01', NULL, 8),
    (86, 86, 43, '2024-07-01', NULL, 15),
    (87, 87, 44, '2025-07-01', NULL, 22),
    (88, 88, 44, '2024-07-01', NULL, 29),
    (89, 89, 45, '2024-07-01', NULL, 36),
    (90, 90, 45, '2025-07-01', NULL, 43),
    (91, 91, 46, '2024-07-01', NULL, 50),
    (92, 92, 46, '2024-07-01', NULL, 57),
    (93, 93, 47, '2025-07-01', NULL, 64),
    (94, 94, 47, '2024-07-01', NULL, 71),
    (95, 95, 48, '2024-07-01', NULL, 78),
    (96, 96, 48, '2025-07-01', NULL, 85),
    (97, 97, 49, '2024-07-01', NULL, 92),
    (98, 98, 49, '2024-07-01', NULL, 1),
    (99, 99, 50, '2025-07-01', NULL, 8),
    (100, 100, 50, '2024-07-01', NULL, 15);

INSERT INTO player_match_stats (stat_id, match_id, player_id, goals, assists, yellow_cards, minutes_played) VALUES
    (1, 1, 1, 1, 1, 0, 90),
    (2, 1, 3, 1, 1, 0, 90),
    (3, 2, 3, 2, 1, 0, 90),
    (4, 2, 9, 3, 1, 0, 90),
    (5, 3, 5, 3, 1, 0, 90),
    (6, 3, 15, 1, 1, 0, 90),
    (7, 4, 7, 0, 0, 0, 90),
    (8, 4, 1, 3, 1, 0, 90),
    (9, 5, 9, 1, 1, 0, 90),
    (10, 5, 7, 1, 1, 0, 90),
    (11, 6, 11, 2, 1, 0, 90),
    (12, 6, 13, 3, 1, 0, 90),
    (13, 7, 13, 3, 1, 0, 90),
    (14, 7, 19, 1, 1, 1, 90),
    (15, 8, 15, 0, 0, 0, 90),
    (16, 8, 5, 3, 1, 0, 90),
    (17, 9, 17, 1, 1, 0, 90),
    (18, 9, 11, 1, 1, 0, 90),
    (19, 10, 19, 2, 1, 0, 90),
    (20, 10, 17, 3, 1, 0, 90),
    (21, 11, 1, 3, 1, 0, 90),
    (22, 11, 3, 1, 1, 0, 90),
    (23, 12, 3, 0, 0, 0, 90),
    (24, 12, 9, 3, 1, 0, 90),
    (25, 13, 21, 2, 1, 0, 90),
    (26, 13, 23, 2, 1, 0, 90),
    (27, 14, 23, 3, 1, 0, 90),
    (28, 14, 29, 0, 0, 1, 90),
    (29, 15, 25, 0, 0, 0, 90),
    (30, 15, 35, 2, 1, 0, 90),
    (31, 16, 27, 1, 1, 0, 90),
    (32, 16, 21, 0, 0, 0, 90),
    (33, 17, 29, 2, 1, 0, 90),
    (34, 17, 27, 2, 1, 0, 90),
    (35, 18, 31, 3, 1, 0, 90),
    (36, 18, 33, 0, 0, 0, 90),
    (37, 19, 33, 0, 0, 0, 90),
    (38, 19, 39, 2, 1, 0, 90),
    (39, 20, 35, 1, 1, 0, 90),
    (40, 20, 25, 0, 0, 0, 90),
    (41, 21, 37, 2, 1, 0, 90),
    (42, 21, 31, 2, 1, 1, 90),
    (43, 22, 39, 3, 1, 0, 90),
    (44, 22, 37, 0, 0, 0, 90),
    (45, 23, 21, 0, 0, 0, 90),
    (46, 23, 23, 2, 1, 0, 90),
    (47, 24, 23, 1, 1, 0, 90),
    (48, 24, 29, 0, 0, 0, 90),
    (49, 25, 41, 3, 1, 0, 90),
    (50, 25, 43, 3, 1, 0, 90),
    (51, 26, 43, 0, 0, 0, 90),
    (52, 26, 49, 1, 1, 0, 90),
    (53, 27, 45, 1, 1, 0, 90),
    (54, 27, 55, 3, 1, 0, 90),
    (55, 28, 47, 2, 1, 0, 90),
    (56, 28, 41, 1, 1, 1, 90),
    (57, 29, 49, 3, 1, 0, 90),
    (58, 29, 47, 3, 1, 0, 90),
    (59, 30, 51, 0, 0, 0, 90),
    (60, 30, 53, 1, 1, 0, 90),
    (61, 31, 53, 1, 1, 0, 90),
    (62, 31, 59, 3, 1, 0, 90),
    (63, 32, 55, 2, 1, 0, 90),
    (64, 32, 45, 1, 1, 0, 90),
    (65, 33, 57, 3, 1, 0, 90),
    (66, 33, 51, 3, 1, 0, 90),
    (67, 34, 59, 0, 0, 0, 90),
    (68, 34, 57, 1, 1, 0, 90),
    (69, 35, 41, 1, 1, 0, 90),
    (70, 35, 43, 3, 1, 1, 90),
    (71, 36, 43, 2, 1, 0, 90),
    (72, 36, 49, 1, 1, 0, 90),
    (73, 37, 61, 0, 0, 0, 90),
    (74, 37, 63, 0, 0, 0, 90),
    (75, 38, 63, 1, 1, 0, 90),
    (76, 38, 69, 2, 1, 0, 90),
    (77, 39, 65, 2, 1, 0, 90),
    (78, 39, 75, 0, 0, 0, 90),
    (79, 40, 67, 3, 1, 0, 90),
    (80, 40, 61, 2, 1, 0, 90),
    (81, 41, 69, 0, 0, 0, 90),
    (82, 41, 67, 0, 0, 0, 90),
    (83, 42, 71, 1, 1, 0, 90),
    (84, 42, 73, 2, 1, 1, 90),
    (85, 43, 73, 2, 1, 0, 90),
    (86, 43, 79, 0, 0, 0, 90),
    (87, 44, 75, 3, 1, 0, 90),
    (88, 44, 65, 2, 1, 0, 90),
    (89, 45, 77, 0, 0, 0, 90),
    (90, 45, 71, 0, 0, 0, 90),
    (91, 46, 79, 1, 1, 0, 90),
    (92, 46, 77, 2, 1, 0, 90),
    (93, 47, 61, 2, 1, 0, 90),
    (94, 47, 63, 0, 0, 0, 90),
    (95, 48, 63, 3, 1, 0, 90),
    (96, 48, 69, 2, 1, 0, 90),
    (97, 49, 81, 1, 1, 0, 90),
    (98, 49, 83, 1, 1, 1, 90),
    (99, 50, 83, 2, 1, 0, 90),
    (100, 50, 89, 3, 1, 0, 90),
    (101, 51, 85, 3, 1, 0, 90),
    (102, 51, 95, 1, 1, 0, 90),
    (103, 52, 87, 0, 0, 0, 90),
    (104, 52, 81, 3, 1, 0, 90),
    (105, 53, 89, 1, 1, 0, 90),
    (106, 53, 87, 1, 1, 0, 90),
    (107, 54, 91, 2, 1, 0, 90),
    (108, 54, 93, 3, 1, 0, 90),
    (109, 55, 93, 3, 1, 0, 90),
    (110, 55, 99, 1, 1, 0, 90),
    (111, 56, 95, 0, 0, 0, 90),
    (112, 56, 85, 3, 1, 1, 90),
    (113, 57, 97, 1, 1, 0, 90),
    (114, 57, 91, 1, 1, 0, 90),
    (115, 58, 99, 2, 1, 0, 90),
    (116, 58, 97, 3, 1, 0, 90),
    (117, 59, 81, 3, 1, 0, 90),
    (118, 59, 83, 1, 1, 0, 90),
    (119, 60, 83, 0, 0, 0, 90),
    (120, 60, 89, 3, 1, 0, 90);



-- ============================================================
-- 03 - Physical player profiles
-- ============================================================
-- Run this once on an existing football_league PostgreSQL database.
CREATE TABLE IF NOT EXISTS player_physical_profiles (
    player_id INT PRIMARY KEY,
    height_cm DECIMAL(5,2) NOT NULL CHECK (height_cm BETWEEN 140 AND 220),
    weight_kg DECIMAL(5,2) NOT NULL CHECK (weight_kg BETWEEN 40 AND 150),
    shoulder_width_cm DECIMAL(5,2) NOT NULL CHECK (shoulder_width_cm BETWEEN 30 AND 70),
    leg_length_cm DECIMAL(5,2) NOT NULL CHECK (leg_length_cm BETWEEN 60 AND 130),
    body_type VARCHAR(20) NOT NULL CHECK (body_type IN ('Lean', 'Balanced', 'Strong', 'Tall')),
    data_source VARCHAR(30) NOT NULL DEFAULT 'demo_generated',
    FOREIGN KEY (player_id) REFERENCES players(player_id) ON DELETE CASCADE
);

-- Demo physical profiles. Replace with real measurements when available.
INSERT INTO player_physical_profiles (player_id, height_cm, weight_kg, shoulder_width_cm, leg_length_cm, body_type, data_source) VALUES
    (1, 185.0, 80.0, 46.5, 100.0, 'Strong', 'demo_generated'),
    (2, 178.0, 72.0, 44.0, 96.0, 'Balanced', 'demo_generated'),
    (3, 170.0, 63.0, 41.5, 92.0, 'Lean', 'demo_generated'),
    (4, 173.0, 66.0, 42.0, 94.0, 'Lean', 'demo_generated'),
    (5, 188.0, 85.0, 48.1, 104.0, 'Strong', 'demo_generated'),
    (6, 182.0, 77.0, 46.4, 99.0, 'Balanced', 'demo_generated'),
    (7, 175.0, 67.0, 43.1, 96.0, 'Lean', 'demo_generated'),
    (8, 177.0, 71.0, 44.2, 97.0, 'Lean', 'demo_generated'),
    (9, 191.0, 90.0, 49.7, 108.0, 'Tall', 'demo_generated'),
    (10, 186.0, 82.0, 48.8, 102.0, 'Strong', 'demo_generated'),
    (11, 180.0, 71.0, 44.7, 100.0, 'Balanced', 'demo_generated'),
    (12, 181.0, 76.0, 46.5, 100.0, 'Balanced', 'demo_generated'),
    (13, 194.0, 80.0, 51.3, 101.0, 'Tall', 'demo_generated'),
    (14, 190.0, 87.0, 44.8, 105.0, 'Strong', 'demo_generated'),
    (15, 170.0, 75.0, 46.3, 93.0, 'Balanced', 'demo_generated'),
    (16, 185.0, 81.0, 42.8, 103.0, 'Balanced', 'demo_generated'),
    (17, 185.0, 85.0, 47.3, 105.0, 'Strong', 'demo_generated'),
    (18, 181.0, 75.0, 47.2, 97.0, 'Balanced', 'demo_generated'),
    (19, 175.0, 64.0, 42.3, 97.0, 'Lean', 'demo_generated'),
    (20, 173.0, 69.0, 45.0, 95.0, 'Lean', 'demo_generated'),
    (21, 188.0, 90.0, 48.9, 109.0, 'Strong', 'demo_generated'),
    (22, 185.0, 80.0, 49.6, 100.0, 'Strong', 'demo_generated'),
    (23, 180.0, 68.0, 43.9, 101.0, 'Lean', 'demo_generated'),
    (24, 177.0, 74.0, 47.2, 98.0, 'Balanced', 'demo_generated'),
    (25, 191.0, 80.0, 50.5, 102.0, 'Tall', 'demo_generated'),
    (26, 189.0, 85.0, 45.6, 103.0, 'Strong', 'demo_generated'),
    (27, 170.0, 72.0, 45.5, 94.0, 'Balanced', 'demo_generated'),
    (28, 181.0, 79.0, 43.5, 101.0, 'Balanced', 'demo_generated'),
    (29, 194.0, 85.0, 46.5, 106.0, 'Tall', 'demo_generated'),
    (30, 180.0, 73.0, 48.0, 106.0, 'Balanced', 'demo_generated'),
    (31, 175.0, 76.0, 41.5, 98.0, 'Balanced', 'demo_generated'),
    (32, 185.0, 67.0, 45.8, 104.0, 'Lean', 'demo_generated'),
    (33, 185.0, 90.0, 48.1, 109.1, 'Strong', 'demo_generated'),
    (34, 184.0, 78.0, 44.0, 98.0, 'Balanced', 'demo_generated'),
    (35, 180.0, 65.0, 43.1, 102.0, 'Lean', 'demo_generated'),
    (36, 173.0, 72.0, 42.0, 96.0, 'Balanced', 'demo_generated'),
    (37, 188.0, 80.0, 49.7, 103.0, 'Strong', 'demo_generated'),
    (38, 188.0, 83.0, 46.4, 101.0, 'Strong', 'demo_generated'),
    (39, 170.0, 69.0, 44.7, 95.0, 'Balanced', 'demo_generated'),
    (40, 177.0, 77.0, 44.2, 99.0, 'Balanced', 'demo_generated'),
    (41, 191.0, 85.0, 51.3, 107.0, 'Tall', 'demo_generated'),
    (42, 179.0, 88.0, 48.8, 104.0, 'Strong', 'demo_generated'),
    (43, 175.0, 73.0, 46.3, 99.0, 'Balanced', 'demo_generated'),
    (44, 181.0, 82.0, 46.5, 102.0, 'Balanced', 'demo_generated'),
    (45, 194.0, 90.0, 47.3, 100.0, 'Tall', 'demo_generated'),
    (46, 183.0, 76.0, 44.8, 96.0, 'Balanced', 'demo_generated'),
    (47, 180.0, 77.0, 42.3, 92.0, 'Balanced', 'demo_generated'),
    (48, 185.0, 70.0, 42.8, 94.0, 'Lean', 'demo_generated'),
    (49, 185.0, 80.0, 48.9, 104.0, 'Strong', 'demo_generated'),
    (50, 187.0, 81.0, 47.2, 99.0, 'Strong', 'demo_generated'),
    (51, 170.0, 66.0, 43.9, 96.0, 'Lean', 'demo_generated'),
    (52, 173.0, 75.0, 45.0, 97.0, 'Balanced', 'demo_generated'),
    (53, 188.0, 85.0, 50.5, 108.0, 'Strong', 'demo_generated'),
    (54, 178.0, 86.0, 49.6, 102.0, 'Strong', 'demo_generated'),
    (55, 175.0, 70.0, 45.5, 100.0, 'Balanced', 'demo_generated'),
    (56, 177.0, 80.0, 47.2, 100.0, 'Balanced', 'demo_generated'),
    (57, 191.0, 90.0, 46.5, 101.0, 'Tall', 'demo_generated'),
    (58, 182.0, 74.0, 45.6, 105.0, 'Balanced', 'demo_generated'),
    (59, 180.0, 74.0, 41.5, 93.0, 'Balanced', 'demo_generated'),
    (60, 181.0, 68.0, 43.5, 103.0, 'Lean', 'demo_generated'),
    (61, 194.0, 80.0, 48.1, 105.0, 'Tall', 'demo_generated'),
    (62, 186.0, 79.0, 48.0, 97.0, 'Balanced', 'demo_generated'),
    (63, 170.0, 63.0, 43.1, 97.0, 'Lean', 'demo_generated'),
    (64, 185.0, 73.0, 45.8, 95.0, 'Balanced', 'demo_generated'),
    (65, 185.0, 85.0, 49.7, 109.0, 'Strong', 'demo_generated'),
    (66, 190.0, 84.0, 44.0, 100.0, 'Strong', 'demo_generated'),
    (67, 175.0, 67.0, 44.7, 101.0, 'Lean', 'demo_generated'),
    (68, 173.0, 78.0, 42.0, 98.0, 'Balanced', 'demo_generated'),
    (69, 188.0, 90.0, 51.3, 102.0, 'Strong', 'demo_generated'),
    (70, 181.0, 72.0, 46.4, 103.0, 'Balanced', 'demo_generated'),
    (71, 180.0, 71.0, 46.3, 94.0, 'Balanced', 'demo_generated'),
    (72, 177.0, 66.0, 44.2, 101.0, 'Lean', 'demo_generated'),
    (73, 191.0, 80.0, 47.3, 106.0, 'Tall', 'demo_generated'),
    (74, 185.0, 77.0, 48.8, 106.0, 'Balanced', 'demo_generated'),
    (75, 170.0, 75.0, 42.3, 98.0, 'Balanced', 'demo_generated'),
    (76, 181.0, 71.0, 46.5, 104.0, 'Lean', 'demo_generated'),
    (77, 194.0, 85.0, 48.9, 110.0, 'Tall', 'demo_generated'),
    (78, 189.0, 82.0, 44.8, 98.0, 'Strong', 'demo_generated'),
    (79, 175.0, 64.0, 43.9, 102.0, 'Lean', 'demo_generated'),
    (80, 185.0, 76.0, 42.8, 96.0, 'Balanced', 'demo_generated'),
    (81, 185.0, 90.0, 50.5, 103.0, 'Strong', 'demo_generated'),
    (82, 180.0, 87.0, 47.2, 101.0, 'Strong', 'demo_generated'),
    (83, 180.0, 68.0, 45.5, 95.0, 'Lean', 'demo_generated'),
    (84, 173.0, 81.0, 45.0, 99.0, 'Balanced', 'demo_generated'),
    (85, 188.0, 80.0, 46.5, 107.0, 'Strong', 'demo_generated'),
    (86, 184.0, 75.0, 49.6, 104.0, 'Balanced', 'demo_generated'),
    (87, 170.0, 72.0, 41.5, 99.0, 'Balanced', 'demo_generated'),
    (88, 177.0, 69.0, 47.2, 102.0, 'Lean', 'demo_generated'),
    (89, 191.0, 85.0, 48.1, 100.0, 'Tall', 'demo_generated'),
    (90, 188.0, 80.0, 45.6, 96.0, 'Strong', 'demo_generated'),
    (91, 175.0, 76.0, 43.1, 92.0, 'Balanced', 'demo_generated'),
    (92, 181.0, 74.0, 43.5, 94.0, 'Balanced', 'demo_generated'),
    (93, 194.0, 90.0, 49.7, 104.0, 'Tall', 'demo_generated'),
    (94, 179.0, 85.0, 48.0, 99.0, 'Strong', 'demo_generated'),
    (95, 180.0, 65.0, 44.7, 96.0, 'Lean', 'demo_generated'),
    (96, 185.0, 79.0, 45.8, 97.0, 'Balanced', 'demo_generated'),
    (97, 185.0, 80.0, 51.3, 108.0, 'Strong', 'demo_generated'),
    (98, 183.0, 73.0, 44.0, 102.0, 'Balanced', 'demo_generated'),
    (99, 170.0, 69.0, 46.3, 100.0, 'Balanced', 'demo_generated'),
    (100, 173.0, 67.0, 42.0, 100.0, 'Lean', 'demo_generated')
ON CONFLICT (player_id) DO NOTHING;


-- ============================================================
-- 04 - Advanced performance metrics table
-- ============================================================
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


-- ============================================================
-- 05 - Final physical and advanced metric values
-- ============================================================
-- Final player profile dataset for the fictional football league.
-- Values are internally consistent scouting/profile data within realistic football ranges.
-- This script does NOT create any new tables; it updates the two existing player profile tables.

INSERT INTO player_physical_profiles (player_id, height_cm, weight_kg, shoulder_width_cm, leg_length_cm, body_type, data_source) VALUES
    (1, 186.3, 85.3, 51.0, 105.7, 'Strong', 'scouting_profile'),
    (2, 192.3, 89.4, 50.0, 104.3, 'Tall', 'scouting_profile'),
    (3, 177.6, 71.2, 45.0, 100.1, 'Balanced', 'scouting_profile'),
    (4, 186.0, 78.9, 44.4, 102.8, 'Balanced', 'scouting_profile'),
    (5, 194.5, 91.2, 47.4, 107.0, 'Tall', 'scouting_profile'),
    (6, 182.1, 74.0, 47.3, 100.4, 'Balanced', 'scouting_profile'),
    (7, 174.9, 64.1, 45.1, 96.3, 'Lean', 'scouting_profile'),
    (8, 185.4, 80.9, 42.8, 106.3, 'Balanced', 'scouting_profile'),
    (9, 188.9, 81.8, 49.8, 104.2, 'Balanced', 'scouting_profile'),
    (10, 186.5, 79.5, 46.9, 106.0, 'Balanced', 'scouting_profile'),
    (11, 173.0, 67.8, 44.3, 98.3, 'Balanced', 'scouting_profile'),
    (12, 184.8, 73.8, 45.7, 104.2, 'Lean', 'scouting_profile'),
    (13, 191.0, 87.1, 48.8, 106.0, 'Tall', 'scouting_profile'),
    (14, 180.4, 79.8, 47.4, 101.6, 'Strong', 'scouting_profile'),
    (15, 173.1, 65.5, 43.5, 94.3, 'Balanced', 'scouting_profile'),
    (16, 181.2, 72.9, 46.6, 101.6, 'Balanced', 'scouting_profile'),
    (17, 189.8, 89.5, 48.2, 103.3, 'Strong', 'scouting_profile'),
    (18, 185.0, 77.5, 46.5, 103.1, 'Balanced', 'scouting_profile'),
    (19, 181.6, 74.0, 42.5, 102.9, 'Balanced', 'scouting_profile'),
    (20, 188.9, 80.9, 47.1, 105.0, 'Balanced', 'scouting_profile'),
    (21, 189.2, 81.2, 50.3, 105.5, 'Tall', 'scouting_profile'),
    (22, 184.1, 81.9, 47.9, 104.4, 'Strong', 'scouting_profile'),
    (23, 177.7, 69.8, 45.8, 96.3, 'Balanced', 'scouting_profile'),
    (24, 176.3, 71.5, 46.5, 98.6, 'Balanced', 'scouting_profile'),
    (25, 190.8, 83.8, 48.4, 105.0, 'Tall', 'scouting_profile'),
    (26, 179.6, 76.2, 49.4, 101.7, 'Strong', 'scouting_profile'),
    (27, 177.8, 70.0, 42.8, 103.7, 'Balanced', 'scouting_profile'),
    (28, 188.2, 78.1, 43.7, 106.9, 'Balanced', 'scouting_profile'),
    (29, 191.9, 86.1, 47.9, 106.0, 'Tall', 'scouting_profile'),
    (30, 189.7, 87.7, 45.1, 107.9, 'Tall', 'scouting_profile'),
    (31, 174.9, 66.2, 45.0, 100.3, 'Balanced', 'scouting_profile'),
    (32, 177.4, 69.4, 46.5, 103.3, 'Balanced', 'scouting_profile'),
    (33, 190.0, 86.0, 49.1, 105.8, 'Tall', 'scouting_profile'),
    (34, 177.6, 74.9, 47.9, 98.3, 'Strong', 'scouting_profile'),
    (35, 176.0, 68.7, 45.4, 101.1, 'Balanced', 'scouting_profile'),
    (36, 179.0, 73.1, 44.1, 104.4, 'Balanced', 'scouting_profile'),
    (37, 192.3, 87.2, 48.2, 107.1, 'Tall', 'scouting_profile'),
    (38, 182.6, 78.3, 49.2, 99.8, 'Strong', 'scouting_profile'),
    (39, 174.9, 68.6, 43.7, 95.5, 'Balanced', 'scouting_profile'),
    (40, 181.0, 76.9, 44.7, 100.3, 'Balanced', 'scouting_profile'),
    (41, 190.0, 86.7, 50.1, 105.3, 'Tall', 'scouting_profile'),
    (42, 187.5, 81.6, 47.2, 103.7, 'Balanced', 'scouting_profile'),
    (43, 181.9, 76.6, 43.9, 101.1, 'Balanced', 'scouting_profile'),
    (44, 184.5, 81.5, 43.9, 106.0, 'Balanced', 'scouting_profile'),
    (45, 191.2, 83.7, 48.0, 105.9, 'Tall', 'scouting_profile'),
    (46, 180.4, 73.6, 47.5, 101.1, 'Balanced', 'scouting_profile'),
    (47, 175.9, 67.6, 43.3, 98.4, 'Balanced', 'scouting_profile'),
    (48, 182.2, 75.2, 43.9, 100.5, 'Balanced', 'scouting_profile'),
    (49, 191.8, 82.9, 49.4, 107.9, 'Tall', 'scouting_profile'),
    (50, 179.8, 74.5, 46.9, 98.4, 'Balanced', 'scouting_profile'),
    (51, 185.1, 72.5, 44.2, 102.3, 'Lean', 'scouting_profile'),
    (52, 177.8, 74.3, 44.9, 102.2, 'Balanced', 'scouting_profile'),
    (53, 188.0, 79.2, 49.3, 102.7, 'Balanced', 'scouting_profile'),
    (54, 181.6, 80.3, 47.6, 103.2, 'Strong', 'scouting_profile'),
    (55, 175.5, 69.4, 44.7, 95.2, 'Balanced', 'scouting_profile'),
    (56, 180.8, 79.0, 45.5, 99.9, 'Strong', 'scouting_profile'),
    (57, 184.7, 83.4, 47.8, 100.2, 'Strong', 'scouting_profile'),
    (58, 186.0, 82.6, 48.2, 103.3, 'Balanced', 'scouting_profile'),
    (59, 178.2, 69.3, 44.6, 100.1, 'Balanced', 'scouting_profile'),
    (60, 185.0, 76.0, 44.4, 104.5, 'Balanced', 'scouting_profile'),
    (61, 191.5, 85.5, 50.5, 105.9, 'Tall', 'scouting_profile'),
    (62, 186.9, 81.1, 46.4, 103.9, 'Balanced', 'scouting_profile'),
    (63, 181.6, 73.8, 44.1, 99.3, 'Balanced', 'scouting_profile'),
    (64, 181.2, 73.4, 42.8, 101.4, 'Balanced', 'scouting_profile'),
    (65, 192.8, 88.8, 48.8, 109.7, 'Tall', 'scouting_profile'),
    (66, 188.3, 86.1, 48.0, 102.7, 'Strong', 'scouting_profile'),
    (67, 183.2, 73.3, 42.0, 103.0, 'Balanced', 'scouting_profile'),
    (68, 173.6, 69.6, 46.6, 99.8, 'Strong', 'scouting_profile'),
    (69, 189.4, 85.6, 49.4, 104.4, 'Tall', 'scouting_profile'),
    (70, 185.9, 86.2, 47.6, 100.3, 'Strong', 'scouting_profile'),
    (71, 177.0, 67.5, 42.2, 101.2, 'Lean', 'scouting_profile'),
    (72, 176.1, 73.1, 45.8, 101.4, 'Balanced', 'scouting_profile'),
    (73, 194.8, 92.8, 48.2, 106.8, 'Tall', 'scouting_profile'),
    (74, 184.2, 79.0, 47.2, 101.6, 'Balanced', 'scouting_profile'),
    (75, 171.5, 62.3, 42.9, 98.2, 'Lean', 'scouting_profile'),
    (76, 176.7, 68.6, 45.2, 98.8, 'Balanced', 'scouting_profile'),
    (77, 187.2, 81.4, 50.6, 101.5, 'Strong', 'scouting_profile'),
    (78, 189.6, 81.2, 49.6, 103.4, 'Tall', 'scouting_profile'),
    (79, 178.8, 73.0, 44.6, 101.6, 'Balanced', 'scouting_profile'),
    (80, 185.4, 76.6, 43.1, 106.7, 'Balanced', 'scouting_profile'),
    (81, 191.4, 82.7, 48.2, 106.8, 'Tall', 'scouting_profile'),
    (82, 183.4, 77.3, 47.4, 101.4, 'Balanced', 'scouting_profile'),
    (83, 181.0, 72.8, 44.4, 100.6, 'Balanced', 'scouting_profile'),
    (84, 182.6, 73.3, 43.7, 103.4, 'Balanced', 'scouting_profile'),
    (85, 189.4, 89.6, 49.2, 106.0, 'Strong', 'scouting_profile'),
    (86, 183.1, 82.0, 48.1, 100.4, 'Strong', 'scouting_profile'),
    (87, 178.0, 70.9, 45.3, 101.5, 'Balanced', 'scouting_profile'),
    (88, 179.0, 70.6, 44.7, 97.1, 'Balanced', 'scouting_profile'),
    (89, 189.0, 82.5, 49.0, 106.8, 'Tall', 'scouting_profile'),
    (90, 183.6, 79.9, 50.6, 103.9, 'Strong', 'scouting_profile'),
    (91, 171.8, 66.9, 45.9, 96.4, 'Strong', 'scouting_profile'),
    (92, 175.3, 66.1, 45.8, 95.7, 'Lean', 'scouting_profile'),
    (93, 187.9, 83.0, 50.2, 104.5, 'Strong', 'scouting_profile'),
    (94, 182.8, 82.5, 49.2, 103.5, 'Strong', 'scouting_profile'),
    (95, 173.2, 67.4, 45.4, 97.9, 'Balanced', 'scouting_profile'),
    (96, 184.3, 79.0, 45.6, 103.4, 'Balanced', 'scouting_profile'),
    (97, 186.1, 80.4, 49.0, 101.0, 'Balanced', 'scouting_profile'),
    (98, 184.1, 79.6, 46.1, 100.8, 'Balanced', 'scouting_profile'),
    (99, 173.3, 68.0, 44.8, 96.3, 'Balanced', 'scouting_profile'),
    (100, 182.2, 79.0, 45.6, 102.2, 'Balanced', 'scouting_profile')
ON CONFLICT (player_id) DO UPDATE SET
    height_cm=EXCLUDED.height_cm, weight_kg=EXCLUDED.weight_kg, shoulder_width_cm=EXCLUDED.shoulder_width_cm,
    leg_length_cm=EXCLUDED.leg_length_cm, body_type=EXCLUDED.body_type, data_source=EXCLUDED.data_source;

INSERT INTO player_advanced_metrics (player_id, top_speed_kmh, sprints_p90, shot_accuracy_pct, pass_accuracy_pct, dribble_success_pct, tackles_p90, interceptions_p90, duel_win_pct, data_source) VALUES
    (1, 27.08, 5.85, 32.17, 78.03, 40.46, 0.5, 0.78, 72, 'scouting_profile'),
    (2, 29.52, 21.67, 34.59, 81.39, 53.83, 3.61, 3.14, 73, 'scouting_profile'),
    (3, 33.18, 20.92, 50.06, 82.79, 63.34, 2.9, 1.48, 48.6, 'scouting_profile'),
    (4, 31.92, 21.95, 69.72, 69.42, 56.09, 1.18, 0.7, 52.3, 'scouting_profile'),
    (5, 27.91, 7.91, 28.57, 72.5, 46.45, 0.66, 0.34, 68.9, 'scouting_profile'),
    (6, 31.44, 19.05, 38.92, 80.76, 54.85, 3.67, 2.98, 63.61, 'scouting_profile'),
    (7, 33.4, 13.18, 53.82, 86.34, 63.54, 2.09, 2.35, 55.51, 'scouting_profile'),
    (8, 35.25, 19.71, 56.21, 68.93, 66.24, 1.18, 0.55, 49.56, 'scouting_profile'),
    (9, 29.5, 4.12, 25.83, 74.22, 38.79, 0.57, 0.65, 61.11, 'scouting_profile'),
    (10, 29.62, 18.86, 40.25, 80.49, 49.99, 3.03, 3.1, 61.41, 'scouting_profile'),
    (11, 32.42, 20.08, 51.65, 82.12, 63.85, 1.62, 1.39, 54.24, 'scouting_profile'),
    (12, 31.19, 24.74, 60.98, 73.2, 66.84, 1.0, 0.38, 51.43, 'scouting_profile'),
    (13, 26.57, 6.16, 28.75, 75.35, 43.05, 0.51, 0.72, 66.88, 'scouting_profile'),
    (14, 31.09, 16.59, 30.46, 75.73, 43.64, 3.27, 2.67, 71.87, 'scouting_profile'),
    (15, 29.35, 20.78, 44.46, 83.21, 60.24, 1.77, 2.11, 60.72, 'scouting_profile'),
    (16, 34.09, 29.03, 51.81, 74.94, 76.62, 0.88, 0.97, 57.19, 'scouting_profile'),
    (17, 28.05, 3.8, 32.49, 77.7, 42.89, 0.62, 0.81, 72, 'scouting_profile'),
    (18, 31.15, 17.06, 28.12, 79.21, 47.33, 2.95, 2.13, 59.24, 'scouting_profile'),
    (19, 30.47, 21.17, 50.44, 89.75, 56.39, 1.94, 1.4, 55.45, 'scouting_profile'),
    (20, 34.32, 29.12, 51.16, 74.77, 62.46, 0.92, 0.61, 65.42, 'scouting_profile'),
    (21, 28.4, 6.55, 30.67, 70.91, 43.91, 0.45, 1.08, 61.82, 'scouting_profile'),
    (22, 30.86, 20.23, 32.4, 80.71, 43.08, 3.94, 1.54, 69.52, 'scouting_profile'),
    (23, 30.57, 24.3, 44.61, 88.45, 65.8, 1.94, 2.04, 54.75, 'scouting_profile'),
    (24, 32.13, 22.88, 56.24, 74.08, 62.95, 1.27, 0.45, 61.76, 'scouting_profile'),
    (25, 27.86, 7.86, 26.6, 80.43, 44.67, 0.49, 0.54, 69.91, 'scouting_profile'),
    (26, 32.88, 14.6, 31.43, 69.58, 47.79, 2.89, 1.82, 72.39, 'scouting_profile'),
    (27, 33.12, 15.3, 45.6, 83.7, 68.31, 2.15, 1.62, 56.07, 'scouting_profile'),
    (28, 33.03, 24.15, 56.72, 72.7, 66.81, 1.11, 0.91, 58.06, 'scouting_profile'),
    (29, 28.53, 6.76, 30.37, 76.8, 35.37, 0.61, 0.55, 62.13, 'scouting_profile'),
    (30, 31.81, 15.98, 37.29, 80.69, 52.13, 3.65, 2.01, 66.19, 'scouting_profile'),
    (31, 29.8, 15.74, 51.23, 87.16, 61.33, 2.12, 1.7, 55.12, 'scouting_profile'),
    (32, 34.13, 19.48, 49.08, 72.23, 67.18, 0.69, 0.98, 57.11, 'scouting_profile'),
    (33, 28.61, 7.7, 26.83, 82.51, 36.47, 0.65, 0.6, 62.45, 'scouting_profile'),
    (34, 29.83, 13.24, 32.53, 79.31, 44.84, 2.88, 2.33, 60.81, 'scouting_profile'),
    (35, 32.59, 19.32, 55.45, 87.67, 60.49, 2.33, 1.83, 47.29, 'scouting_profile'),
    (36, 33.24, 22.95, 68.39, 73.5, 63.72, 1.21, 0.41, 66.78, 'scouting_profile'),
    (37, 27.72, 4.66, 30.37, 78.23, 44.47, 0.4, 0.82, 60.15, 'scouting_profile'),
    (38, 31.8, 13.14, 35.62, 79.13, 54.31, 3.31, 2.99, 64.75, 'scouting_profile'),
    (39, 30.64, 17.04, 48.91, 82.28, 61.78, 2.83, 1.72, 53.9, 'scouting_profile'),
    (40, 31.44, 21.81, 49.07, 74.75, 66.58, 1.12, 0.72, 58.25, 'scouting_profile'),
    (41, 28.6, 8.01, 23.88, 75.46, 37.74, 0.56, 1.12, 67.05, 'scouting_profile'),
    (42, 30.74, 18.3, 35.88, 76.93, 51.39, 3.64, 2.51, 59.44, 'scouting_profile'),
    (43, 32.42, 18.44, 42.45, 87.01, 59.65, 1.93, 2.51, 59.7, 'scouting_profile'),
    (44, 33.7, 19.6, 60.17, 75.07, 60.07, 1.41, 0.77, 53.47, 'scouting_profile'),
    (45, 27.62, 8.13, 31.79, 76.37, 50.58, 0.68, 0.49, 61.69, 'scouting_profile'),
    (46, 32.49, 17.47, 33.14, 72.28, 52.62, 2.91, 3.01, 64.31, 'scouting_profile'),
    (47, 32.8, 13.3, 49.7, 80.64, 67.23, 1.79, 1.35, 57.4, 'scouting_profile'),
    (48, 33.12, 23.65, 55.04, 71.25, 71.36, 1.03, 0.53, 50.74, 'scouting_profile'),
    (49, 28.55, 3.96, 27.08, 73.87, 41.47, 0.71, 0.79, 65.09, 'scouting_profile'),
    (50, 32.21, 16.09, 44.65, 76.53, 43.47, 3.28, 3.09, 65.76, 'scouting_profile'),
    (51, 33.53, 18.82, 41.59, 81.7, 73.74, 2.32, 1.3, 55.88, 'scouting_profile'),
    (52, 35.56, 23.88, 57.69, 75.35, 68.9, 1.04, 0.59, 59.19, 'scouting_profile'),
    (53, 28.11, 6.79, 31.23, 71.14, 45.39, 0.66, 0.43, 65.37, 'scouting_profile'),
    (54, 30.59, 16.2, 41.46, 76.82, 45.08, 3.48, 2.06, 68.46, 'scouting_profile'),
    (55, 30.64, 17.48, 49.28, 80.81, 63.29, 2.01, 1.43, 55.86, 'scouting_profile'),
    (56, 31.13, 23.3, 56.5, 78.76, 70.74, 0.95, 0.6, 59.84, 'scouting_profile'),
    (57, 27.3, 4.39, 26.95, 72.28, 44.7, 0.59, 0.74, 67.22, 'scouting_profile'),
    (58, 30.84, 18.83, 43.59, 75.32, 51.92, 3.84, 2.5, 69.36, 'scouting_profile'),
    (59, 32.58, 13.36, 47.25, 84.8, 63.31, 2.41, 1.99, 53.14, 'scouting_profile'),
    (60, 31.39, 22.18, 58.03, 77.2, 63.2, 0.95, 0.9, 52.94, 'scouting_profile'),
    (61, 29.47, 7.62, 25.71, 71.74, 42.56, 0.47, 0.87, 62.61, 'scouting_profile'),
    (62, 29.51, 14.1, 33.04, 71.97, 41.23, 2.41, 2.96, 64.25, 'scouting_profile'),
    (63, 31.14, 19.82, 48.57, 89.61, 63.15, 2.13, 1.29, 53.12, 'scouting_profile'),
    (64, 32.12, 21.75, 50.59, 80.05, 66.12, 0.57, 0.75, 57.21, 'scouting_profile'),
    (65, 27.49, 6.46, 28.92, 80.83, 48.44, 0.31, 0.63, 64.9, 'scouting_profile'),
    (66, 28.83, 18.14, 37.09, 77.74, 49.71, 2.7, 2.6, 72.27, 'scouting_profile'),
    (67, 31.17, 17.8, 47.7, 89.19, 69.71, 2.0, 1.82, 57.1, 'scouting_profile'),
    (68, 32.53, 25.69, 66.94, 74.24, 66.1, 0.88, 0.77, 60.92, 'scouting_profile'),
    (69, 30.47, 7.38, 31.66, 74.1, 43.7, 0.82, 1.05, 71.55, 'scouting_profile'),
    (70, 30.58, 16.79, 33.12, 79.45, 53.35, 2.99, 2.34, 60.68, 'scouting_profile'),
    (71, 33.74, 23.67, 51.19, 85.04, 69.61, 1.94, 2.12, 56.26, 'scouting_profile'),
    (72, 30.89, 20.59, 56.36, 67.9, 67.53, 0.65, 0.68, 52.84, 'scouting_profile'),
    (73, 25.37, 5.13, 24.99, 76.72, 37.72, 0.55, 0.76, 71.9, 'scouting_profile'),
    (74, 32.19, 20.98, 37.47, 80.05, 46.55, 3.46, 2.78, 64.23, 'scouting_profile'),
    (75, 33.53, 23.0, 50.58, 80.85, 67.72, 2.13, 1.56, 51.79, 'scouting_profile'),
    (76, 31.78, 19.22, 51.84, 70.85, 58.84, 1.03, 0.79, 55.05, 'scouting_profile'),
    (77, 27.28, 4.29, 25.48, 71.19, 39.46, 0.63, 1.06, 62.22, 'scouting_profile'),
    (78, 31.12, 15.54, 38.65, 75.8, 45.84, 3.15, 2.36, 61.64, 'scouting_profile'),
    (79, 33.55, 26.27, 48.42, 86.4, 65.27, 2.24, 2.56, 52.58, 'scouting_profile'),
    (80, 33.83, 17.33, 62.3, 74.65, 63.64, 0.57, 0.45, 53.55, 'scouting_profile'),
    (81, 27.31, 6.3, 25.45, 71.48, 40.48, 0.55, 0.7, 63.97, 'scouting_profile'),
    (82, 30.47, 16.45, 37.01, 79.34, 50.29, 3.48, 2.32, 65.03, 'scouting_profile'),
    (83, 32.77, 22.89, 47.19, 86.02, 64.43, 2.68, 1.83, 55.13, 'scouting_profile'),
    (84, 34.18, 17.68, 63.54, 75.48, 68.32, 0.95, 0.87, 54.86, 'scouting_profile'),
    (85, 27.96, 7.59, 33.04, 71.52, 39.56, 0.41, 1.11, 70.62, 'scouting_profile'),
    (86, 30.62, 17.04, 28.16, 75.36, 55.85, 3.52, 2.47, 58.89, 'scouting_profile'),
    (87, 31.23, 16.66, 46.84, 83.61, 66.29, 1.61, 1.79, 60.61, 'scouting_profile'),
    (88, 30.4, 27.37, 62.26, 78.49, 67.89, 1.12, 0.93, 49.87, 'scouting_profile'),
    (89, 26.97, 5.39, 28.01, 77.16, 43.83, 0.57, 1.08, 58.29, 'scouting_profile'),
    (90, 30.57, 14.3, 39.79, 72.07, 44.43, 2.47, 2.1, 73, 'scouting_profile'),
    (91, 31.39, 25.88, 44.27, 85.84, 65.75, 1.88, 2.09, 59.98, 'scouting_profile'),
    (92, 33.62, 25.58, 62.62, 79.84, 71.9, 0.88, 0.77, 62.88, 'scouting_profile'),
    (93, 28.97, 8.07, 28.85, 73.77, 41.82, 0.54, 0.8, 64.71, 'scouting_profile'),
    (94, 31.9, 17.09, 44.83, 73.9, 54.88, 3.57, 2.87, 71.78, 'scouting_profile'),
    (95, 34.31, 21.04, 38.9, 87.75, 68.54, 2.55, 1.58, 48.39, 'scouting_profile'),
    (96, 31.87, 23.8, 60.9, 69.37, 69.6, 1.38, 1.02, 58.1, 'scouting_profile'),
    (97, 28.99, 7.57, 27.2, 74.13, 38.15, 0.59, 0.95, 65.56, 'scouting_profile'),
    (98, 28.2, 18.07, 41.32, 81.37, 45.89, 2.87, 2.83, 61.63, 'scouting_profile'),
    (99, 32.77, 20.19, 46.95, 86.04, 71.37, 3.05, 1.86, 54.48, 'scouting_profile'),
    (100, 35.52, 26.9, 70.03, 74.17, 66.08, 0.96, 0.85, 61.27, 'scouting_profile')
ON CONFLICT (player_id) DO UPDATE SET
    top_speed_kmh=EXCLUDED.top_speed_kmh, sprints_p90=EXCLUDED.sprints_p90, shot_accuracy_pct=EXCLUDED.shot_accuracy_pct,
    pass_accuracy_pct=EXCLUDED.pass_accuracy_pct, dribble_success_pct=EXCLUDED.dribble_success_pct,
    tackles_p90=EXCLUDED.tackles_p90, interceptions_p90=EXCLUDED.interceptions_p90, duel_win_pct=EXCLUDED.duel_win_pct,
    data_source=EXCLUDED.data_source;


-- ============================================================
-- 06 - Final project requirements
-- ============================================================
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
