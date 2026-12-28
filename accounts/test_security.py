"""Deactivation protection and isolation between organizations, exercised with real POSTs."""

from django.contrib.messages import constants, get_messages
from django.test import TestCase
from django.urls import reverse

from .models import Organization, User

PASSWORD = "Senha-ficticia-de-teste-123"


def make_user(username, organization, role=User.Role.TECHNICIAN):
    user = User(
        username=username,
        organization=organization,
        role=role,
        must_change_password=False,
    )
    user.set_password(PASSWORD)
    user.save()
    return user


def deactivate_url(user):
    return reverse("user_deactivate", args=[user.pk])


class DeactivationSecurityTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        org_a = Organization.objects.create(name="Organização A")
        org_b = Organization.objects.create(name="Organização B")
        cls.admin_a = make_user("admin_a", org_a, User.Role.ADMIN)
        cls.tecnico_a = make_user("tecnico_a", org_a)
        cls.outro_tecnico_a = make_user("outro_tecnico_a", org_a)
        cls.tecnico_b = make_user("tecnico_b", org_b)

    def assertActive(self, user):
        user.refresh_from_db()
        self.assertTrue(user.is_active)

    def test_admin_cannot_deactivate_own_account_by_post(self):
        self.client.force_login(self.admin_a)

        response = self.client.post(deactivate_url(self.admin_a))

        # The refusal is a redirect, like a success, so the message tells them apart.
        self.assertRedirects(response, reverse("user_list"))
        levels = [message.level for message in get_messages(response.wsgi_request)]
        self.assertEqual(levels, [constants.ERROR])
        self.assertActive(self.admin_a)

    def test_admin_cannot_deactivate_user_of_another_organization_by_post(self):
        self.client.force_login(self.admin_a)

        response = self.client.post(deactivate_url(self.tecnico_b))

        self.assertEqual(response.status_code, 404)
        self.assertActive(self.tecnico_b)

    def test_technician_cannot_deactivate_anyone_by_post(self):
        self.client.force_login(self.tecnico_a)

        for target in [self.outro_tecnico_a, self.admin_a]:
            with self.subTest(target=target.username):
                response = self.client.post(deactivate_url(target))

                self.assertEqual(response.status_code, 403)
                self.assertActive(target)

    def test_admin_deactivates_technician_and_keeps_record(self):
        self.client.force_login(self.admin_a)

        response = self.client.post(deactivate_url(self.tecnico_a))

        self.assertRedirects(response, reverse("user_list"))
        self.assertTrue(User.objects.filter(pk=self.tecnico_a.pk).exists())
        self.tecnico_a.refresh_from_db()
        self.assertFalse(self.tecnico_a.is_active)

    def test_deactivated_technician_cannot_log_in(self):
        credentials = {"username": self.tecnico_a.username, "password": PASSWORD}
        # Guards against a false pass: these credentials work before the deactivation.
        self.assertTrue(self.client.login(**credentials))
        self.client.force_login(self.admin_a)
        self.client.post(deactivate_url(self.tecnico_a))
        self.client.logout()

        self.assertFalse(self.client.login(**credentials))
        response = self.client.post(reverse("login"), credentials)

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.wsgi_request.user.is_authenticated)
        self.assertNotIn("_auth_user_id", self.client.session)
