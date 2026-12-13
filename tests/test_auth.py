from django.contrib.auth import get_user_model
from django.urls import reverse

from userapp.models import UserProfile

from .helpers import ProjectTestCase

User = get_user_model()


class AuthenticationTests(ProjectTestCase):
    registration_data = {
        "full_name": "New Customer",
        "email": "customer@example.com",
        "phone": "+91 9876543210",
        "address": "Hyderabad",
        "password1": "Banking!Pass2026",
        "password2": "Banking!Pass2026",
    }

    def test_public_pages_render_without_placeholder_copy(self):
        for name in ("mainapp:home", "mainapp:about", "mainapp:contact"):
            with self.subTest(name=name):
                response = self.client.get(reverse(name))
                self.assertEqual(response.status_code, 200)
                self.assertNotContains(response, "Lorem ipsum")

    def test_registration_hashes_password_and_requires_approval(self):
        response = self.client.post(reverse("mainapp:register"), self.registration_data)
        self.assertRedirects(response, reverse("userapp:login"))
        user = User.objects.get(username="customer@example.com")
        self.assertTrue(user.check_password("Banking!Pass2026"))
        self.assertNotEqual(user.password, "Banking!Pass2026")
        self.assertEqual(user.profile.status, UserProfile.Status.PENDING)

        login = self.client.post(
            reverse("userapp:login"),
            {"username": user.email, "password": "Banking!Pass2026"},
        )
        self.assertEqual(login.status_code, 200)
        self.assertContains(login, "pending")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_approved_user_can_sign_in_and_revocation_applies_immediately(self):
        user = self.create_user()
        response = self.client.post(
            reverse("userapp:login"),
            {"username": user.email, "password": "Banking!Pass2026"},
        )
        self.assertRedirects(response, reverse("userapp:dashboard"))
        self.assertEqual(self.client.get(reverse("userapp:dashboard")).status_code, 200)

        user.profile.status = UserProfile.Status.REJECTED
        user.profile.save(update_fields=["status", "updated_at"])
        revoked = self.client.get(reverse("userapp:dashboard"))
        self.assertRedirects(revoked, reverse("userapp:login"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_staff_login_rejects_hardcoded_and_non_staff_credentials(self):
        response = self.client.post(
            reverse("mainapp:admin_login"), {"username": "admin", "password": "admin"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

        user = self.create_user()
        response = self.client.post(
            reverse("mainapp:admin_login"),
            {"username": user.username, "password": "Banking!Pass2026"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

        staff = self.create_staff()
        response = self.client.post(
            reverse("mainapp:admin_login"),
            {"username": staff.username, "password": "Staff!Pass2026"},
        )
        self.assertRedirects(response, reverse("staff:dashboard"))

    def test_logout_requires_post(self):
        self.create_user()
        self.client.force_login(User.objects.get(username="user@example.com"))
        self.assertEqual(self.client.get(reverse("mainapp:logout")).status_code, 405)
        response = self.client.post(reverse("mainapp:logout"))
        self.assertRedirects(response, reverse("mainapp:home"))
        self.assertNotIn("_auth_user_id", self.client.session)
