SELECT p.reference,p.amount,f.reference rebate,f.amount returned
FROM payments p
LEFT JOIN refunds f ON f.payment_id=p.payment_id;
