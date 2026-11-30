-- Restrict direct authenticated reads of the platform-pilot registry to the row owner.
-- Administrative provisioning remains server-side and must not be exposed to browser clients.
CREATE POLICY platform_pilots_read_self
ON public.platform_pilots
FOR SELECT
TO authenticated
USING (user_id = (SELECT auth.uid()));

-- Cover the created_by foreign key for referential actions and maintenance.
CREATE INDEX IF NOT EXISTS platform_pilots_created_by_idx
ON public.platform_pilots (created_by);
