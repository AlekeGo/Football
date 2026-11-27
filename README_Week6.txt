WEEK 6 — FOOTBALL LEAGUE MANAGEMENT SYSTEM

WHAT THE TASK REQUIRES
- Create all tables from the finalized ER diagram.
- Add primary keys and foreign keys.
- Add at least 2 CHECK constraints.
- Load realistic test data.

WHAT IS INCLUDED
1. 01_create_tables.sql — creates the 10 tables.
2. 02_insert_data.sql — adds the test data.
3. 03_verify.sql — simple SELECT queries to prove that the data was loaded.
4. Week06_Football_Full.sql — everything above in one file.

ROW COUNTS
- venues: 50
- teams: 50
- players: 100
- leagues: 5
- seasons: 5
- league_seasons: 10
- team_seasons: 50
- matches: 60
- player_transfers: 100
- player_match_stats: 120

The large/main tables have 50+ rows. Small reference tables such as leagues and seasons naturally have fewer rows.

HOW TO RUN IN PGADMIN
1. Open pgAdmin.
2. Create a new database named football_league_db.
3. Open Query Tool for that database.
4. Run 01_create_tables.sql.
5. Run 02_insert_data.sql.
6. Run 03_verify.sql.

You can also run Week06_Football_Full.sql once in an empty database.

VERY SHORT DEFENSE
“Our Week 6 task was to convert our ER diagram into a real PostgreSQL database. We created the same 10 tables from the diagram. Each table has a primary key, and related tables use foreign keys. We also added simple CHECK constraints, for example scores cannot be negative and venue capacity must be greater than zero. Then we loaded realistic test data. Our main tables contain at least 50 rows. Finally, we used simple SELECT queries to check that the tables and data were created correctly.”

EASY QUESTIONS TO KNOW
PK = Primary Key. It uniquely identifies a row.
FK = Foreign Key. It connects one table to another table.
CHECK = A rule that prevents invalid values.
VARCHAR = Text value.
INT = Integer number.
DATE = Date value.
INSERT INTO = Adds rows to a table.
SELECT = Reads data from a table.
