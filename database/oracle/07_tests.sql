SELECT name,type,line,text FROM user_errors ORDER BY name,line;
SELECT object_name FROM user_objects WHERE status='INVALID';
SELECT t.tournament_id FROM tournaments t JOIN v_tournament_revenue v ON v.tournament_id=t.tournament_id WHERE v.confirmed_count>t.capacity;
SELECT c.registration_id FROM v_confirmed_entries c JOIN tournaments t ON t.tournament_id=c.tournament_id
WHERE c.roster_count<>t.roster_size OR c.fee_snapshot<>NVL((SELECT SUM(p.amount) FROM payments p WHERE p.registration_id=c.registration_id AND p.status='CONFIRMED'),0);
SELECT p.match_id FROM match_participants p JOIN matches m ON m.match_id=p.match_id JOIN stages s ON s.stage_id=m.stage_id JOIN registrations r ON r.registration_id=p.registration_id WHERE r.tournament_id<>s.tournament_id;
-- Fresh seed only. A failure aborts the block and rolls back.
DECLARE
 n NUMBER;
 PROCEDURE expect_failure(stmt VARCHAR2,code NUMBER) IS
 BEGIN
  EXECUTE IMMEDIATE stmt;
  raise_application_error(-20999,'Unexpected success');
 EXCEPTION WHEN OTHERS THEN IF SQLCODE<>code THEN RAISE; END IF;
 END;
BEGIN
 SAVEPOINT suite;
 expect_failure('BEGIN arena.confirm_registration(56,561,116,999,''TEST''); END;',-20100);
 expect_failure('BEGIN arena.confirm_registration(56,561,116,1000,''BANK-11''); END;',-1);
 SELECT COUNT(*) INTO n FROM registered_roster WHERE registration_id=561;
 IF n<>0 THEN raise_application_error(-20998,'Partial rollback'); END IF;
 FOR i IN 1..4 LOOP arena.confirm_registration(56,560+i,116,1000,'TEST-'||i); END LOOP;
 arena.confirm_registration(56,561,116,1000,'TEST-1');
 expect_failure('BEGIN arena.confirm_registration(56,565,116,1000,''FULL''); END;',-20100);
 expect_failure('DELETE FROM registered_roster WHERE registration_id=561',-20005);
 expect_failure('UPDATE match_participants SET registration_id=11 WHERE match_id=556 AND slot_no=1',-20001);
 expect_failure('UPDATE matches SET final_result_id=12 WHERE match_id=11',-2291);
 expect_failure('BEGIN arena.record_payout(51,1,512,111,''BAD''); END;',-2291);
 arena.record_payout(51,1,511,111,'GOOD');
 expect_failure('BEGIN arena.record_payout(51,1,511,111,''TWICE''); END;',-20100);
 arena.finalize_match(11,106);
 UPDATE match_participants SET checked_in_at=SYSTIMESTAMP WHERE match_id=556;
 expect_failure('BEGIN arena.verify_result(556,124,125,''Missing''); END;',-20100);
 INSERT INTO match_games VALUES(556,1,13,9);
 arena.verify_result(556,124,125,'Signed');
 expect_failure('BEGIN arena.finalize_match(556,115); END;',-20100);
 arena.file_case(556,6,'Review score');
 SELECT dispute_id INTO n FROM disputes WHERE match_id=556;
 expect_failure('BEGIN arena.finalize_match(556,115); END;',-20100);
 arena.decide(n,135,'CORRECT','Score reversed');
 INSERT INTO match_games VALUES(556,1,8,13);
 arena.verify_result(556,124,125,'Corrected');
 SELECT COUNT(*) INTO n FROM game_history h JOIN match_results x ON x.result_id=h.result_id WHERE x.match_id=556;
 IF n<>2 THEN raise_application_error(-20997,'History lost'); END IF;
 ROLLBACK TO suite;
EXCEPTION WHEN OTHERS THEN ROLLBACK TO suite; RAISE;
END;
/
-- Which teams with no entries can retire? Preview changes then undo.
SAVEPOINT demo;
UPDATE teams SET status='RETIRED' WHERE team_id IN
 (SELECT team_id FROM competitors c WHERE NOT EXISTS(SELECT 1 FROM registrations r WHERE r.competitor_id=c.competitor_id));
SELECT * FROM teams WHERE status='RETIRED';
ROLLBACK TO demo;
