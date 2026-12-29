SELECT v.*,gross-refunded+ticket_sales-paid_out balance
FROM v_tournament_revenue v;
