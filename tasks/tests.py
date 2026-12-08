"""Тесты ключевой логики TaskFlow: модели, формы, представления и права."""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .forms import ProjectForm, TaskForm
from .models import Project, Task

User = get_user_model()


def create_user(username="alice", password="StrongPass!2345", **kwargs):
    return User.objects.create_user(username=username, password=password, **kwargs)


def create_project(user, name="Учёба", **kwargs):
    return Project.objects.create(owner=user, name=name, **kwargs)


def create_task(project, **kwargs):
    defaults = {
        "title": "Подготовить отчёт",
        "status": Task.Status.TODO,
        "priority": Task.Priority.MEDIUM,
    }
    defaults.update(kwargs)
    return Task.objects.create(project=project, **defaults)


def local_input(moment):
    """Форматирует момент под input[type=datetime-local]."""
    return timezone.localtime(moment).strftime("%Y-%m-%dT%H:%M")


class ProjectModelTests(TestCase):
    def setUp(self):
        self.user = create_user()
        self.project = create_project(self.user)

    def test_progress_is_zero_without_tasks(self):
        self.assertEqual(self.project.progress, 0)

    def test_progress_counts_done_tasks(self):
        create_task(self.project, title="A")
        create_task(self.project, title="B")
        create_task(self.project, title="C", status=Task.Status.DONE)
        create_task(self.project, title="D", status=Task.Status.DONE)
        self.assertEqual(self.project.progress, 50)

    def test_open_tasks_count(self):
        create_task(self.project, title="A")
        create_task(self.project, title="B", status=Task.Status.DONE)
        create_task(self.project, title="C", status=Task.Status.IN_PROGRESS)
        self.assertEqual(self.project.open_tasks_count, 2)

    def test_project_name_is_unique_per_owner(self):
        other = create_user("bob")
        create_project(other, name="Учёба")
        with self.assertRaises(Exception):
            create_project(self.user, name="Учёба")


class TaskModelTests(TestCase):
    def setUp(self):
        self.user = create_user()
        self.project = create_project(self.user)

    def test_mark_done_sets_completed_at(self):
        task = create_task(self.project)
        task.mark_done()
        task.refresh_from_db()
        self.assertTrue(task.is_done)
        self.assertIsNotNone(task.completed_at)

    def test_reopen_clears_completed_at(self):
        task = create_task(self.project, status=Task.Status.DONE)
        self.assertIsNotNone(task.completed_at)
        task.reopen()
        task.refresh_from_db()
        self.assertFalse(task.is_done)
        self.assertIsNone(task.completed_at)

    def test_toggle_status_round_trip(self):
        task = create_task(self.project)
        task.toggle_status()
        self.assertTrue(task.is_done)
        task.toggle_status()
        self.assertFalse(task.is_done)

    def test_is_overdue_for_past_open_task(self):
        task = create_task(self.project, due_date=timezone.now() - timedelta(hours=2))
        self.assertTrue(task.is_overdue)

    def test_is_not_overdue_for_future_task(self):
        task = create_task(self.project, due_date=timezone.now() + timedelta(days=1))
        self.assertFalse(task.is_overdue)

    def test_done_task_is_not_overdue(self):
        task = create_task(
            self.project,
            status=Task.Status.DONE,
            due_date=timezone.now() - timedelta(days=3),
        )
        self.assertFalse(task.is_overdue)

    def test_task_without_due_date_is_not_overdue(self):
        task = create_task(self.project)
        self.assertFalse(task.is_overdue)
        self.assertIsNone(task.days_left)

    def test_days_left_counts_calendar_days(self):
        task = create_task(self.project, due_date=timezone.now() + timedelta(days=3))
        self.assertEqual(task.days_left, 3)

    def test_queryset_for_user_isolates_other_users(self):
        other = create_user("bob")
        other_project = create_project(other, name="Работа")
        foreign_task = create_task(other_project, title="Чужая задача")
        own_task = create_task(self.project)
        ids = set(Task.objects.for_user(self.user).values_list("id", flat=True))
        self.assertIn(own_task.id, ids)
        self.assertNotIn(foreign_task.id, ids)

    def test_overdue_queryset_excludes_done_and_future(self):
        overdue = create_task(
            self.project, title="Просрочена", due_date=timezone.now() - timedelta(days=1)
        )
        create_task(self.project, title="В будущем", due_date=timezone.now() + timedelta(days=1))
        create_task(
            self.project,
            title="Выполнена",
            status=Task.Status.DONE,
            due_date=timezone.now() - timedelta(days=1),
        )
        self.assertEqual(list(Task.objects.overdue()), [overdue])

    def test_priority_ordering(self):
        low = create_task(self.project, title="Низкий", priority=Task.Priority.LOW)
        critical = create_task(
            self.project, title="Критический", priority=Task.Priority.CRITICAL
        )
        high = create_task(self.project, title="Высокий", priority=Task.Priority.HIGH)
        ordered = list(Task.objects.by_priority())
        self.assertEqual(ordered, [critical, high, low])

    def test_search_by_title_description_and_project(self):
        target = create_task(self.project, title="Сдать лабораторную")
        self.assertIn(target, Task.objects.search("лабораторную"))
        self.assertIn(target, Task.objects.search("Учёба"))
        self.assertEqual(Task.objects.search("   ").count(), 1)


class FormTests(TestCase):
    def setUp(self):
        self.user = create_user()
        self.project = create_project(self.user)

    def test_project_form_rejects_short_name(self):
        form = ProjectForm(data={"name": "A", "description": "", "color": "#6366f1"}, user=self.user)
        self.assertFalse(form.is_valid())
        self.assertIn("name", form.errors)

    def test_project_form_rejects_duplicate_name(self):
        form = ProjectForm(data={"name": "учёба", "description": "", "color": "#6366f1"}, user=self.user)
        self.assertFalse(form.is_valid())
        self.assertIn("name", form.errors)

    def test_project_form_allows_own_name_on_update(self):
        form = ProjectForm(
            data={"name": "Учёба", "description": "Новое", "color": "#6366f1"},
            instance=self.project,
            user=self.user,
        )
        self.assertTrue(form.is_valid(), form.errors)

    def test_task_form_rejects_past_due_date_for_new_task(self):
        form = TaskForm(
            data={
                "project": self.project.pk,
                "title": "Проверить дедлайн",
                "status": Task.Status.TODO,
                "priority": Task.Priority.MEDIUM,
                "due_date": local_input(timezone.now() - timedelta(days=1)),
            },
            user=self.user,
        )
        self.assertFalse(form.is_valid())
        self.assertIn("due_date", form.errors)

    def test_task_form_accepts_future_due_date(self):
        form = TaskForm(
            data={
                "project": self.project.pk,
                "title": "Проверить дедлайн",
                "status": Task.Status.TODO,
                "priority": Task.Priority.HIGH,
                "due_date": local_input(timezone.now() + timedelta(days=2)),
            },
            user=self.user,
        )
        self.assertTrue(form.is_valid(), form.errors)

    def test_task_form_rejects_short_title(self):
        form = TaskForm(
            data={
                "project": self.project.pk,
                "title": "ok",
                "status": Task.Status.TODO,
                "priority": Task.Priority.LOW,
            },
            user=self.user,
        )
        self.assertFalse(form.is_valid())
        self.assertIn("title", form.errors)

    def test_task_form_project_choices_limited_to_owner(self):
        other = create_user("bob")
        foreign = create_project(other, name="Чужой")
        form = TaskForm(user=self.user)
        self.assertNotIn(foreign, form.fields["project"].queryset)
        self.assertIn(self.project, form.fields["project"].queryset)


class AuthViewTests(TestCase):
    def test_register_creates_user_and_logs_in(self):
        response = self.client.post(
            reverse("accounts:register"),
            {
                "username": "newbie",
                "email": "newbie@example.com",
                "password1": "StrongPass!2345",
                "password2": "StrongPass!2345",
            },
        )
        self.assertRedirects(response, reverse("tasks:dashboard"))
        user = User.objects.get(username="newbie")
        self.assertEqual(user.email, "newbie@example.com")
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)

    def test_register_rejects_duplicate_email(self):
        create_user("first", email="dup@example.com")
        response = self.client.post(
            reverse("accounts:register"),
            {
                "username": "second",
                "email": "DUP@example.com",
                "password1": "StrongPass!2345",
                "password2": "StrongPass!2345",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="second").exists())

    def test_profile_requires_login(self):
        response = self.client.get(reverse("accounts:profile"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:login"), response.url)

    def test_profile_shows_user_stats(self):
        user = create_user()
        project = create_project(user)
        create_task(project, title="A")
        self.client.force_login(user)
        response = self.client.get(reverse("accounts:profile"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["stats"]["tasks"], 1)
        self.assertEqual(response.context["stats"]["projects"], 1)


class DashboardViewTests(TestCase):
    def setUp(self):
        self.user = create_user()
        self.project = create_project(self.user)
        self.client.force_login(self.user)

    def test_dashboard_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse("tasks:dashboard"))
        self.assertEqual(response.status_code, 302)

    def test_dashboard_statistics(self):
        create_task(self.project, title="В работе", status=Task.Status.IN_PROGRESS)
        create_task(
            self.project,
            title="Просрочена",
            due_date=timezone.now() - timedelta(days=1),
        )
        create_task(self.project, title="Готово", status=Task.Status.DONE)
        response = self.client.get(reverse("tasks:dashboard"))
        stats = response.context["stats"]
        self.assertEqual(stats["open"], 2)
        self.assertEqual(stats["overdue"], 1)
        self.assertEqual(stats["done"], 1)
        self.assertEqual(stats["completion_rate"], 33)

    def test_archived_project_tasks_are_excluded(self):
        project = create_project(self.user, name="Архивный", is_archived=True)
        create_task(project, title="Скрытая")
        response = self.client.get(reverse("tasks:dashboard"))
        self.assertEqual(response.context["stats"]["total"], 0)


class ProjectViewTests(TestCase):
    def setUp(self):
        self.user = create_user()
        self.other = create_user("bob")
        self.project = create_project(self.user)
        self.client.force_login(self.user)

    def test_project_detail_is_visible_for_owner(self):
        response = self.client.get(self.project.get_absolute_url())
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.project.name)

    def test_foreign_project_returns_404(self):
        foreign = create_project(self.other, name="Чужой")
        response = self.client.get(foreign.get_absolute_url())
        self.assertEqual(response.status_code, 404)

    def test_project_create_sets_owner(self):
        response = self.client.post(
            reverse("tasks:project_create"),
            {"name": "Новый проект", "description": "Описание", "color": "#22c55e"},
        )
        project = Project.objects.get(name="Новый проект")
        self.assertRedirects(response, project.get_absolute_url())
        self.assertEqual(project.owner, self.user)

    def test_duplicate_project_name_shows_error(self):
        response = self.client.post(
            reverse("tasks:project_create"),
            {"name": "Учёба", "description": "", "color": "#6366f1"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Project.objects.filter(owner=self.user).count(), 1)
        self.assertContains(response, "уже существует")

    def test_archive_toggle(self):
        response = self.client.post(
            reverse("tasks:project_toggle_archive", args=[self.project.pk])
        )
        self.assertRedirects(response, reverse("tasks:project_list"))
        self.project.refresh_from_db()
        self.assertTrue(self.project.is_archived)

    def test_get_cannot_archive(self):
        self.client.get(reverse("tasks:project_toggle_archive", args=[self.project.pk]))
        self.project.refresh_from_db()
        self.assertFalse(self.project.is_archived)

    def test_foreign_project_cannot_be_deleted(self):
        foreign = create_project(self.other, name="Чужой")
        response = self.client.post(reverse("tasks:project_delete", args=[foreign.pk]))
        self.assertEqual(response.status_code, 404)
        self.assertTrue(Project.objects.filter(pk=foreign.pk).exists())


class TaskViewTests(TestCase):
    def setUp(self):
        self.user = create_user()
        self.other = create_user("bob")
        self.project = create_project(self.user)
        self.task = create_task(self.project)
        self.client.force_login(self.user)

    def test_task_create_links_to_project(self):
        response = self.client.post(
            reverse("tasks:task_create"),
            {
                "project": self.project.pk,
                "title": "Новая задача",
                "description": "Детали",
                "status": Task.Status.IN_PROGRESS,
                "priority": Task.Priority.HIGH,
                "due_date": local_input(timezone.now() + timedelta(days=1)),
            },
        )
        new_task = Task.objects.get(title="Новая задача")
        self.assertRedirects(response, self.project.get_absolute_url())
        self.assertEqual(new_task.project, self.project)
        self.assertEqual(new_task.priority, Task.Priority.HIGH)

    def test_toggle_marks_task_done(self):
        response = self.client.post(reverse("tasks:task_toggle", args=[self.task.pk]))
        self.assertEqual(response.status_code, 302)
        self.task.refresh_from_db()
        self.assertTrue(self.task.is_done)
        self.assertIsNotNone(self.task.completed_at)

    def test_toggle_without_post_does_nothing(self):
        self.client.get(reverse("tasks:task_toggle", args=[self.task.pk]))
        self.task.refresh_from_db()
        self.assertFalse(self.task.is_done)

    def test_foreign_task_toggle_returns_404(self):
        foreign = create_project(self.other, name="Чужой")
        task = create_task(foreign, title="Чужая")
        response = self.client.post(reverse("tasks:task_toggle", args=[task.pk]))
        self.assertEqual(response.status_code, 404)
        task.refresh_from_db()
        self.assertFalse(task.is_done)

    def test_status_filter(self):
        create_task(self.project, title="Готово", status=Task.Status.DONE)
        response = self.client.get(reverse("tasks:task_list"), {"status": "done"})
        tasks = list(response.context["tasks"])
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0].title, "Готово")

    def test_priority_filter(self):
        create_task(self.project, title="Критично", priority=Task.Priority.CRITICAL)
        response = self.client.get(reverse("tasks:task_list"), {"priority": "critical"})
        self.assertEqual([t.title for t in response.context["tasks"]], ["Критично"])

    def test_project_filter(self):
        second = create_project(self.user, name="Работа")
        create_task(second, title="Рабочая")
        response = self.client.get(reverse("tasks:task_list"), {"project": second.pk})
        self.assertEqual([t.title for t in response.context["tasks"]], ["Рабочая"])

    def test_overdue_filter(self):
        create_task(
            self.project,
            title="Просрочена",
            due_date=timezone.now() - timedelta(days=2),
        )
        response = self.client.get(reverse("tasks:task_list"), {"overdue": "1"})
        self.assertEqual([t.title for t in response.context["tasks"]], ["Просрочена"])

    def test_search_filter(self):
        create_task(self.project, title="Уникальное название")
        response = self.client.get(reverse("tasks:task_list"), {"q": "уникальное"})
        self.assertEqual([t.title for t in response.context["tasks"]], ["Уникальное название"])

    def test_task_delete_removes_object(self):
        response = self.client.post(reverse("tasks:task_delete", args=[self.task.pk]))
        self.assertRedirects(response, self.project.get_absolute_url())
        self.assertFalse(Task.objects.filter(pk=self.task.pk).exists())

    def test_custom_404_page(self):
        response = self.client.get("/no-such-page/")
        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, "errors/404.html")
