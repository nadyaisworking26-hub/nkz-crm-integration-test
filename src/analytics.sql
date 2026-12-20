-- :report_date is the business-local date (Europe/Moscow in this task).
WITH ranked_deposits AS (
 SELECT booking_id, business_date,
        ROW_NUMBER() OVER (PARTITION BY booking_id ORDER BY paid_at, payment_id) AS rn
 FROM payments WHERE payment_kind='deposit'
), first_deposits AS (
 SELECT booking_id, business_date FROM ranked_deposits WHERE rn=1
), apps AS (
 SELECT COUNT(*) AS n FROM applications WHERE business_date=:report_date
), deposits AS (
 SELECT COUNT(*) AS n FROM first_deposits WHERE business_date=:report_date
), nights AS (
 SELECT COALESCE(SUM(b.nights),0) AS n
 FROM bookings b JOIN first_deposits d ON d.booking_id=b.booking_id
 WHERE d.business_date=:report_date AND b.status='active'
)
SELECT :report_date AS report_date, apps.n AS unique_applications,
       deposits.n AS first_deposits, nights.n AS sold_house_nights
FROM apps CROSS JOIN deposits CROSS JOIN nights;
