from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from .models import CalendarEvent


class WorkspaceTest(TestCase):
    def setUp(self):
        U = get_user_model()
        self.u1 = U.objects.create_user(username="w1", email="w1@t.edu", password="pw12345678")
        self.u2 = U.objects.create_user(username="w2", email="w2@t.edu", password="pw12345678")
        self.c = APIClient()
        self.c.force_authenticate(self.u1)

    def test_create_and_list_own(self):
        r = self.c.post("/api/v1/workspace/events/", {
            "title": "Dept meeting", "kind": "MEETING",
            "start": timezone.now().isoformat(),
        }, format="json")
        self.assertEqual(r.status_code, 201)
        r = self.c.get("/api/v1/workspace/events/")
        self.assertEqual(len(r.data["results"] if "results" in r.data else r.data), 1)

    def test_personal_hidden_from_others(self):
        CalendarEvent.objects.create(
            owner=self.u1, title="secret", start=timezone.now())
        c2 = APIClient(); c2.force_authenticate(self.u2)
        r = c2.get("/api/v1/workspace/events/")
        data = r.data["results"] if "results" in r.data else r.data
        self.assertEqual(len(data), 0)

    def test_university_visible_to_all(self):
        CalendarEvent.objects.create(
            owner=self.u1, title="Convocation", scope="UNIVERSITY",
            start=timezone.now())
        c2 = APIClient(); c2.force_authenticate(self.u2)
        r = c2.get("/api/v1/workspace/events/")
        data = r.data["results"] if "results" in r.data else r.data
        self.assertEqual(len(data), 1)

    def test_agenda_includes_event(self):
        CalendarEvent.objects.create(
            owner=self.u1, title="X", start=timezone.now() + timedelta(days=1))
        d = timezone.localdate() + timedelta(days=1)
        r = self.c.get(f"/api/v1/workspace/agenda/?from={d}&to={d}")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(any(i["kind"] == "EVENT" for i in r.data["items"]))
