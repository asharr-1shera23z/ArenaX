-- ArenaX 1.0. Fresh personal schema only. UTC timestamps, PKR.
CREATE TABLE users (
 user_id NUMBER(10) PRIMARY KEY,
 email VARCHAR2(200) NOT NULL UNIQUE CHECK(email=LOWER(email)),
 password_hash VARCHAR2(255),
 display_name VARCHAR2(80) NOT NULL,
 status VARCHAR2(12) DEFAULT 'ACTIVE' NOT NULL CHECK(status IN ('ACTIVE','DISABLED')),
 created_at TIMESTAMP WITH TIME ZONE DEFAULT SYSTIMESTAMP NOT NULL
);
CREATE TABLE roles (
 role_id NUMBER(10) PRIMARY KEY,
 role_name VARCHAR2(30) NOT NULL UNIQUE
);
CREATE TABLE user_roles (
 user_id NUMBER(10) REFERENCES users,
 role_id NUMBER(10) REFERENCES roles,
 PRIMARY KEY(user_id,role_id)
);
CREATE TABLE players (
 player_id NUMBER(10) PRIMARY KEY REFERENCES users,
 gamer_tag VARCHAR2(50) NOT NULL UNIQUE CHECK(gamer_tag=LOWER(gamer_tag)),
 birth_date DATE
);
CREATE TABLE organisers (
 user_id NUMBER(10) PRIMARY KEY REFERENCES users,
 organization_name VARCHAR2(90) NOT NULL
);
CREATE TABLE referees (
 user_id NUMBER(10) PRIMARY KEY REFERENCES users,
 certification VARCHAR2(80) NOT NULL
);
CREATE TABLE teams (
 team_id NUMBER(10) PRIMARY KEY,
 name VARCHAR2(90) NOT NULL UNIQUE,
 created_by NUMBER(10) NOT NULL REFERENCES users,
 status VARCHAR2(10) DEFAULT 'DRAFT' NOT NULL CHECK(status IN ('DRAFT','ACTIVE','RETIRED'))
);
CREATE TABLE roster_memberships (
 membership_id NUMBER(10) PRIMARY KEY,
 team_id NUMBER(10) NOT NULL REFERENCES teams,
 player_id NUMBER(10) NOT NULL REFERENCES players,
 member_role VARCHAR2(10) NOT NULL CHECK(member_role IN ('CAPTAIN','MEMBER')),
 joined_at TIMESTAMP WITH TIME ZONE NOT NULL,
 left_at TIMESTAMP WITH TIME ZONE,
 CHECK(left_at>joined_at)
);
CREATE UNIQUE INDEX uq_active_pair ON roster_memberships(CASE WHEN left_at IS NULL THEN team_id END,CASE WHEN left_at IS NULL THEN player_id END);
CREATE UNIQUE INDEX uq_captain ON roster_memberships(CASE WHEN left_at IS NULL AND member_role='CAPTAIN' THEN team_id END);
CREATE TABLE player_bans (
 ban_id NUMBER(10) PRIMARY KEY,
 player_id NUMBER(10) NOT NULL REFERENCES players,
 start_at TIMESTAMP WITH TIME ZONE NOT NULL,
 end_at TIMESTAMP WITH TIME ZONE,
 reason VARCHAR2(200) NOT NULL,
 CHECK(end_at>start_at)
);
CREATE TABLE competitors (
 competitor_id NUMBER(10) PRIMARY KEY,
 player_id NUMBER(10) UNIQUE REFERENCES players,
 team_id NUMBER(10) UNIQUE REFERENCES teams,
 CHECK((player_id IS NULL AND team_id IS NOT NULL) OR (team_id IS NULL AND player_id IS NOT NULL))
);
CREATE TABLE game_titles (
 title_id NUMBER(10) PRIMARY KEY,
 name VARCHAR2(90) NOT NULL UNIQUE,
 publisher VARCHAR2(80)
);
CREATE TABLE venues (
 venue_id NUMBER(10) PRIMARY KEY,
 name VARCHAR2(90) NOT NULL,
 city VARCHAR2(60) NOT NULL,
 capacity NUMBER(6) NOT NULL CHECK(capacity>0)
);
CREATE TABLE tournaments (
 tournament_id NUMBER(10) PRIMARY KEY,
 organiser_id NUMBER(10) NOT NULL REFERENCES organisers,
 title_id NUMBER(10) NOT NULL REFERENCES game_titles,
 name VARCHAR2(100) NOT NULL,
 format VARCHAR2(20) NOT NULL CHECK(format IN ('SINGLE_ELIM','LEAGUE')),
 entry_type VARCHAR2(5) NOT NULL CHECK(entry_type IN ('SOLO','TEAM')),
 modality VARCHAR2(6) NOT NULL CHECK(modality IN ('ONLINE','LAN')),
 platform VARCHAR2(80),
 venue_id NUMBER(10) REFERENCES venues,
 ticket_capacity NUMBER(6),
 capacity NUMBER(4) NOT NULL CHECK(capacity IN (2,4,8,16,32,64,128,256)),
 roster_size NUMBER(2) NOT NULL,
 entry_fee NUMBER(12,2) NOT NULL CHECK(entry_fee>=0),
 deadline TIMESTAMP WITH TIME ZONE NOT NULL,
 start_at TIMESTAMP WITH TIME ZONE NOT NULL,
 status VARCHAR2(16) DEFAULT 'DRAFT' NOT NULL CHECK(status IN ('DRAFT','OPEN','LOCKED','IN_PROGRESS','COMPLETED','SETTLED','CANCELLED')),
 CHECK(deadline<start_at),
 CHECK((entry_type='SOLO' AND roster_size=1) OR (entry_type='TEAM' AND roster_size>=2)),
 CHECK((modality='ONLINE' AND platform IS NOT NULL AND venue_id IS NULL AND ticket_capacity IS NULL) OR (modality='LAN' AND platform IS NULL AND venue_id IS NOT NULL AND ticket_capacity IS NOT NULL AND ticket_capacity>=0))
);
CREATE TABLE registrations (
 registration_id NUMBER(10) PRIMARY KEY,
 tournament_id NUMBER(10) NOT NULL REFERENCES tournaments,
 competitor_id NUMBER(10) NOT NULL REFERENCES competitors,
 fee_snapshot NUMBER(12,2) NOT NULL CHECK(fee_snapshot>=0),
 status VARCHAR2(16) DEFAULT 'PENDING' NOT NULL CHECK(status IN ('PENDING','CONFIRMED','WITHDRAWN','DISQUALIFIED')),
 registered_at TIMESTAMP WITH TIME ZONE DEFAULT SYSTIMESTAMP NOT NULL,
 placement NUMBER(4) CHECK(placement>0),
 UNIQUE(tournament_id,competitor_id),
 UNIQUE(registration_id,tournament_id),
 UNIQUE(registration_id,tournament_id,placement)
);
CREATE UNIQUE INDEX uq_registration_placement
ON registrations (
    CASE WHEN placement IS NOT NULL THEN tournament_id END,
    CASE WHEN placement IS NOT NULL THEN placement END
);
CREATE TABLE registered_roster (
 registration_id NUMBER(10) NOT NULL,
 tournament_id NUMBER(10) NOT NULL,
 player_id NUMBER(10) NOT NULL REFERENCES players,
 member_role VARCHAR2(10) NOT NULL CHECK(member_role IN ('SOLO','CAPTAIN','MEMBER')),
 PRIMARY KEY(registration_id,player_id),
 UNIQUE(tournament_id,player_id),
 FOREIGN KEY(registration_id,tournament_id) REFERENCES registrations(registration_id,tournament_id)
);
CREATE TABLE payments (
 payment_id NUMBER(10) PRIMARY KEY,
 registration_id NUMBER(10) NOT NULL REFERENCES registrations,
 amount NUMBER(12,2) NOT NULL CHECK(amount>0),
 method VARCHAR2(30) NOT NULL,
 reference VARCHAR2(80) NOT NULL UNIQUE,
 status VARCHAR2(12) NOT NULL CHECK(status IN ('PENDING','CONFIRMED','FAILED')),
 recorded_at TIMESTAMP WITH TIME ZONE NOT NULL
);
CREATE UNIQUE INDEX uq_paid ON payments(CASE WHEN status='CONFIRMED' THEN registration_id END);
CREATE TABLE stages (
 stage_id NUMBER(10) PRIMARY KEY,
 tournament_id NUMBER(10) NOT NULL REFERENCES tournaments,
 name VARCHAR2(80) NOT NULL,
 stage_order NUMBER(3) NOT NULL CHECK(stage_order>0),
 format VARCHAR2(20) NOT NULL CHECK(format IN ('SINGLE_ELIM','LEAGUE')),
 UNIQUE(tournament_id,stage_order)
);
CREATE TABLE matches (
 match_id NUMBER(10) PRIMARY KEY,
 stage_id NUMBER(10) NOT NULL REFERENCES stages,
 round_no NUMBER(3) NOT NULL CHECK(round_no>0),
 scheduled_at TIMESTAMP WITH TIME ZONE NOT NULL,
 best_of NUMBER(1) NOT NULL CHECK(best_of IN (1,3,5,7)),
 status VARCHAR2(25) NOT NULL CHECK(status IN ('SCHEDULED','CHECKED_IN','RESULT_SUBMITTED','VERIFIED_PENDING_WINDOW','DISPUTED','FINALIZED','BYE')),
 verified_at TIMESTAMP WITH TIME ZONE,
 dispute_deadline TIMESTAMP WITH TIME ZONE,
 final_result_id NUMBER(10),
 CHECK((status='FINALIZED' AND final_result_id IS NOT NULL) OR (status<>'FINALIZED' AND final_result_id IS NULL)),
 CHECK(dispute_deadline>verified_at)
);
CREATE TABLE match_participants (
 match_id NUMBER(10) REFERENCES matches,
 slot_no NUMBER(1) CHECK(slot_no IN (1,2)),
 registration_id NUMBER(10) REFERENCES registrations,
 checked_in_at TIMESTAMP WITH TIME ZONE,
 occupied_match_id NUMBER(10) INVISIBLE GENERATED ALWAYS AS (CASE WHEN registration_id IS NOT NULL THEN match_id END) VIRTUAL,
 PRIMARY KEY(match_id,slot_no),
 CONSTRAINT uq_occupied_slot UNIQUE(registration_id,occupied_match_id)
);
CREATE TABLE bracket_links (
 source_match_id NUMBER(10) PRIMARY KEY REFERENCES matches,
 target_match_id NUMBER(10) NOT NULL,
 target_slot NUMBER(1) NOT NULL,
 UNIQUE(target_match_id,target_slot),
 FOREIGN KEY(target_match_id,target_slot) REFERENCES match_participants(match_id,slot_no),
 CHECK(source_match_id<>target_match_id)
);
CREATE TABLE referee_assignments (
 match_id NUMBER(10) REFERENCES matches,
 referee_id NUMBER(10) REFERENCES referees,
 assigned_at TIMESTAMP WITH TIME ZONE NOT NULL,
 PRIMARY KEY(match_id,referee_id)
);
CREATE TABLE match_games (
 match_id NUMBER(10) REFERENCES matches,
 game_no NUMBER(1) CHECK(game_no>0),
 score_a NUMBER(5) NOT NULL CHECK(score_a>=0),
 score_b NUMBER(5) NOT NULL CHECK(score_b>=0),
 PRIMARY KEY(match_id,game_no),
 CHECK(score_a<>score_b)
);
CREATE TABLE match_results (
 result_id NUMBER(10) PRIMARY KEY,
 match_id NUMBER(10) NOT NULL REFERENCES matches,
 revision_no NUMBER(5) NOT NULL CHECK(revision_no>0),
 winner_registration_id NUMBER(10) NOT NULL,
 submitted_by NUMBER(10) NOT NULL,
 verified_by NUMBER(10) NOT NULL,
 reason VARCHAR2(300) NOT NULL,
 created_at TIMESTAMP WITH TIME ZONE NOT NULL,
 UNIQUE(match_id,revision_no),
 UNIQUE(match_id,result_id),
 CONSTRAINT fk_winner_slot FOREIGN KEY(winner_registration_id,match_id) REFERENCES match_participants(registration_id,occupied_match_id),
 FOREIGN KEY(match_id,submitted_by) REFERENCES referee_assignments(match_id,referee_id),
 FOREIGN KEY(match_id,verified_by) REFERENCES referee_assignments(match_id,referee_id)
);
ALTER TABLE matches ADD FOREIGN KEY(match_id,final_result_id) REFERENCES match_results(match_id,result_id);
CREATE TABLE game_history (
 result_id NUMBER(10) REFERENCES match_results,
 game_no NUMBER(1) CHECK(game_no>0),
 score_a NUMBER(5) NOT NULL CHECK(score_a>=0),
 score_b NUMBER(5) NOT NULL CHECK(score_b>=0),
 PRIMARY KEY(result_id,game_no),
 CHECK(score_a<>score_b)
);
CREATE TABLE disputes (
 dispute_id NUMBER(10) PRIMARY KEY,
 match_id NUMBER(10) NOT NULL,
 result_id NUMBER(10) NOT NULL,
 raised_by NUMBER(10) NOT NULL REFERENCES players,
 reason VARCHAR2(300) NOT NULL,
 status VARCHAR2(15) NOT NULL CHECK(status IN ('OPEN','UNDER_REVIEW','RESOLVED')),
 created_at TIMESTAMP WITH TIME ZONE NOT NULL,
 FOREIGN KEY(match_id,result_id) REFERENCES match_results(match_id,result_id)
);
CREATE TABLE dispute_decisions (
 decision_id NUMBER(10) PRIMARY KEY,
 dispute_id NUMBER(10) NOT NULL UNIQUE REFERENCES disputes,
 referee_id NUMBER(10) NOT NULL REFERENCES referees,
 outcome VARCHAR2(12) NOT NULL CHECK(outcome IN ('UPHOLD','CORRECT','REPLAY')),
 notes VARCHAR2(300) NOT NULL,
 decided_at TIMESTAMP WITH TIME ZONE NOT NULL
);
CREATE TABLE incident_reports (
 incident_id NUMBER(10) PRIMARY KEY,
 referee_id NUMBER(10) NOT NULL,
 match_id NUMBER(10) NOT NULL,
 player_id NUMBER(10) NOT NULL REFERENCES players,
 incident_type VARCHAR2(50) NOT NULL,
 notes VARCHAR2(300),
 recorded_at TIMESTAMP WITH TIME ZONE NOT NULL,
 FOREIGN KEY(match_id,referee_id) REFERENCES referee_assignments(match_id,referee_id)
);
CREATE TABLE sponsors (
 sponsor_id NUMBER(10) PRIMARY KEY,
 name VARCHAR2(90) NOT NULL
);
CREATE TABLE sponsor_users (
 sponsor_id NUMBER(10) REFERENCES sponsors,
 user_id NUMBER(10) REFERENCES users,
 PRIMARY KEY(sponsor_id,user_id)
);
CREATE TABLE sponsorships (
 sponsorship_id NUMBER(10) PRIMARY KEY,
 sponsor_id NUMBER(10) NOT NULL REFERENCES sponsors,
 registration_id NUMBER(10) NOT NULL REFERENCES registrations,
 amount NUMBER(12,2) NOT NULL CHECK(amount>0),
 recorded_at TIMESTAMP WITH TIME ZONE NOT NULL,
 status VARCHAR2(12) NOT NULL CHECK(status IN ('APPROVED','PENDING'))
);
CREATE TABLE refunds (
 refund_id NUMBER(10) PRIMARY KEY,
 payment_id NUMBER(10) NOT NULL REFERENCES payments,
 amount NUMBER(12,2) NOT NULL CHECK(amount>0),
 reason VARCHAR2(120) NOT NULL,
 reference VARCHAR2(80) NOT NULL UNIQUE,
 status VARCHAR2(12) NOT NULL CHECK(status IN ('PENDING','RECORDED')),
 recorded_at TIMESTAMP WITH TIME ZONE NOT NULL
);
CREATE TABLE tickets (
 ticket_id NUMBER(10) PRIMARY KEY,
 tournament_id NUMBER(10) NOT NULL REFERENCES tournaments,
 buyer_id NUMBER(10) NOT NULL REFERENCES users,
 price NUMBER(12,2) NOT NULL CHECK(price>=0),
 status VARCHAR2(12) NOT NULL CHECK(status IN ('SOLD','VOID')),
 reference VARCHAR2(80) NOT NULL UNIQUE
);
CREATE TABLE prize_allocations (
 tournament_id NUMBER(10) REFERENCES tournaments,
 placement NUMBER(4) CHECK(placement>0),
 amount NUMBER(12,2) NOT NULL CHECK(amount>0),
 PRIMARY KEY(tournament_id,placement),
 UNIQUE(tournament_id,placement,amount)
);
CREATE TABLE prize_payouts (
 payout_id NUMBER(10) PRIMARY KEY,
 tournament_id NUMBER(10) NOT NULL,
 placement NUMBER(4) NOT NULL,
 registration_id NUMBER(10) NOT NULL,
 amount NUMBER(12,2) NOT NULL,
 reference VARCHAR2(80) NOT NULL UNIQUE,
 status VARCHAR2(12) NOT NULL CHECK(status='RECORDED'),
 UNIQUE(tournament_id,placement),
 FOREIGN KEY(tournament_id,placement,amount) REFERENCES prize_allocations(tournament_id,placement,amount),
 FOREIGN KEY(registration_id,tournament_id,placement) REFERENCES registrations(registration_id,tournament_id,placement)
);
CREATE TABLE audit_events (
 event_id NUMBER(10) PRIMARY KEY,
 actor_id NUMBER(10) NOT NULL REFERENCES users,
 entity_type VARCHAR2(40) NOT NULL,
 entity_id NUMBER(10) NOT NULL,
 action_name VARCHAR2(40) NOT NULL,
 occurred_at TIMESTAMP WITH TIME ZONE NOT NULL,
 correlation_id VARCHAR2(80) NOT NULL
);
CREATE SEQUENCE ax_id START WITH 1000000 NOCYCLE;
