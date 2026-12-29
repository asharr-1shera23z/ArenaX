-- Run on a dedicated, freshly seeded Oracle schema. All changes roll back.
DECLARE
    other_registration NUMBER;
    unplaced NUMBER;
BEGIN
    SAVEPOINT placement_regression;
    SELECT COUNT(*) INTO unplaced FROM registrations
    WHERE tournament_id = 56 AND registration_id IN (561, 562) AND placement IS NULL;
    IF unplaced <> 2 THEN
        raise_application_error(-20981, 'Expected two unplaced event 56 fixtures');
    END IF;
    SELECT MIN(r.registration_id) INTO other_registration
    FROM registrations r
    WHERE r.tournament_id <> 56 AND r.placement IS NULL
      AND NOT EXISTS (
          SELECT 1 FROM registrations ranked
          WHERE ranked.tournament_id = r.tournament_id AND ranked.placement = 9999
      );
    IF other_registration IS NULL THEN
        raise_application_error(-20982, 'Expected an unplaced fixture in another tournament');
    END IF;
    UPDATE registrations SET placement = 9999 WHERE registration_id = 561;
    BEGIN
        UPDATE registrations SET placement = 9999 WHERE registration_id = 562;
        raise_application_error(-20983, 'Duplicate placement unexpectedly accepted');
    EXCEPTION
        WHEN DUP_VAL_ON_INDEX THEN NULL;
    END;
    UPDATE registrations SET placement = 9999 WHERE registration_id = other_registration;
    ROLLBACK TO placement_regression;
EXCEPTION
    WHEN OTHERS THEN ROLLBACK TO placement_regression; RAISE;
END;
/
SELECT 'PASS: NULL placements, same-event uniqueness and cross-event reuse' result FROM dual;
