FOOTBALL LEAGUE MANAGEMENT SYSTEM - FINAL PROJECT
Group 12

Final step before submission:
1. Open pgAdmin and select the football_league database.
2. Open Query Tool.
3. Run 06_final_project_requirements.sql once.
4. Keep the output of the two EXPLAIN ANALYZE commands. Exact costs and times depend on the computer and PostgreSQL planner.

The file adds the final required database components:
- 3 non-trivial JOIN/aggregation queries
- 1 VIEW: v_player_summary
- 1 INDEX: idx_player_match_stats_player_id
- EXPLAIN ANALYZE before and after the index
- 1 PL/pgSQL function: get_player_total_goals(...)
- 1 meaningful trigger: trg_prevent_same_team_match

Important:
The current dataset is small (120 rows in player_match_stats). PostgreSQL may still choose a sequential scan after the index because it can be cheaper for a small table. This is normal and should be explained honestly during Q&A.
