"""Manage organization members through a guarded, auditable admin command.

Read-only listing is available by default. Mutations require --apply and an
explicit confirmation phrase. The Supabase secret key stays server-side.
"""
import json
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

ALLOWED_ROLES = {
    "owner", "project_manager", "tech_lead", "developer", "support",
    "client_admin", "client_user", "observer",
}
CONFIRMATION = "MANAGE_ORGANIZATION_MEMBERS"


class Command(BaseCommand):
    help = "List, invite, change role, or revoke organization members."

    def add_arguments(self, parser):
        parser.add_argument("--organization-id", required=True)
        parser.add_argument("--actor-email", required=True)
        parser.add_argument("--action", choices=["list", "invite", "change-role", "revoke"], default="list")
        parser.add_argument("--member-email", default="")
        parser.add_argument("--role", default="")
        parser.add_argument("--apply", action="store_true")
        parser.add_argument("--confirm", default="")

    def _request(self, method, path, payload=None, prefer=None):
        base, key = settings.SUPABASE_URL, settings.SUPABASE_SECRET_KEY
        if not base or not key:
            raise CommandError("SUPABASE_URL and SUPABASE_SECRET_KEY must be configured server-side.")
        body = None if payload is None else json.dumps(payload).encode("utf-8")
        headers = {"apikey": key, "Authorization": f"Bearer {key}", "Accept": "application/json"}
        if body is not None:
            headers["Content-Type"] = "application/json"
        if prefer:
            headers["Prefer"] = prefer
        request = Request(f"{base}{path}", data=body, headers=headers, method=method)
        try:
            with urlopen(request, timeout=12) as response:
                raw = response.read().decode("utf-8")
                return json.loads(raw) if raw else None
        except HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:400]
            raise CommandError(f"Supabase returned HTTP {exc.code}: {detail}") from exc
        except (URLError, TimeoutError, OSError, ValueError) as exc:
            raise CommandError("Could not complete the Supabase request.") from exc

    def _users(self):
        payload = self._request("GET", "/auth/v1/admin/users?" + urlencode({"page": 1, "per_page": 1000}))
        return payload.get("users", []) if isinstance(payload, dict) else []

    def _audit(self, org_id, actor_id, action, entity_id, metadata):
        self._request("POST", "/rest/v1/audit_logs", {
            "organization_id": org_id, "actor_user_id": actor_id,
            "action": action, "entity_type": "organization_membership",
            "entity_id": str(entity_id), "metadata": metadata,
        }, "return=minimal")

    def handle(self, *args, **options):
        org_id = options["organization_id"].strip()
        actor_email = options["actor_email"].strip().lower()
        member_email = options["member_email"].strip().lower()
        action = options["action"]
        role = options["role"].strip().lower()

        if not org_id or not actor_email or "@" not in actor_email:
            raise CommandError("A valid organization ID and actor email are required.")
        if action != "list" and (not member_email or "@" not in member_email):
            raise CommandError("--member-email must be a valid email for mutation actions.")
        if action in ("invite", "change-role") and role not in ALLOWED_ROLES:
            raise CommandError("Unsupported role. The platform-level pilot role cannot be assigned here.")
        if action == "list" and options["apply"]:
            raise CommandError("The list action is read-only; do not pass --apply.")
        if action != "list" and options["apply"] and options["confirm"] != CONFIRMATION:
            raise CommandError(f"To apply a mutation, pass --confirm {CONFIRMATION}.")
        if not settings.SUPABASE_URL or not settings.SUPABASE_SECRET_KEY:
            raise CommandError("Configure SUPABASE_URL and SUPABASE_SECRET_KEY on the backend host.")

        users = self._users()
        actor_matches = [u for u in users if (u.get("email") or "").lower() == actor_email]
        if len(actor_matches) != 1:
            raise CommandError("The actor email must match exactly one Supabase Auth user.")
        actor = actor_matches[0]
        actor_id = actor.get("id")
        if not actor_id:
            raise CommandError("The actor has no Supabase Auth user ID.")

        org_filter = quote(f"eq.{org_id}", safe=".")
        orgs = self._request("GET", "/rest/v1/organizations?" + urlencode({
            "select": "id,name,slug,status", "id": org_filter,
        }))
        if not orgs:
            raise CommandError("Organization not found.")

        memberships = self._request("GET", "/rest/v1/organization_memberships?" + urlencode({
            "select": "id,user_id,role,created_at", "organization_id": org_filter,
        }))
        memberships = memberships if isinstance(memberships, list) else []
        actor_memberships = [m for m in memberships if m.get("user_id") == actor_id]
        if len(actor_memberships) != 1 or actor_memberships[0].get("role") != "owner":
            raise CommandError("Only an existing organization owner may manage members.")
        if action == "list":
            user_by_id = {u.get("id"): u for u in users}
            for membership in memberships:
                email = user_by_id.get(membership.get("user_id"), {}).get("email", "(email unavailable)")
                self.stdout.write(f"{email}\t{membership.get('role')}\t{membership.get('id')}")
            self.stdout.write(f"{len(memberships)} member(s).")
            return

        target_matches = [u for u in users if (u.get("email") or "").lower() == member_email]
        target = target_matches[0] if len(target_matches) == 1 else None
        target_id = target.get("id") if target else None
        target_memberships = [m for m in memberships if target_id and m.get("user_id") == target_id]
        current = target_memberships[0] if len(target_memberships) == 1 else None

        if action == "invite" and current:
            raise CommandError("This user is already a member of the organization.")
        if action in ("change-role", "revoke") and not current:
            raise CommandError("The target user is not a member of this organization.")
        if action == "change-role" and current.get("role") == "owner" and role != "owner":
            owner_count = sum(m.get("role") == "owner" for m in memberships)
            if owner_count <= 1:
                raise CommandError("Cannot demote the last organization owner.")
        if action == "revoke" and current.get("role") == "owner":
            owner_count = sum(m.get("role") == "owner" for m in memberships)
            if owner_count <= 1:
                raise CommandError("Cannot revoke the last organization owner.")
        if action == "change-role" and current.get("role") == role:
            raise CommandError("The target already has this role.")

        self.stdout.write(f"Action: {action}; organization: {orgs[0].get('name')}; member: {member_email}; role: {role or (current or {}).get('role', '')}.")
        if not options["apply"]:
            self.stdout.write(self.style.WARNING("DRY RUN: no invitation or membership changes were made."))
            self.stdout.write(f"To apply, rerun with --apply --confirm {CONFIRMATION}.")
            return

        if action == "invite":
            newly_invited = False
            if target is None:
                invited = self._request("POST", "/auth/v1/invite", {"email": member_email})
                target_id = invited.get("id") if isinstance(invited, dict) else None
                if not target_id:
                    raise CommandError("Supabase invitation did not return a user ID.")
                newly_invited = True
            try:
                created = self._request("POST", "/rest/v1/organization_memberships", {
                    "organization_id": org_id, "user_id": target_id, "role": role,
                }, "return=representation")
                if not isinstance(created, list) or len(created) != 1:
                    raise CommandError("Membership creation returned an unexpected response.")
                membership_id = created[0].get("id")
                self._audit(org_id, actor_id, "membership.invited", membership_id, {
                    "member_email": member_email, "role": role,
                })
            except CommandError:
                if newly_invited:
                    try:
                        self._request("DELETE", f"/auth/v1/admin/users/{quote(str(target_id), safe='')}")
                    except CommandError:
                        self.stderr.write(self.style.ERROR(
                            f"CRITICAL: membership creation failed; remove pending Auth user {target_id} manually."
                        ))
                raise
            self.stdout.write(self.style.SUCCESS(f"Invitation processed for {member_email} ({role})."))
        elif action == "change-role":
            membership_id = current["id"]
            self._request("PATCH", "/rest/v1/organization_memberships?" + urlencode({
                "id": f"eq.{membership_id}", "organization_id": org_filter,
            }), {"role": role}, "return=minimal")
            self._audit(org_id, actor_id, "membership.role_changed", membership_id, {
                "member_email": member_email, "previous_role": current.get("role"), "new_role": role,
            })
            self.stdout.write(self.style.SUCCESS(f"Role updated for {member_email}."))
        elif action == "revoke":
            membership_id = current["id"]
            self._request("DELETE", "/rest/v1/organization_memberships?" + urlencode({
                "id": f"eq.{membership_id}", "organization_id": org_filter,
            }), prefer="return=minimal")
            self._audit(org_id, actor_id, "membership.revoked", membership_id, {
                "member_email": member_email, "previous_role": current.get("role"),
            })
            self.stdout.write(self.style.SUCCESS(f"Organization access revoked for {member_email}."))
