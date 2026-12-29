CREATE OR REPLACE VIEW v_public_results AS
SELECT s.tournament_id,m.match_id,m.round_no,x.revision_no,x.winner_registration_id,r.competitor_id
FROM matches m JOIN stages s ON s.stage_id=m.stage_id JOIN match_results x ON x.result_id=m.final_result_id
JOIN registrations r ON r.registration_id=x.winner_registration_id WHERE m.status='FINALIZED';
CREATE OR REPLACE VIEW v_confirmed_entries AS
SELECT r.tournament_id,r.registration_id,r.competitor_id,r.fee_snapshot,COUNT(rr.player_id) roster_count
FROM registrations r LEFT JOIN registered_roster rr ON rr.registration_id=r.registration_id
WHERE r.status='CONFIRMED' GROUP BY r.tournament_id,r.registration_id,r.competitor_id,r.fee_snapshot;
CREATE OR REPLACE VIEW v_tournament_revenue AS
SELECT t.tournament_id,
 (SELECT COUNT(*) FROM registrations r WHERE r.tournament_id=t.tournament_id AND r.status='CONFIRMED') confirmed_count,
 NVL((SELECT SUM(p.amount) FROM payments p JOIN registrations r ON r.registration_id=p.registration_id WHERE r.tournament_id=t.tournament_id AND p.status='CONFIRMED'),0) gross,
 NVL((SELECT SUM(f.amount) FROM refunds f JOIN payments p ON p.payment_id=f.payment_id JOIN registrations r ON r.registration_id=p.registration_id WHERE r.tournament_id=t.tournament_id AND f.status='RECORDED'),0) refunded,
 NVL((SELECT SUM(price) FROM tickets k WHERE k.tournament_id=t.tournament_id AND k.status='SOLD'),0) ticket_sales,
 NVL((SELECT SUM(amount) FROM prize_payouts k WHERE k.tournament_id=t.tournament_id),0) paid_out
FROM tournaments t;
CREATE OR REPLACE VIEW v_referee_workload AS
SELECT f.user_id,
 (SELECT COUNT(*) FROM referee_assignments a JOIN matches m ON m.match_id=a.match_id WHERE a.referee_id=f.user_id AND m.status='FINALIZED') completed,
 (SELECT COUNT(*) FROM dispute_decisions d WHERE d.referee_id=f.user_id) reviewed FROM referees f;
CREATE OR REPLACE VIEW v_team_history AS
SELECT c.team_id,t.name,r.tournament_id,r.registered_at,r.status,r.placement FROM teams t
JOIN competitors c ON c.team_id=t.team_id JOIN registrations r ON r.competitor_id=c.competitor_id;
CREATE OR REPLACE VIEW v_pending_payouts AS
SELECT a.tournament_id,a.placement,a.amount,r.registration_id FROM prize_allocations a
JOIN tournaments t ON t.tournament_id=a.tournament_id JOIN registrations r ON r.tournament_id=a.tournament_id AND r.placement=a.placement
WHERE t.status='COMPLETED' AND NOT EXISTS(SELECT 1 FROM prize_payouts p WHERE p.tournament_id=a.tournament_id AND p.placement=a.placement)
AND NOT EXISTS(SELECT 1 FROM disputes d JOIN matches m ON m.match_id=d.match_id JOIN stages s ON s.stage_id=m.stage_id WHERE s.tournament_id=a.tournament_id AND d.status<>'RESOLVED');
