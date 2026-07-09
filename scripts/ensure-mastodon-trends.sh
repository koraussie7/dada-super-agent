#!/bin/bash
# Keep @dada posts in Mastodon trending/explore page
# Maintains latest 20 posts ranked by created_at DESC
# Mastodon is now on 110 server (185.55.240.110:2222)

ACCOUNT_ID=116651115621526068
SSH_110="ssh -o StrictHostKeyChecking=no -o ConnectTimeout=10 -p 2222 root@185.55.240.110"

# Ensure trendable_by_default is set
$SSH_110 "docker exec mastodon-web-1 bin/rails runner 'Setting.trendable_by_default = true'" 2>/dev/null

# Delete old entries and re-insert top 20 latest posts
$SSH_110 "docker exec mastodon-db-1 psql -U mastodon -d mastodon -c \"
DELETE FROM status_trends WHERE account_id = ${ACCOUNT_ID};

INSERT INTO status_trends (status_id, account_id, score, rank, allowed, language)
SELECT s.id, s.account_id,
  EXTRACT(EPOCH FROM s.created_at)::integer,
  ROW_NUMBER() OVER (ORDER BY s.created_at DESC),
  true, COALESCE(s.language, 'ko')
FROM statuses s
WHERE s.account_id = ${ACCOUNT_ID}
  AND s.created_at > NOW() - INTERVAL '48 hours'
  AND (s.text IS NOT NULL AND s.text != '')
ORDER BY s.created_at DESC
LIMIT 20;
\"" 2>/dev/null