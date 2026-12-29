CREATE INDEX ax_discovery ON tournaments(status,deadline);
CREATE INDEX ax_capacity ON registrations(tournament_id,status);
CREATE INDEX ax_rounds ON matches(stage_id,status);
CREATE INDEX ax_cases ON disputes(match_id,status);
CREATE INDEX ax_ledger ON payments(registration_id,status);
