import os
from uuid import UUID

from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction


class Command(BaseCommand):
    help = (
        "Provision the first ZirconAI organization and Pilot membership for an existing, "
        "email-confirmed Supabase Auth user. This command never creates or sets a password."
    )

    def handle(self, *args, **options):
        user_id = os.environ.get("ZIRCONAI_BOOTSTRAP_USER_ID", "").strip()
        organization_name = os.environ.get("ZIRCONAI_BOOTSTRAP_ORG_NAME", "").strip()
        organization_slug = os.environ.get("ZIRCONAI_BOOTSTRAP_ORG_SLUG", "").strip().lower()
        notes = os.environ.get("ZIRCONAI_BOOTSTRAP_NOTES", "Initial ZirconAI platform Pilot")

        try:
            user_id = str(UUID(user_id))
        except (ValueError, TypeError, AttributeError) as exc:
            raise CommandError(
                "Set ZIRCONAI_BOOTSTRAP_USER_ID to an existing Supabase Auth user UUID."
            ) from exc

        if not organization_name or len(organization_name) > 160:
            raise CommandError("Set ZIRCONAI_BOOTSTRAP_ORG_NAME (1–160 characters).")
        if not organization_slug or len(organization_slug) > 80:
            raise CommandError("Set ZIRCONAI_BOOTSTRAP_ORG_SLUG (1–80 characters).")
        if not all(char.isalnum() or char == "-" for char in organization_slug):
            raise CommandError("Organization slug may contain only lowercase letters, digits and hyphens.")

        with transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT id, email, email_confirmed_at FROM auth.users WHERE id = %s",
                    [user_id],
                )
                auth_user = cursor.fetchone()
                if not auth_user:
                    raise CommandError(
                        "Supabase Auth user not found. Create the user in Supabase Auth first."
                    )
                if not auth_user[2]:
                    raise CommandError(
                        "The Supabase Auth user's email must be confirmed before Pilot provisioning."
                    )

                cursor.execute(
                    "SELECT id, name, status FROM public.organizations WHERE slug = %s FOR UPDATE",
                    [organization_slug],
                )
                organization = cursor.fetchone()
                if organization:
                    organization_id, existing_name, status = organization
                    if existing_name != organization_name:
                        raise CommandError("The organization slug already exists with a different name.")
                    if status != "active":
                        raise CommandError(
                            "The existing organization is not active; review it before provisioning."
                        )
                else:
                    cursor.execute(
                        "INSERT INTO public.organizations (name, slug, status) "
                        "VALUES (%s, %s, 'active') RETURNING id",
                        [organization_name, organization_slug],
                    )
                    organization_id = cursor.fetchone()[0]

                cursor.execute(
                    "INSERT INTO public.organization_memberships (organization_id, user_id, role) "
                    "VALUES (%s, %s, 'owner') "
                    "ON CONFLICT (organization_id, user_id) DO UPDATE SET role = 'owner'",
                    [str(organization_id), user_id],
                )
                cursor.execute(
                    "INSERT INTO public.platform_pilots (user_id, enabled, created_by, notes) "
                    "VALUES (%s, TRUE, %s, %s) "
                    "ON CONFLICT (user_id) DO UPDATE SET enabled = TRUE, notes = EXCLUDED.notes",
                    [user_id, user_id, notes],
                )
                cursor.execute(
                    "INSERT INTO public.audit_logs "
                    "(organization_id, actor_user_id, action, entity_type, entity_id, metadata) "
                    "VALUES (%s, %s, %s, %s, %s, %s::jsonb)",
                    [
                        str(organization_id),
                        user_id,
                        "platform_pilot.provisioned",
                        "platform_pilot",
                        user_id,
                        '{"provisioning_method":"django_management_command"}',
                    ],
                )

        self.stdout.write(self.style.SUCCESS("ZirconAI Pilot provisioning completed."))
        self.stdout.write(f"Organization ID: {organization_id}")
        self.stdout.write(f"Organization: {organization_name} ({organization_slug})")
        self.stdout.write(f"Pilot user ID: {user_id}")
        self.stdout.write(f"Pilot email: {auth_user[1]}")
