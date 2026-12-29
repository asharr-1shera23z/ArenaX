-- Only with DBA approval in a disposable instance
CREATE ROLE ax_spectator;
CREATE ROLE ax_finance;
GRANT SELECT ON v_public_results TO ax_spectator;
GRANT SELECT ON v_tournament_revenue TO ax_finance;
GRANT SELECT ON v_pending_payouts TO ax_finance;
GRANT SELECT ON v_team_history TO ax_finance;
REVOKE SELECT ON v_team_history FROM ax_finance;
