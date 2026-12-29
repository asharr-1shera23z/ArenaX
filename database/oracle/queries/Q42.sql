SELECT p.reference,p.amount,'FEE' kind
FROM payments p
WHERE p.status='CONFIRMED'
UNION ALL SELECT reference,price,'TICKET'
FROM tickets
WHERE status='SOLD';
