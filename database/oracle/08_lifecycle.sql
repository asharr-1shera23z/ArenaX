-- Test-only transaction on a fresh development seed. No live payments.
DECLARE
 semi NUMBER;
 target NUMBER;
 other_mid NUMBER;
 final_id NUMBER;
 n NUMBER;
 PROCEDURE play(mid NUMBER) IS
 BEGIN
  UPDATE match_participants SET checked_in_at=SYSTIMESTAMP WHERE match_id=mid;
  INSERT INTO referee_assignments VALUES(mid,121,SYSTIMESTAMP);
  INSERT INTO referee_assignments VALUES(mid,122,SYSTIMESTAMP);
  INSERT INTO match_games VALUES(mid,1,13,5);
  INSERT INTO match_games VALUES(mid,2,13,9);
  arena.verify_result(mid,121,122,'Fixture');
  -- Shift only this transaction's synthetic match clock for a positive test.
  UPDATE matches SET verified_at=SYSTIMESTAMP-INTERVAL '31' MINUTE,
   dispute_deadline=SYSTIMESTAMP-INTERVAL '1' MINUTE WHERE match_id=mid;
  arena.finalize_match(mid,116);
  arena.finalize_match(mid,116);
 END;
BEGIN
 SAVEPOINT lifecycle;
 FOR i IN 1..4 LOOP
  arena.confirm_registration(56,560+i,116,1000,'FLOW-'||i);
 END LOOP;
 UPDATE tournaments SET deadline=SYSTIMESTAMP-INTERVAL '1' MINUTE,start_at=SYSTIMESTAMP WHERE tournament_id=56;
 arena.lock_and_seed(56,116);
 SELECT MIN(match_id),MAX(match_id) INTO semi,other_mid FROM matches m JOIN stages s ON s.stage_id=m.stage_id
  WHERE s.tournament_id=56 AND m.round_no=1;
 SELECT target_match_id INTO target FROM bracket_links WHERE source_match_id=semi;
 play(semi);
 play(other_mid);
 SELECT COUNT(*) INTO n FROM match_participants WHERE match_id=target AND registration_id IS NOT NULL;
 IF n<>2 THEN raise_application_error(-20995,'Failed advancement'); END IF;
 play(target);
 SELECT registration_id INTO final_id FROM registrations WHERE tournament_id=56 AND placement=1;
 arena.record_payout(56,1,final_id,116,'FLOW-PRIZE');
 SELECT COUNT(*) INTO n FROM tournaments WHERE tournament_id=56 AND status='SETTLED';
 IF n<>1 THEN raise_application_error(-20996,'Failed settlement'); END IF;
 ROLLBACK TO lifecycle;
EXCEPTION WHEN OTHERS THEN ROLLBACK TO lifecycle; RAISE;
END;
/
