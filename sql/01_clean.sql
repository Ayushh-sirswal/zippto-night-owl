-- IST conversion, city mapping, de-duplication, test removal
CREATE OR REPLACE TABLE raw AS SELECT * FROM read_csv('raw/orders.csv', header=true, all_varchar=true);
CREATE OR REPLACE TABLE stores AS SELECT * FROM read_csv('raw/stores.csv', header=true);
CREATE OR REPLACE TABLE assign AS SELECT * FROM read_csv('raw/experiment_assignment.csv', header=true);
CREATE OR REPLACE TABLE rider AS SELECT * FROM read_csv('raw/cost_rider_by_hour.csv', header=true);
CREATE OR REPLACE TABLE std AS
SELECT order_id, customer_id, store_id, rider_id, status, source_system, promo_code,
 CASE lower(trim(city)) WHEN 'mumbai' THEN 'Mumbai' WHEN 'bombay' THEN 'Mumbai'
  WHEN 'bengaluru' THEN 'Bengaluru' WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru'
  WHEN 'gurugram' THEN 'Gurugram' WHEN 'gurgaon' THEN 'Gurugram'
  WHEN 'hyderabad' THEN 'Hyderabad' WHEN 'hyd' THEN 'Hyderabad' END AS city,
 CAST(replace(replace(created_at,'T',' '),'Z','') AS TIMESTAMP)
  + CASE WHEN created_at LIKE '%Z' THEN INTERVAL 330 MINUTE ELSE INTERVAL 0 MINUTE END AS ts,
 CAST(gmv AS DOUBLE) gmv, CAST(discount AS DOUBLE) discount, CAST(delivery_fee AS DOUBLE) fee,
 CAST(promised_minutes AS INT) promised, TRY_CAST(delivered_minutes AS DOUBLE) mins,
 lower(is_test)='true' AS is_test
FROM raw;
CREATE OR REPLACE TABLE dedup AS SELECT * FROM std
 QUALIFY row_number() OVER (PARTITION BY order_id ORDER BY source_system, ts)=1;
CREATE OR REPLACE TABLE refunds AS SELECT regexp_replace(order_id,'-R$','') order_id, -sum(gmv) refund
 FROM dedup WHERE status='REFUNDED' AND NOT is_test GROUP BY 1;
-- one row per delivered order; refunds inherit the parent order's time
CREATE OR REPLACE TABLE orders AS
SELECT d.*, coalesce(r.refund,0) refund, hour(ts) hr, hour(ts)<4 AS night,
 ts>=TIMESTAMP '2026-09-28' AS since_launch, a.experiment_group grp,
 CAST(date_trunc('week',ts) AS DATE) AS week,
 CASE WHEN hour(ts)<4 THEN '00-04' WHEN hour(ts)<6 THEN '04-06' WHEN hour(ts)<22 THEN '06-22' ELSE '22-24' END band
FROM dedup d LEFT JOIN refunds r USING(order_id) LEFT JOIN assign a USING(customer_id)
WHERE status='DELIVERED' AND NOT is_test;
-- every night-enabled store x every night since launch (keeps empty nights)
CREATE OR REPLACE TABLE store_nights AS
SELECT s.store_id, s.city, CAST(g.d AS DATE) d, 2300.0 cost
FROM stores s, generate_series(TIMESTAMP '2026-09-28', (SELECT date_trunc('day',max(ts)) FROM orders), INTERVAL 1 DAY) g(d)
WHERE s.night_enabled;
CREATE OR REPLACE TABLE econ AS
WITH n AS (SELECT store_id, CAST(ts AS DATE) d, count(*) n FROM orders WHERE night AND since_launch GROUP BY 1,2)
SELECT o.*, 0.22*(gmv-discount)+o.fee AS net_rev, rider.rider_cost_per_order AS rider_cost, 7.0 AS pack,
 CASE WHEN night AND since_launch THEN 2300.0/n.n ELSE 0 END AS store_cost,
 0.22*(gmv-discount)+o.fee-rider.rider_cost_per_order-7.0
  - CASE WHEN night AND since_launch THEN 2300.0/n.n ELSE 0 END AS cm
FROM orders o JOIN rider ON rider.hour=o.hr
LEFT JOIN n ON n.store_id=o.store_id AND n.d=CAST(o.ts AS DATE);
