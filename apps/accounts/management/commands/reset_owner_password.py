"""Administrative local reset; never accept a password on the command line."""

import getpass

from django.contrib.auth import get_user_model, password_validation
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction


class Command(BaseCommand):
    help = "Redefine senha localmente e invalida sessões anteriores."

    def add_arguments(self, parser):
        parser.add_argument("username")

    def handle(self, *args, **options):
        User = get_user_model()
        try:
            user = User.objects.get(username=options["username"])
        except User.DoesNotExist as exc:
            raise CommandError("Usuário não encontrado.") from exc
        password = getpass.getpass("Nova senha: ")
        if password != getpass.getpass("Confirme a nova senha: "):
            raise CommandError("As senhas não coincidem.")
        try:
            password_validation.validate_password(password, user)
        except ValidationError as exc:
            raise CommandError("; ".join(exc.messages)) from exc
        with transaction.atomic():
            user = User.objects.select_for_update().get(pk=user.pk)
            user.set_password(password)
            user.save(update_fields=["password"])
            from apps.audit.services import record_event

            record_event(
                action="auth.password_reset",
                entity_type="user",
                entity_id=str(user.pk),
                metadata={"source": "local_command"},
            )
        self.stdout.write(
            self.style.SUCCESS("Senha redefinida; sessões anteriores serão rejeitadas.")
        )
