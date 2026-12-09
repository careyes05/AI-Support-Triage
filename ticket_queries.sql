-- Analysis queries for the ticket log
--
-- These run against a `support_tickets` table mirroring the Google Sheet
-- schema. Schema and seed data at the bottom of this file -- paste the whole
-- thing into db-fiddle.com (SQLite) to run the queries.


-- ============================================================
-- 1. Open urgent tickets -- the morning triage query
-- ============================================================
SELECT ticket_id, sender, subject, summary
FROM support_tickets
WHERE priority = 'urgent'
  AND status = 'Open'
ORDER BY created_at DESC;


-- ============================================================
-- 2. Ticket volume by category -- where the pain is
-- ============================================================
SELECT category, COUNT(*) AS ticket_count
FROM support_tickets
GROUP BY category
ORDER BY ticket_count DESC;


-- ============================================================
-- 3. Priority breakdown within each category
-- Tells you whether a category skews urgent -- a signal worth
-- bringing to a product team.
-- ============================================================
SELECT category, priority, COUNT(*) AS ticket_count
FROM support_tickets
GROUP BY category, priority
ORDER BY category, ticket_count DESC;


-- ============================================================
-- 4. High-volume categories -- what to automate next
-- HAVING filters after grouping, unlike WHERE
-- ============================================================
SELECT category, COUNT(*) AS ticket_count
FROM support_tickets
GROUP BY category
HAVING COUNT(*) >= 2
ORDER BY ticket_count DESC;


-- ============================================================
-- 5. Sentiment vs priority -- do frustrated customers
--    correlate with urgent issues?
-- ============================================================
SELECT sentiment, priority, COUNT(*) AS ticket_count
FROM support_tickets
GROUP BY sentiment, priority
ORDER BY sentiment, ticket_count DESC;


-- ============================================================
-- 6. Daily volume -- spotting spikes
-- ============================================================
SELECT created_at, COUNT(*) AS tickets_that_day
FROM support_tickets
GROUP BY created_at
ORDER BY created_at DESC
LIMIT 7;


-- ============================================================
-- 7. Open tickets by priority, sorted by actual urgency
-- CASE WHEN forces a custom sort order -- alphabetically
-- 'urgent' would sort last, which is backwards.
-- ============================================================
SELECT priority, COUNT(*) AS open_tickets
FROM support_tickets
WHERE status = 'Open'
GROUP BY priority
ORDER BY
  CASE priority
    WHEN 'urgent'   THEN 1
    WHEN 'standard' THEN 2
    WHEN 'low'      THEN 3
  END;


-- ============================================================
-- 8. Frustrated customers with open payment issues
-- The escalation list -- who to call before they churn
-- ============================================================
SELECT sender, subject, summary, created_at
FROM support_tickets
WHERE sentiment = 'frustrated'
  AND category = 'payment_issue'
  AND status = 'Open'
ORDER BY created_at ASC;


-- ============================================================
-- SCHEMA + SEED DATA
-- ============================================================

CREATE TABLE support_tickets (
  ticket_id  INTEGER,
  sender     TEXT,
  subject    TEXT,
  category   TEXT,
  priority   TEXT,
  sentiment  TEXT,
  summary    TEXT,
  status     TEXT,
  created_at DATE
);

INSERT INTO support_tickets VALUES
(1,'ops@merchantco.example','Invoice paid twice?','payment_issue','urgent','frustrated','ACH invoice for August may have been debited twice.','Open','2026-03-27'),
(2,'buyer@shopco.example','Net payment terms','general','low','neutral','Inquiry about available net payment terms.','Open','2026-03-27'),
(3,'admin@retailplus.example','Cannot log in','account_access','urgent','frustrated','Account locked since yesterday, orders are waiting.','Open','2026-03-27'),
(4,'newuser@biz.example','API setup help','onboarding','standard','positive','Needs docs on configuring API credentials for checkout.','Open','2026-03-26'),
(5,'finance@wholesaleco.example','Question about March invoice','billing','standard','neutral','Unrecognized line item on March invoice, wants a breakdown.','Resolved','2026-03-26'),
(6,'owner@shopsmall.example','Card declined at checkout','payment_issue','urgent','frustrated','Multiple buyers hitting card declined errors in the last hour.','Open','2026-03-26'),
(7,'hello@designco.example','Great experience','general','low','positive','Positive feedback on the onboarding flow.','Resolved','2026-03-25'),
(8,'ap@distribco.example','Updating billing contact','billing','standard','neutral','Wants to change the billing contact email on the account.','Open','2026-03-25'),
(9,'ops@freightline.example','Possible fraudulent charge','payment_issue','urgent','frustrated','Unauthorized charge on account, requesting a freeze.','Open','2026-03-24'),
(10,'team@startupco.example','Integration timeline','onboarding','standard','neutral','Asking how long a typical integration takes end to end.','Open','2026-03-24');
