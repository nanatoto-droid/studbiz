class RegistrationTests(TestCase):
    def test_register_creates_user_only_and_logs_in(self):
        resp = self.client.post(reverse("accounts:register"), {
            "first_name": "Amina", "last_name": "Otieno",
            "username": "amina", "password": "supersecret1",
            "password_confirm": "supersecret1",
        })
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(resp.url, reverse("accounts:setup_business"))
        user = User.objects.get(username="amina")
        self.assertNotEqual(user.password, "supersecret1")
        self.assertTrue(user.check_password("supersecret1"))
        self.assertFalse(hasattr(user, "business"))  # no Business yet
        # Session is authenticated.
        self.assertIn("_auth_user_id", self.client.session)

    def test_repeated_username_shows_error(self):
        User.objects.create_user(username="dup", password="x")
        before = User.objects.count()
        resp = self.client.post(reverse("accounts:register"), {
            "first_name": "A", "last_name": "B",
            "username": "dup", "password": "pw123456",
            "password_confirm": "pw123456",
        })
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(User.objects.count(), before)

    def test_mismatched_passwords_shows_error(self):
        resp = self.client.post(reverse("accounts:register"), {
            "first_name": "A", "last_name": "B",
            "username": "new", "password": "pw123456",
            "password_confirm": "different1",
        })
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(User.objects.filter(username="new").exists())


class SetupBusinessTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="u", password="pass12345")
        self.client.force_login(self.user)

    def test_setup_business_creates_unapproved_business(self):
        resp = self.client.post(reverse("accounts:setup_business"), {
            "business_name": "Amina's Kitchen",
            "category": "Food",
            "university": "Strathmore",
            "phone": "0700000001",
            "description": "Yummy",
        })
        self.assertEqual(resp.status_code, 302)
        biz = Business.objects.get(owner=self.user)
        self.assertFalse(biz.is_approved)
        self.assertEqual(biz.name, "Amina's Kitchen")

    def test_setup_business_requires_login(self):
        self.client.logout()
        resp = self.client.get(reverse("accounts:setup_business"))
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/login/", resp.url)

    def test_setup_redirects_if_already_has_business(self):
        Business.objects