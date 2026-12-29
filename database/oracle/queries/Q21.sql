SELECT d.dispute_id,d.reason,u.display_name,k.outcome,k.decided_at
FROM disputes d
LEFT JOIN dispute_decisions k ON k.dispute_id=d.dispute_id
LEFT JOIN users u ON u.user_id=k.referee_id;
