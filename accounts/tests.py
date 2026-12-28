from io import StringIO
from unittest import mock

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Organization, User

PASSWORD = "Senha-inicial-123"
NEW_PASSWORD = "Outra-senha-456"
DEMO_PASSWORD = "senha-demo-de-teste-789"


def make_user(username, organization, role=User.Role.TECHNICIAN, must_change_password=False):
    return User.objects.create_user(
        username=username,
        password=PASSWORD,
        organization=organization,
        role=role,
        must_change_password=must_change_password,
    )


def new_user_data(username="novo", **extra):
    return {
        "username": username,
        "role": User.Role.TECHNICIAN,
        "password1": PASSWORD,
        "password2": PASSWORD,
        **extra,
    }


class BaseTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.org_a = Organization.objects.create(name="Org A")
        cls.org_b = Organization.objects.create(name="Org B")
        cls.admin_a = make_user("admin_a", cls.org_a, User.Role.ADMIN)
        cls.tech_a = make_user("tech_a", cls.org_a)
        cls.tech_b = make_user("tech_b", cls.org_b)


class IsolationTests(BaseTestCase):
    def setUp(self):
        self.client.force_login(self.admin_a)

    def test_list_shows_only_own_organization(self):
        response = self.client.get(reverse("user_list"))
        self.assertQuerySetEqual(response.context["users"], [self.admin_a, self.tech_a])
        self.assertNotContains(response, "tech_b")

    def test_other_organization_user_returns_404(self):
        url = reverse("user_deactivate", args=[self.tech_b.pk])
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.post(url).status_code, 404)
        self.tech_b.refresh_from_db()
        self.assertTrue(self.tech_b.is_active)

    def test_submitted_organization_is_ignored(self):
        data = new_user_data(organization=self.org_b.pk, is_superuser="on", is_staff="on")
        self.client.post(reverse("user_create"), data)
        user = User.objects.get(username="novo")
        self.assertEqual(user.organization, self.org_a)
        self.assertFalse(user.is_superuser)
        self.assertFalse(user.is_staff)


class PermissionTests(BaseTestCase):
    def urls(self):
        return [
            reverse("user_list"),
            reverse("user_create"),
            reverse("user_deactivate", args=[self.admin_a.pk]),
            reverse("user_deactivate", args=[self.tech_b.pk]),
        ]

    def test_technician_gets_403(self):
        self.client.force_login(self.tech_a)
        for url in self.urls():
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 403)
                self.assertEqual(self.client.post(url).status_code, 403)

    def test_anonymous_is_sent_to_login(self):
        for url in self.urls():
            with self.subTest(url=url):
                response = self.client.post(url, new_user_data())
                self.assertRedirects(response, f"{reverse('login')}?next={url}")
        self.assertFalse(User.objects.filter(username="novo").exists())


class UserCreationTests(BaseTestCase):
    def test_admin_creates_user_that_must_change_password(self):
        self.client.force_login(self.admin_a)
        response = self.client.post(reverse("user_create"), new_user_data())
        self.assertRedirects(response, reverse("user_list"))
        user = User.objects.get(username="novo")
        self.assertTrue(user.must_change_password)
        self.assertTrue(user.check_password(PASSWORD))
        self.assertEqual(user.organization, self.org_a)

    def test_technician_cannot_create_user(self):
        self.client.force_login(self.tech_a)
        response = self.client.post(reverse("user_create"), new_user_data())
        self.assertEqual(response.status_code, 403)
        self.assertFalse(User.objects.filter(username="novo").exists())

    def test_demo_usernames_are_reserved(self):
        self.client.force_login(self.admin_a)
        response = self.client.post(reverse("user_create"), new_user_data("Demo_Admin"))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username__iexact="demo_admin").exists())


class FirstAccessTests(BaseTestCase):
    def setUp(self):
        self.user = make_user("first", self.org_a, User.Role.ADMIN, must_change_password=True)

    def test_every_other_page_redirects_to_password_change(self):
        self.client.force_login(self.user)
        for url in ["/", reverse("user_list"), reverse("user_create"), "/health/", "/nada/"]:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertRedirects(response, reverse("password_change"))
        self.client.post(reverse("user_create"), new_user_data())
        self.assertFalse(User.objects.filter(username="novo").exists())

    def test_login_password_change_and_logout_stay_reachable(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse("login")).status_code, 200)
        self.assertEqual(self.client.get(reverse("password_change")).status_code, 200)
        self.assertRedirects(self.client.post(reverse("logout")), reverse("login"))

    def change_password(self, new_password):
        data = {
            "old_password": PASSWORD,
            "new_password1": new_password,
            "new_password2": new_password,
        }
        return self.client.post(reverse("password_change"), data)

    def test_changing_password_releases_access(self):
        self.client.login(username="first", password=PASSWORD)
        self.assertRedirects(self.change_password(NEW_PASSWORD), reverse("home"))
        self.user.refresh_from_db()
        self.assertFalse(self.user.must_change_password)
        self.assertTrue(self.user.check_password(NEW_PASSWORD))
        self.assertEqual(self.client.get(reverse("user_list")).status_code, 200)

    def test_new_password_must_differ(self):
        self.client.force_login(self.user)
        self.assertEqual(self.change_password(PASSWORD).status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.must_change_password)


class DeactivationTests(BaseTestCase):
    def setUp(self):
        self.client.force_login(self.admin_a)

    def test_admin_cannot_deactivate_own_account(self):
        url = reverse("user_deactivate", args=[self.admin_a.pk])
        self.assertRedirects(self.client.post(url), reverse("user_list"))
        self.admin_a.refresh_from_db()
        self.assertTrue(self.admin_a.is_active)

    def test_deactivation_keeps_the_record(self):
        url = reverse("user_deactivate", args=[self.tech_a.pk])
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertRedirects(self.client.post(url), reverse("user_list"))
        self.tech_a.refresh_from_db()
        self.assertFalse(self.tech_a.is_active)
        self.assertFalse(self.client.login(username="tech_a", password=PASSWORD))


@override_settings(PISTA_DEMO_PASSWORD=DEMO_PASSWORD)
class DemoLoginScreenTests(TestCase):
    @override_settings(PISTA_DEMO_ENABLED=False)
    def test_disabled_hides_demo_block(self):
        response = self.client.get(reverse("login"))
        self.assertNotContains(response, "Contas de demonstração")
        self.assertNotContains(response, "ambiente de demonstração")
        self.assertNotContains(response, "demo_admin")
        self.assertNotContains(response, DEMO_PASSWORD)

    @override_settings(PISTA_DEMO_ENABLED=True)
    def test_enabled_shows_demo_block(self):
        response = self.client.get(reverse("login"))
        for text in [
            "Contas de demonstração",
            "ambiente de demonstração",
            "demo_tecnico",
            "demo_admin",
            DEMO_PASSWORD,
        ]:
            self.assertContains(response, text)


@override_settings(PISTA_DEMO_PASSWORD=DEMO_PASSWORD)
class SeedDemoTests(TestCase):
    def seed(self):
        call_command("seed_demo", stdout=StringIO())

    def test_is_idempotent(self):
        self.seed()
        User.objects.filter(username="demo_tecnico").update(is_active=False)
        self.seed()
        self.assertEqual(Organization.objects.count(), 1)
        self.assertEqual(User.objects.count(), 2)
        for username, role in [("demo_tecnico", "TECHNICIAN"), ("demo_admin", "ADMIN")]:
            user = User.objects.get(username=username)
            self.assertEqual(user.role, role)
            self.assertEqual(user.organization.name, "Demonstração")
            self.assertTrue(user.is_active)
            self.assertFalse(user.must_change_password)
            self.assertTrue(user.check_password(DEMO_PASSWORD))

    @override_settings(PISTA_DEMO_PASSWORD="")
    def test_requires_password(self):
        with self.assertRaises(CommandError):
            self.seed()
        self.assertFalse(User.objects.exists())

    def test_does_not_take_over_account_of_another_organization(self):
        other = Organization.objects.create(name="Org A")
        user = make_user("demo_admin", other)
        with self.assertRaises(CommandError):
            self.seed()
        user.refresh_from_db()
        self.assertEqual(user.organization, other)
        self.assertTrue(user.check_password(PASSWORD))

    def test_demo_accounts_cannot_change_password(self):
        self.seed()
        self.client.force_login(User.objects.get(username="demo_admin"))
        self.assertEqual(self.client.get(reverse("password_change")).status_code, 403)


@mock.patch("accounts.management.commands.create_organization_admin.getpass")
class CreateOrganizationAdminTests(TestCase):
    def run_command(self):
        call_command(
            "create_organization_admin",
            organization="Fábrica",
            username="chefe",
            stdout=StringIO(),
        )

    def test_creates_organization_and_admin(self, getpass):
        getpass.return_value = PASSWORD
        self.run_command()
        user = User.objects.get(username="chefe")
        self.assertEqual(user.organization.name, "Fábrica")
        self.assertEqual(user.role, User.Role.ADMIN)
        self.assertTrue(user.has_usable_password())
        self.assertTrue(user.check_password(PASSWORD))
        self.assertTrue(user.must_change_password)

    def test_weak_password_creates_nothing(self, getpass):
        getpass.return_value = "123"
        with self.assertRaises(CommandError):
            self.run_command()
        self.assertFalse(Organization.objects.exists())
        self.assertFalse(User.objects.exists())
