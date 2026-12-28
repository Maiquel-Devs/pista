from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.models import (
    DEMO_ADMIN_USERNAME,
    DEMO_ORGANIZATION_NAME,
    DEMO_TECHNICIAN_USERNAME,
    Organization,
    User,
)

DEMO_ACCOUNTS = [
    (DEMO_TECHNICIAN_USERNAME, User.Role.TECHNICIAN, "Técnico"),
    (DEMO_ADMIN_USERNAME, User.Role.ADMIN, "Administrador"),
]


class Command(BaseCommand):
    help = "Cria ou atualiza a organização e as contas de demonstração."

    @transaction.atomic
    def handle(self, *args, **options):
        password = settings.PISTA_DEMO_PASSWORD
        if not password:
            raise CommandError("Defina PISTA_DEMO_PASSWORD antes de rodar o seed_demo.")

        organization, _ = Organization.objects.update_or_create(
            name=DEMO_ORGANIZATION_NAME, defaults={"is_active": True}
        )

        for username, role, first_name in DEMO_ACCOUNTS:
            user = User.objects.filter(username=username).first()
            if user is None:
                user = User(username=username, organization=organization)
            elif user.organization != organization:
                raise CommandError(f"O usuário {username} já existe em outra organização.")
            user.role = role
            user.first_name = first_name
            user.last_name = "Fictício"
            user.email = f"{username}@example.com"
            user.is_active = True
            user.must_change_password = False
            user.set_password(password)
            user.save()

        self.stdout.write(self.style.SUCCESS("Contas de demonstração prontas."))
