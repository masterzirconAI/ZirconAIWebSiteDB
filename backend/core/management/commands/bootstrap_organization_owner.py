"""Safely bootstrap one organization and its first owner.

The command is dry-run by default. It requires a server-side Supabase secret key
and explicit --apply/--confirm flags before creating any production records.
"""
import json
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Create an organization and attach an existing confirmed Supabase user as owner."

    def add_arguments(self, parser):
        parser.add_argument("--email", required=True)
        parser.add_argument("--organization-name", required=True)
        parser.add_argument("--organization-slug", required=True)
        parser.add_argument("--apply", action="store_true", help="Perform the write operations.")
        parser.add_argument("--confirm", default="", help="Must equal CREATE_ORG_AND_OWNER to apply.")

    def _request(self, method, path, payload=None, prefer=None):
        base = settings.SUPABASE_URL
        key = settings.SUPABASE_SECRET_KEY
        if not base or not key:
            raise CommandError("SUPABASE_URL and SUPABASE_SECRET_KEY must be configured server-side.")
        body = None if payload is None else json.dumps(payload).encode("utf-8")
        headers = {
            "apikey": key,
            "Authorization": f"Bearer {key}",
            "Accept": "application/json",
        }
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
            detail = exc.read().decode("utf-8", errors="replace")[:500]
            raise CommandError(f"Supabase returned HTTP {exc.code}: {detail}") from exc
        except (URLError, TimeoutError, OSError, ValueError) as exc:
            raise CommandError("Could not complete the Supabase request.") from exc

    def handle(self, *args, **options):
        email = options["email"].strip().lower()
        name = options["organization_name"].strip()
        slug = options["organization_slug"].strip().lower()

        if not email or "@" not in email:
            raise CommandError("Provide a valid --email.")
        if not name or not slug or len(slug) > 80:
            raise CommandError("Organization name and a slug of 1–80 characters are required.")
        if not all(char.isalnum() or char == "-" for char in slug):
            raise CommandError("Slug may contain only lowercase letters, numbers and hyphens.")
        if options["apply"] and options["confirm"] != "CREATE_ORG_AND_OWNER":
            raise CommandError("To apply, pass --confirm CREATE_ORG_AND_OWNER.")
        if not settings.SUPABASE_URL or not settings.SUPABASE_SECRET_KEY:
            raise CommandError("Configure SUPABASE_URL and SUPABASE_SECRET_KEY on the backend host.")

        users_path = "/auth/v1/admin/users?" + urlencode({"page": 1, "per_page": 1000})
        users_payload = self._request("GET", users_path)
        users = users_payload.get("users", []) if isinstance(users_payload, dict) else []
        matches = [user for user in users if (user.get("email") or "").lower() == email]
        if len(matches) != 1:
            raise CommandError("The email must match exactly one existing Supabase Auth user.")
        user = matches[0]
        user_id = user.get("id")
        if not user_id:
            raise CommandError("Supabase Auth user has no ID.")
        if not user.get("email_confirmed_at"):
            raise CommandError("The Supabase Auth user must have a confirmed email before bootstrap.")

        slug_filter = quote(f"eq.{slug}", safe=".")
        existing = self._request(
            "GET",
            "/rest/v1/organizations?" + urlencode({"select": "id,name,slug", "slug": slug_filter}),
        )
        if existing:
            raise CommandError("An organization with this slug already exists; refusing to modify it.")

        self.stdout.write(f"Ready to create organization '{name}' ({slug}) and assign owner to {email}.")
        self.stdout.write(f"Supabase Auth user ID: {user_id}")
        if not options["apply"]:
            self.stdout.write(self.style.WARNING("DRY RUN: no organization or membership was created."))
            self.stdout.write("Review the details, then rerun with --apply --confirm CREATE_ORG_AND_OWNER.")
            return

        created = self._request(
            "POST",
            "/rest/v1/organizations",
            {"name": name, "slug": slug, "status": "active"},
            "return=representation",
        )
        if not isinstance(created, list) or len(created) != 1 or not created[0].get("id"):
            raise CommandError("Organization creation returned an unexpected response.")
        organization_id = created[0]["id"]

        try:
            self._request(
                "POST",
                "/rest/v1/organization_memberships",
                {"organization_id": organization_id, "user_id": user_id, "role": "owner"},
                "return=representation",
            )
            self._request(
                "POST",
                "/rest/v1/audit_logs",
                {
                    "organization_id": organization_id,
                    "actor_user_id": user_id,
                    "action": "organization.bootstrap",
                    "entity_type": "organization",
                    "entity_id": organization_id,
                    "metadata": {"initial_owner_email": email, "bootstrap_method": "django_management_command"},
                },
                "return=minimal",
            )
        except CommandError:
            # Compensate for a partial bootstrap; do not leave an ownerless tenant.
            try:
                self._request(
                    "DELETE",
                    "/rest/v1/organizations?" + urlencode({"id": f"eq.{organization_id}"}),
                    prefer="return=minimal",
                )
            except CommandError:
                self.stderr.write(self.style.ERROR(
                    f"CRITICAL: membership creation failed and cleanup failed. Organization ID: {organization_id}"
                ))
            raise

        self.stdout.write(self.style.SUCCESS(
            f"Bootstrap completed. Organization ID: {organization_id}; first owner: {email}."
        ))
