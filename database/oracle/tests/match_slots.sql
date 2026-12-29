-- Synthetic match in the seeded league. Leave both the fixture and test rows untouched on exit.
DECLARE
    mid NUMBER := ax_id.NEXTVAL;
    rid NUMBER := ax_id.NEXTVAL;
    n NUMBER;
BEGIN
    SAVEPOINT slot_suite;
    INSERT INTO matches(match_id,stage_id,round_no,scheduled_at,best_of,status)
        SELECT mid,stage_id,99,SYSTIMESTAMP,1,'SCHEDULED' FROM matches WHERE match_id=556;
    IF SQL%ROWCOUNT <> 1 THEN
        raise_application_error(-20970,'Missing seeded match 556');
    END IF;
    INSERT INTO match_participants VALUES(mid,1,NULL,NULL);
    INSERT INTO match_participants VALUES(mid,2,NULL,NULL);
    SELECT COUNT(*) INTO n FROM match_participants
        WHERE match_id=mid AND occupied_match_id IS NULL;
    IF n <> 2 THEN raise_application_error(-20971,'Expected two empty slots'); END IF;

    UPDATE match_participants SET registration_id=552 WHERE match_id=mid AND slot_no=1;
    BEGIN
        UPDATE match_participants SET registration_id=552 WHERE match_id=mid AND slot_no=2;
        raise_application_error(-20972,'Duplicate competitor accepted');
    EXCEPTION WHEN DUP_VAL_ON_INDEX THEN NULL;
    END;
    INSERT INTO referee_assignments VALUES(mid,124,SYSTIMESTAMP);
    INSERT INTO referee_assignments VALUES(mid,125,SYSTIMESTAMP);
    BEGIN
        -- 553 is a participant of match 556, but has no slot in this match yet.
        INSERT INTO match_results VALUES(rid,mid,1,553,124,125,'Invalid winner',SYSTIMESTAMP);
        raise_application_error(-20973,'Winner from another match accepted');
    EXCEPTION WHEN OTHERS THEN
        IF SQLCODE <> -2291 OR INSTR(SQLERRM,'FK_WINNER_SLOT') = 0 THEN RAISE; END IF;
    END;
    UPDATE match_participants SET registration_id=553 WHERE match_id=mid AND slot_no=2;
    INSERT INTO match_results VALUES(rid,mid,1,553,124,125,'Assigned winner',SYSTIMESTAMP);
    BEGIN
        UPDATE match_participants SET registration_id=NULL WHERE match_id=mid AND slot_no=2;
        raise_application_error(-20974,'Winner removed from occupied slot');
    EXCEPTION WHEN OTHERS THEN
        IF SQLCODE <> -2292 OR INSTR(SQLERRM,'FK_WINNER_SLOT') = 0 THEN RAISE; END IF;
    END;
    ROLLBACK TO slot_suite;
EXCEPTION WHEN OTHERS THEN
    ROLLBACK TO slot_suite;
    RAISE;
END;
/
SELECT 'PASS: two empty slots, distinct entrants, same-match winner and parent protection' result FROM dual;
