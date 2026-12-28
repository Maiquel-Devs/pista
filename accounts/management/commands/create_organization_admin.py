from getpass import getpass

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.models import DEMO_ORGANIZATION_NAME, DEMO_USERNAMES, Organization, User


class Command(BaseCommand):
    help = "Cria uma organização e o seu primeiro administrador."

    def add_arguments(self, parser):
        parser.add_argument("--organization", required=True, help="Nome da nova organização.")
        parser.add_argument("--username", required=True, help="Usuário do administrador.")

    @transaction.atomic
    def handle(self, *args, **options):
        name = options["organization"].strip()
        username = options["username"].strip()

        if not name or name == DEMO_ORGANIZATION_NAME:
            raise CommandError("Nome de organização inválido ou reservado.")
        if Organization.objects.filter(name__iexact=name).exists():
            raise CommandError("Já existe uma organização com esse nome.")
        if username.lower() in DEMO_USERNAMES:
            raise CommandError("Nome de usuário reservado para demonstração.")
        if User.objects.filter(username__iexact=username).exists():
            raise CommandError("Já existe um usuário com esse nome.")

        password = getpass("Senha: ")
        if password != getpass("Confirme a senha: "):
            raise CommandError("As senhas não conferem.")

        user = User(username=username, role=User.Role.ADMIN, must_change_password=True)
        try:
            User._meta.get_field("username").run_validators(username)
            validate_password(password, user)
        except ValidationError as error:
            raise CommandError(" ".join(error.messages)) from error

        user.organization = Organization.objects.create(name=name)
        user.set_password(password)
        user.save()
        self.stdout.write(self.style.SUCCESS(f"Administrador {username} criado."))
