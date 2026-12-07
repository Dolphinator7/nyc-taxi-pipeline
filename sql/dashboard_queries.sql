-- Trips and average fare per day
SELECT pickup_at::date AS day, count(*) AS trips, round(avg(fare_amount), 2) AS avg_fare
FROM yellow_taxi_trips
GROUP BY 1
ORDER BY 1;

-- Revenue, tips and average distance per month
SELECT source_month,
       sum(total_amount) AS revenue,
       sum(tip_amount) AS tips,
       round(avg(trip_distance), 2) AS avg_distance
FROM yellow_taxi_trips
GROUP BY 1
ORDER BY 1;

-- Top 10 pickup zones
SELECT pickup_zone_id, count(*) AS trips
FROM yellow_taxi_trips
GROUP BY 1
ORDER BY trips DESC
LIMIT 10;
