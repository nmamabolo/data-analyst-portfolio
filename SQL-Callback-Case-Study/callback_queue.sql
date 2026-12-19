-- SQLite. One export row per unresolved caller as at the selected cutoff.
-- event_seq is a trusted source sequence; it breaks ties in call timestamps.
WITH eligible_events AS (
    SELECT * FROM call_events WHERE occurred_at <= :as_of
),
ranked_misses AS (
    SELECT event_seq, caller_id, queue_name, occurred_at,
           ROW_NUMBER() OVER (
               PARTITION BY caller_id
               ORDER BY occurred_at DESC, event_seq DESC
           ) AS miss_rank
    FROM eligible_events
    WHERE direction = 'inbound' AND outcome = 'missed'
)
SELECT m.queue_name, m.caller_id, m.occurred_at AS latest_miss_utc
FROM ranked_misses AS m
WHERE m.miss_rank = 1
  AND NOT EXISTS (
      SELECT 1
      FROM eligible_events AS c
      WHERE c.caller_id = m.caller_id
        AND ((c.direction = 'outbound' AND c.outcome = 'reached')
          OR (c.direction = 'inbound' AND c.outcome = 'answered'))
        AND (c.occurred_at > m.occurred_at
          OR (c.occurred_at = m.occurred_at AND c.event_seq > m.event_seq))
  )
ORDER BY m.queue_name, m.occurred_at, m.caller_id;
