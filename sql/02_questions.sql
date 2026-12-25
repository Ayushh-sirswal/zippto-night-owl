-- Q1
SELECT count(*) AS delivered_orders FROM orders;
-- Q2
SELECT city, round(sum(gmv),2) gmv, round(sum(refund),2) refunds, round(sum(gmv-refund),2) net_gmv
FROM orders WHERE since_launch GROUP BY 1 ORDER BY net_gmv DESC;
-- Q3
SELECT count(*) FILTER (night) night_orders, count(*) orders, round(100.0*count(*) FILTER
  (night)/count(*),2) pct FROM orders WHERE since_launch;
-- Q4
SELECT night, round(avg(gmv),2) aov FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
-- Q5
SELECT night, round(100*avg(CASE WHEN mins<=promised THEN 1 ELSE 0 END),2) on_time_pct FROM orders WHERE
  since_launch GROUP BY 1 ORDER BY 1 DESC;
-- Q6 (store-night cost includes empty store-nights)
WITH x AS (SELECT night, count(*) n, sum(net_rev-rider_cost-pack) pre FROM econ WHERE since_launch GROUP BY 1)
SELECT night, n, round((pre - CASE WHEN night THEN (SELECT sum(cost) FROM store_nights) ELSE 0 END)/n,2)
  cm_per_order FROM x ORDER BY night DESC;
-- Q7
WITH x AS (SELECT city, count(*) n, sum(net_rev-rider_cost-pack) pre FROM econ WHERE since_launch AND
  night GROUP BY 1),
f AS (SELECT city, sum(cost) cost FROM store_nights GROUP BY 1)
SELECT city, n, round((pre-cost)/n,2) cm_per_night_order FROM x JOIN f USING(city) ORDER BY 3;
-- Q8
WITH c AS (SELECT customer_id, count(*) n FROM orders WHERE night AND since_launch GROUP BY 1)
SELECT count(*) night_customers, count(*) FILTER (n>=2) repeaters, round(100.0*count(*) FILTER
  (n>=2)/count(*),2) repeat_pct FROM c;
-- Q9
SELECT night, round(100*sum(refund)/sum(gmv),3) refund_rate_pct FROM orders WHERE since_launch GROUP BY 1
  ORDER BY 1 DESC;
-- Q10
SELECT (SELECT count(*) FROM std)-(SELECT count(*) FROM dedup) AS duplicate_rows_removed;
-- Q11
SELECT count(*) AS raw_utc_rows FROM raw WHERE created_at LIKE '%Z';
-- Q12
WITH u AS (SELECT a.customer_id, a.experiment_group grp, count(o.order_id) n FROM assign a
 LEFT JOIN orders o ON o.customer_id=a.customer_id AND o.night AND o.since_launch GROUP BY 1,2),
g AS (SELECT grp, count(*) users, sum(n) night_orders, avg(n) per_user FROM u GROUP BY 1)
SELECT *, round(100*(per_user/(SELECT per_user FROM g WHERE grp='control')-1),2) lift_pct FROM g ORDER BY grp;
