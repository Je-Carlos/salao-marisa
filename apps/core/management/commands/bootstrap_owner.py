"""Create the initial owner locally, without command-line password exposure."""

import getpass

from django.contrib.auth import get_user_model, password_validation
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction

from apps.audit.services import record_event


class Command(BaseCommand):
    help = "Cria a proprietária inicial com senha interativa e auditoria."

    def add_arguments(self, parser):
        parser.add_argument("username")

    def handle(self, *args, **options):
        user = get_user_model()(
            username=options["username"].strip(), is_staff=True, is_superuser=True
        )
        password = getpass.getpass("Senha inicial: ")
        if password != getpass.getpass("Confirme a senha: "):
            raise CommandError("As senhas não coincidem.")
        try:
            user.full_clean(exclude=["password"], validate_unique=False, validate_constraints=False)
            password_validation.validate_password(password, user)
        except ValidationError as exc:
            raise CommandError("; ".join(exc.messages)) from exc
        with transaction.atomic():
            # Serialize first-account bootstrap even while the user table is empty.
            with connection.cursor() as cursor:
                cursor.execute("SELECT pg_advisory_xact_lock(%s)", [2026112601])
            if get_user_model().objects.exists():
                raise CommandError("Uma conta já existe; use a recuperação administrativa local.")
            user.set_password(password)
            user.save()
            record_event(
                actor=user,
                action="auth.owner_bootstrapped",
                entity_type="user",
                entity_id=str(user.pk),
                metadata={"source": "local_command"},
            )
        self.stdout.write(self.style.SUCCESS("Proprietária criada. Nenhuma senha foi registrada."))
