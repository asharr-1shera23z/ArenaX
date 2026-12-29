-- Run after historical import. All business calls use caller-owned transactions.
CREATE OR REPLACE TRIGGER ax_slot BEFORE INSERT OR UPDATE ON match_participants
FOR EACH ROW
DECLARE n NUMBER;
BEGIN
 SELECT COUNT(*) INTO n FROM matches m JOIN stages s ON s.stage_id=m.stage_id
 WHERE m.match_id=:new.match_id AND m.status IN ('SCHEDULED','CHECKED_IN')
 AND (:new.registration_id IS NULL OR EXISTS(SELECT 1 FROM registrations r
 WHERE r.registration_id=:new.registration_id AND r.tournament_id=s.tournament_id AND r.status='CONFIRMED'));
 IF n=0 THEN raise_application_error(-20001,'Wrong event or locked match'); END IF;
END;
/
CREATE OR REPLACE TRIGGER ax_link BEFORE INSERT OR UPDATE ON bracket_links
FOR EACH ROW
DECLARE n NUMBER;
BEGIN
 SELECT COUNT(*) INTO n FROM matches a JOIN matches b ON a.stage_id=b.stage_id
 WHERE a.match_id=:new.source_match_id AND b.match_id=:new.target_match_id AND a.round_no<b.round_no;
 IF n=0 THEN raise_application_error(-20002,'Invalid progression'); END IF;
END;
/
CREATE OR REPLACE TRIGGER ax_game BEFORE INSERT OR UPDATE OR DELETE ON match_games
FOR EACH ROW
DECLARE m matches%ROWTYPE;
BEGIN
 SELECT * INTO m FROM matches WHERE match_id=COALESCE(:old.match_id,:new.match_id) FOR UPDATE;
 IF m.status NOT IN ('SCHEDULED','CHECKED_IN','RESULT_SUBMITTED') OR :new.game_no>m.best_of OR :old.match_id<>:new.match_id THEN
 raise_application_error(-20003,'Locked or invalid game'); END IF;
END;
/
CREATE OR REPLACE TRIGGER ax_apply BEFORE INSERT ON registrations
FOR EACH ROW
DECLARE t tournaments%ROWTYPE;
BEGIN
 SELECT * INTO t FROM tournaments WHERE tournament_id=:new.tournament_id FOR UPDATE;
 IF t.status<>'OPEN' OR t.deadline<=SYSTIMESTAMP OR :new.status<>'PENDING' OR :new.fee_snapshot<>t.entry_fee OR :new.registered_at>=t.deadline THEN
 raise_application_error(-20004,'Closed or invalid application'); END IF;
END;
/
CREATE OR REPLACE TRIGGER ax_roster BEFORE INSERT OR UPDATE OR DELETE ON registered_roster
FOR EACH ROW
DECLARE st registrations.status%TYPE;
BEGIN
 IF NOT INSERTING THEN raise_application_error(-20005,'Frozen roster'); END IF;
 SELECT status INTO st FROM registrations WHERE registration_id=:new.registration_id FOR UPDATE;
 IF st<>'PENDING' THEN raise_application_error(-20006,'Snapshot already closed'); END IF;
END;
/
CREATE OR REPLACE TRIGGER ax_result BEFORE UPDATE OR DELETE ON match_results
BEGIN raise_application_error(-20007,'Append a revision'); END;
/
CREATE OR REPLACE TRIGGER ax_history BEFORE UPDATE OR DELETE ON game_history
BEGIN raise_application_error(-20008,'Immutable scores'); END;
/
CREATE OR REPLACE TRIGGER ax_audit BEFORE UPDATE OR DELETE ON audit_events
BEGIN raise_application_error(-20009,'Immutable audit'); END;
/
CREATE OR REPLACE PACKAGE arena AS
 PROCEDURE confirm_registration(e NUMBER,r NUMBER,actor NUMBER,paid NUMBER,receipt VARCHAR2);
 PROCEDURE lock_and_seed(e NUMBER,actor NUMBER);
 PROCEDURE verify_result(mid NUMBER,author NUMBER,reviewer NUMBER,why VARCHAR2);
 PROCEDURE file_case(mid NUMBER,actor NUMBER,why VARCHAR2);
 PROCEDURE decide(cid NUMBER,reviewer NUMBER,decision VARCHAR2,why VARCHAR2);
 PROCEDURE finalize_match(mid NUMBER,actor NUMBER);
 PROCEDURE record_payout(e NUMBER,pos NUMBER,r NUMBER,actor NUMBER,receipt VARCHAR2);
END;
/
CREATE OR REPLACE PACKAGE BODY arena AS
 PROCEDURE require(ok BOOLEAN,msg VARCHAR2) IS
 BEGIN IF ok IS NULL OR NOT ok THEN raise_application_error(-20100,msg); END IF; END;
 PROCEDURE log_change(actor NUMBER,kind VARCHAR2,k NUMBER,op VARCHAR2) IS
 BEGIN INSERT INTO audit_events VALUES(ax_id.NEXTVAL,actor,kind,k,op,SYSTIMESTAMP,RAWTOHEX(SYS_GUID())); END;
 FUNCTION owned(e NUMBER,actor NUMBER) RETURN tournaments%ROWTYPE IS t tournaments%ROWTYPE;
 BEGIN
  SELECT * INTO t FROM tournaments WHERE tournament_id=e FOR UPDATE;
  require(t.organiser_id=actor,'Wrong owner');
  RETURN t;
 END;
 PROCEDURE confirm_registration(e NUMBER,r NUMBER,actor NUMBER,paid NUMBER,receipt VARCHAR2) IS
  t tournaments%ROWTYPE; a registrations%ROWTYPE; c competitors%ROWTYPE; n NUMBER; caps NUMBER;
 BEGIN
  SAVEPOINT ax_confirm;
  t:=owned(e,actor);
  SELECT * INTO a FROM registrations WHERE tournament_id=e AND registration_id=r FOR UPDATE;
  require(a.fee_snapshot=paid AND paid=t.entry_fee,'Fee mismatch');
  IF a.status='CONFIRMED' THEN
   SELECT COUNT(*) INTO n FROM payments WHERE registration_id=r AND reference=receipt AND status='CONFIRMED';
   require(n=1 OR paid=0,'Conflicting retry'); RETURN;
  END IF;
  require(t.status='OPEN' AND SYSTIMESTAMP<t.deadline AND a.status='PENDING','Registration closed');
  SELECT COUNT(*) INTO n FROM registrations WHERE tournament_id=e AND status='CONFIRMED';
  require(n<t.capacity,'Full');
  SELECT * INTO c FROM competitors WHERE competitor_id=a.competitor_id;
  IF t.entry_type='TEAM' THEN
   SELECT team_id INTO n FROM teams WHERE team_id=c.team_id AND status='ACTIVE' FOR UPDATE;
   INSERT INTO registered_roster SELECT r,e,player_id,member_role FROM roster_memberships
    WHERE team_id=c.team_id AND joined_at<=SYSTIMESTAMP AND left_at IS NULL;
  ELSE
   require(c.player_id IS NOT NULL,'Solo only');
   INSERT INTO registered_roster VALUES(r,e,c.player_id,'SOLO');
  END IF;
  SELECT COUNT(*),COUNT(CASE WHEN member_role IN ('CAPTAIN','SOLO') THEN 1 END) INTO n,caps
   FROM registered_roster WHERE registration_id=r;
  require(n=t.roster_size AND caps=1,'Invalid lineup');
  SELECT COUNT(*) INTO n FROM registered_roster rr JOIN users u ON u.user_id=rr.player_id
   WHERE rr.registration_id=r AND (u.status<>'ACTIVE' OR EXISTS(SELECT 1 FROM player_bans b
    WHERE b.player_id=rr.player_id AND b.start_at<=SYSTIMESTAMP AND (b.end_at IS NULL OR b.end_at>SYSTIMESTAMP)));
  require(n=0,'Ineligible player');
  IF paid>0 THEN
   UPDATE payments SET status='CONFIRMED',recorded_at=SYSTIMESTAMP WHERE reference=receipt AND registration_id=r AND amount=paid AND status='PENDING';
   IF SQL%ROWCOUNT=0 THEN INSERT INTO payments VALUES(ax_id.NEXTVAL,r,paid,'BANK',receipt,'CONFIRMED',SYSTIMESTAMP); END IF;
  END IF;
  UPDATE registrations SET status='CONFIRMED' WHERE registration_id=r;
  log_change(actor,'ENTRY',r,'CONFIRM');
 EXCEPTION WHEN OTHERS THEN ROLLBACK TO ax_confirm; RAISE;
 END;
 PROCEDURE lock_and_seed(e NUMBER,actor NUMBER) IS
  TYPE ids IS TABLE OF NUMBER INDEX BY PLS_INTEGER;
  entries ids; games ids; t tournaments%ROWTYPE; size_n NUMBER:=2; st NUMBER; a NUMBER; b NUMBER; rd NUMBER:=1;
 BEGIN
  SAVEPOINT ax_seed;
  t:=owned(e,actor);
  require(t.status='OPEN' AND t.deadline<=SYSTIMESTAMP AND t.format='SINGLE_ELIM','Cannot seed');
  SELECT registration_id BULK COLLECT INTO entries FROM registrations WHERE tournament_id=e AND status='CONFIRMED' ORDER BY registration_id;
  require(entries.COUNT BETWEEN 2 AND t.capacity,'Invalid field');
  WHILE size_n<entries.COUNT LOOP size_n:=size_n*2; END LOOP;
  st:=ax_id.NEXTVAL;
  INSERT INTO stages VALUES(st,e,'Playoffs',1,t.format);
  FOR i IN 1..size_n-1 LOOP games(i):=ax_id.NEXTVAL; END LOOP;
  FOR i IN REVERSE 1..size_n-1 LOOP
   rd:=1; WHILE i*POWER(2,rd)<size_n LOOP rd:=rd+1; END LOOP;
   INSERT INTO matches(match_id,stage_id,round_no,scheduled_at,best_of,status)
    VALUES(games(i),st,rd,t.start_at+NUMTODSINTERVAL(3*(rd-1),'HOUR'),3,'SCHEDULED');
   a:=NULL; b:=NULL;
   IF i>=size_n/2 THEN
    a:=entries(i-size_n/2+1);
    IF entries.EXISTS(i+1) THEN b:=entries(i+1); END IF;
   END IF;
   INSERT INTO match_participants VALUES(games(i),1,a,NULL);
   INSERT INTO match_participants VALUES(games(i),2,b,NULL);
   IF a IS NOT NULL AND b IS NULL THEN UPDATE matches SET status='BYE' WHERE match_id=games(i); END IF;
   IF i<size_n/2 THEN
    FOR j IN 0..1 LOOP
     INSERT INTO bracket_links VALUES(games(2*i+j),games(i),j+1);
     UPDATE match_participants SET registration_id=(SELECT p.registration_id FROM match_participants p JOIN matches m ON p.match_id=m.match_id
      WHERE p.match_id=games(2*i+j) AND p.slot_no=1 AND m.status='BYE') WHERE match_id=games(i) AND slot_no=j+1;
    END LOOP;
   END IF;
  END LOOP;
  UPDATE tournaments SET status='IN_PROGRESS' WHERE tournament_id=e;
  log_change(actor,'EVENT',e,'LOCK_AND_SEED');
 EXCEPTION WHEN OTHERS THEN ROLLBACK TO ax_seed; RAISE;
 END;
 PROCEDURE independent_ref(mid NUMBER,who NUMBER,needed NUMBER) IS n NUMBER;
 BEGIN
  SELECT COUNT(*) INTO n FROM referee_assignments WHERE match_id=mid AND referee_id=who;
  require(n=needed,'Referee assignment conflict');
  SELECT COUNT(*) INTO n FROM match_participants p JOIN registered_roster rr ON rr.registration_id=p.registration_id
   WHERE p.match_id=mid AND rr.player_id=who;
  require(n=0,'Player conflict');
 END;
 PROCEDURE verify_result(mid NUMBER,author NUMBER,reviewer NUMBER,why VARCHAR2) IS
  m matches%ROWTYPE; n NUMBER; wins NUMBER:=0; losses NUMBER:=0; goal NUMBER; rid NUMBER; rev NUMBER; winner NUMBER;
  stamp TIMESTAMP WITH TIME ZONE:=SYSTIMESTAMP;
 BEGIN
  SAVEPOINT ax_verify;
  SELECT * INTO m FROM matches WHERE match_id=mid FOR UPDATE;
  require(m.status IN ('SCHEDULED','CHECKED_IN','RESULT_SUBMITTED') AND author<>reviewer,'Invalid review');
  independent_ref(mid,author,1); independent_ref(mid,reviewer,1);
  SELECT COUNT(*) INTO n FROM match_participants WHERE match_id=mid AND registration_id IS NOT NULL AND checked_in_at IS NOT NULL;
  require(n=2,'Both must check in');
  goal:=(m.best_of+1)/2;
  FOR g IN (SELECT * FROM match_games WHERE match_id=mid ORDER BY game_no) LOOP
   require(g.game_no=wins+losses+1 AND GREATEST(wins,losses)<goal,'Extra or missing game');
   IF g.score_a>g.score_b THEN wins:=wins+1; ELSE losses:=losses+1; END IF;
  END LOOP;
  require(GREATEST(wins,losses)=goal,'Incomplete series');
  SELECT registration_id INTO winner FROM match_participants WHERE match_id=mid AND slot_no=CASE WHEN wins>losses THEN 1 ELSE 2 END;
  SELECT NVL(MAX(revision_no),0)+1 INTO rev FROM match_results WHERE match_id=mid;
  rid:=ax_id.NEXTVAL;
  INSERT INTO match_results VALUES(rid,mid,rev,winner,author,reviewer,why,stamp);
  INSERT INTO game_history SELECT rid,game_no,score_a,score_b FROM match_games WHERE match_id=mid;
  UPDATE matches SET status='VERIFIED_PENDING_WINDOW',verified_at=stamp,dispute_deadline=stamp+INTERVAL '30' MINUTE WHERE match_id=mid;
  log_change(reviewer,'MATCH',mid,'VERIFY');
 EXCEPTION WHEN OTHERS THEN ROLLBACK TO ax_verify; RAISE;
 END;
 PROCEDURE file_case(mid NUMBER,actor NUMBER,why VARCHAR2) IS m matches%ROWTYPE; n NUMBER; rid NUMBER;
 BEGIN
  SAVEPOINT ax_case;
  SELECT * INTO m FROM matches WHERE match_id=mid FOR UPDATE;
  require(m.status='VERIFIED_PENDING_WINDOW' AND SYSTIMESTAMP<m.dispute_deadline,'Window closed or case open');
  SELECT COUNT(*) INTO n FROM match_participants p JOIN registered_roster rr ON rr.registration_id=p.registration_id
   WHERE p.match_id=mid AND rr.player_id=actor AND rr.member_role IN ('CAPTAIN','SOLO');
  require(n=1,'Not affected');
  SELECT result_id INTO rid FROM match_results WHERE match_id=mid ORDER BY revision_no DESC FETCH FIRST 1 ROW ONLY;
  INSERT INTO disputes VALUES(ax_id.NEXTVAL,mid,rid,actor,why,'OPEN',SYSTIMESTAMP);
  UPDATE matches SET status='DISPUTED' WHERE match_id=mid;
  log_change(actor,'MATCH',mid,'DISPUTE');
 EXCEPTION WHEN OTHERS THEN ROLLBACK TO ax_case; RAISE;
 END;
 PROCEDURE decide(cid NUMBER,reviewer NUMBER,decision VARCHAR2,why VARCHAR2) IS mid NUMBER; n NUMBER;
 BEGIN
  SAVEPOINT ax_decide;
  SELECT match_id INTO mid FROM disputes WHERE dispute_id=cid AND status<>'RESOLVED' FOR UPDATE;
  SELECT match_id INTO n FROM matches WHERE match_id=mid AND status='DISPUTED' FOR UPDATE;
  independent_ref(mid,reviewer,0);
  INSERT INTO dispute_decisions VALUES(ax_id.NEXTVAL,cid,reviewer,decision,why,SYSTIMESTAMP);
  UPDATE disputes SET status='RESOLVED' WHERE dispute_id=cid;
  IF decision='UPHOLD' THEN UPDATE matches SET status='VERIFIED_PENDING_WINDOW' WHERE match_id=mid;
  ELSE
   UPDATE matches SET status='SCHEDULED',verified_at=NULL,dispute_deadline=NULL WHERE match_id=mid;
   DELETE FROM match_games WHERE match_id=mid;
  END IF;
  log_change(reviewer,'CASE',cid,decision);
 EXCEPTION WHEN OTHERS THEN ROLLBACK TO ax_decide; RAISE;
 END;
 PROCEDURE finalize_match(mid NUMBER,actor NUMBER) IS
  e NUMBER; t tournaments%ROWTYPE; m matches%ROWTYPE; n NUMBER; res match_results%ROWTYPE;
 BEGIN
  SAVEPOINT ax_final;
  SELECT s.tournament_id INTO e FROM stages s JOIN matches x ON x.stage_id=s.stage_id WHERE x.match_id=mid;
  t:=owned(e,actor);
  SELECT * INTO m FROM matches WHERE match_id=mid FOR UPDATE;
  IF m.status='FINALIZED' THEN RETURN; END IF;
  require(t.status='IN_PROGRESS' AND m.status='VERIFIED_PENDING_WINDOW' AND SYSTIMESTAMP>=m.dispute_deadline,'Not finalizable');
  SELECT COUNT(*) INTO n FROM disputes WHERE match_id=mid AND status<>'RESOLVED';
  require(n=0,'Outstanding case');
  SELECT * INTO res FROM match_results WHERE match_id=mid ORDER BY revision_no DESC FETCH FIRST 1 ROW ONLY;
  UPDATE matches SET status='FINALIZED',final_result_id=res.result_id WHERE match_id=mid;
  FOR link IN (SELECT * FROM bracket_links WHERE source_match_id=mid) LOOP
   UPDATE match_participants SET registration_id=res.winner_registration_id WHERE match_id=link.target_match_id AND slot_no=link.target_slot AND registration_id IS NULL;
   require(SQL%ROWCOUNT=1,'Occupied slot');
  END LOOP;
  SELECT COUNT(*) INTO n FROM stages s JOIN matches x ON x.stage_id=s.stage_id WHERE s.tournament_id=e AND x.status NOT IN ('FINALIZED','BYE');
  IF n=0 AND t.format='SINGLE_ELIM' THEN
   SELECT COUNT(*) INTO n FROM stages s JOIN matches x ON x.stage_id=s.stage_id WHERE s.tournament_id=e
    AND NOT EXISTS(SELECT 1 FROM bracket_links b WHERE b.source_match_id=x.match_id);
   require(n=1,'Invalid final');
   UPDATE registrations SET placement=CASE WHEN registration_id=res.winner_registration_id THEN 1 ELSE 2 END
    WHERE registration_id IN (SELECT registration_id FROM match_participants WHERE match_id=mid);
   UPDATE tournaments SET status='COMPLETED' WHERE tournament_id=e;
  END IF;
  log_change(actor,'MATCH',mid,'FINALIZE');
 EXCEPTION WHEN OTHERS THEN ROLLBACK TO ax_final; RAISE;
 END;
 PROCEDURE record_payout(e NUMBER,pos NUMBER,r NUMBER,actor NUMBER,receipt VARCHAR2) IS t tournaments%ROWTYPE; n NUMBER;
 BEGIN
  SAVEPOINT ax_pay;
  t:=owned(e,actor);
  require(t.status='COMPLETED','Event incomplete');
  SELECT COUNT(*) INTO n FROM disputes d JOIN matches m ON m.match_id=d.match_id JOIN stages s ON s.stage_id=m.stage_id
   WHERE s.tournament_id=e AND d.status<>'RESOLVED';
  require(n=0,'Unresolved dispute');
  INSERT INTO prize_payouts SELECT ax_id.NEXTVAL,e,pos,r,amount,receipt,'RECORDED' FROM prize_allocations WHERE tournament_id=e AND placement=pos;
  require(SQL%ROWCOUNT=1,'Unknown allocation');
  SELECT COUNT(*) INTO n FROM prize_allocations a WHERE a.tournament_id=e AND NOT EXISTS
   (SELECT 1 FROM prize_payouts p WHERE p.tournament_id=e AND p.placement=a.placement);
  IF n=0 THEN UPDATE tournaments SET status='SETTLED' WHERE tournament_id=e; END IF;
  log_change(actor,'ENTRY',r,'PAYOUT');
 EXCEPTION WHEN OTHERS THEN ROLLBACK TO ax_pay; RAISE;
 END;
END arena;
/
