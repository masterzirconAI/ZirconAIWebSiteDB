-- Make connector retries idempotent per organization when a deduplication key is supplied.
CREATE UNIQUE INDEX IF NOT EXISTS monitoring_events_org_dedup_unique
ON public.monitoring_events (organization_id, deduplication_key)
WHERE deduplication_key IS NOT NULL;
