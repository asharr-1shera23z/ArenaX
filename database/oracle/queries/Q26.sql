SELECT name,entry_fee
FROM tournaments
WHERE entry_fee>(SELECT AVG(entry_fee)
FROM tournaments);
