from django.contrib.auth.models import AbstractUser
from django.db import models

DEMO_ORGANIZATION_NAME = "Demonstração"
DEMO_TECHNICIAN_USERNAME = "demo_tecnico"
DEMO_ADMIN_USERNAME = "demo_admin"
DEMO_USERNAMES = (DEMO_TECHNICIAN_USERNAME, DEMO_ADMIN_USERNAME)


class Organization(models.Model):
    name = models.CharField("nome", max_length=150, unique=True)
    created_at = models.DateTimeField("criada em", auto_now_add=True)
    is_active = models.BooleanField("ativa", default=True)

    class Meta:
        verbose_name = "organização"
        verbose_name_plural = "organizações"

    def __str__(self):
        return self.name


class User(AbstractUser):
    class Role(models.TextChoices):
        TECHNICIAN = "TECHNICIAN", "Técnico"
        ADMIN = "ADMIN", "Administrador"

    organization = models.ForeignKey(
        Organization,
        verbose_name="organização",
        on_delete=models.PROTECT,
        related_name="users",
    )
    role = models.CharField("papel", max_length=20, choices=Role.choices, default=Role.TECHNICIAN)
    must_change_password = models.BooleanField("deve trocar a senha", default=True)

    @property
    def is_organization_admin(self):
        return self.role == self.Role.ADMIN

    @property
    def is_demo_account(self):
        return self.username in DEMO_USERNAMES
