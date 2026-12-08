"""Демонстрационные данные для защиты проекта.

Команда идемпотентна: повторный запуск обновляет существующие записи.
"""

import os
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from tasks.models import Project, Task

User = get_user_model()


class Command(BaseCommand):
    help = "Создаёт демо-пользователя с проектами и задачами"

    def add_arguments(self, parser):
        parser.add_argument("--username", default="demo")
        parser.add_argument(
            "--password",
            default=os.getenv("DEMO_PASSWORD", "demo12345"),
            help="Пароль демо-пользователя (по умолчанию из DEMO_PASSWORD или demo12345)",
        )

    def handle(self, *args, **options):
        username = options["username"]
        password = options["password"]

        user, created = User.objects.get_or_create(
            username=username,
            defaults={"email": f"{username}@taskflow.local"},
        )
        if created:
            user.set_password(password)
            user.save(update_fields=["password"])
            self.stdout.write(self.style.SUCCESS(f"Создан пользователь {username}"))
        else:
            self.stdout.write(f"Пользователь {username} уже существует — данные обновлены")

        now = timezone.now()
        projects = [
            {
                "name": "Учёба",
                "description": "Домашние задания, лабораторные и подготовка к защите проекта.",
                "color": "#7c8cff",
                "tasks": [
                    ("Сдать лабораторную по Django", Task.Priority.HIGH, Task.Status.IN_PROGRESS,
                     now + timedelta(days=2), "Проверить миграции и тесты перед сдачей."),
                    ("Подготовить презентацию проекта", Task.Priority.CRITICAL, Task.Status.TODO,
                     now + timedelta(hours=20), "10 слайдов по структуре из ТЗ."),
                    ("Прочитать главу про ORM", Task.Priority.MEDIUM, Task.Status.TODO,
                     None, "QuerySet, select_related, annotate."),
                    ("Настроить Docker Compose", Task.Priority.HIGH, Task.Status.DONE,
                     now - timedelta(days=4), "PostgreSQL + web, healthcheck и volume."),
                ],
            },
            {
                "name": "Работа",
                "description": "Рабочие созвоны, отчёты и задачи по текущему спринту.",
                "color": "#3ddc97",
                "tasks": [
                    ("Созвон с командой", Task.Priority.MEDIUM, Task.Status.DONE,
                     now - timedelta(days=2), "Обсудили план на неделю."),
                    ("Проверить отчёт за квартал", Task.Priority.HIGH, Task.Status.IN_PROGRESS,
                     now - timedelta(days=1), "Сверить цифры с бухгалтерией."),
                    ("Обновить резюме", Task.Priority.LOW, Task.Status.TODO,
                     now + timedelta(days=5), "Добавить проект TaskFlow."),
                ],
            },
            {
                "name": "Личное",
                "description": "Бытовые дела и планы на неделю.",
                "color": "#f5c451",
                "tasks": [
                    ("Записаться к врачу", Task.Priority.MEDIUM, Task.Status.TODO,
                     now + timedelta(hours=4), None),
                    ("Купить продукты", Task.Priority.LOW, Task.Status.TODO,
                     None, "Молоко, хлеб, овощи."),
                    ("Продлить подписку на курсы", Task.Priority.LOW, Task.Status.DONE,
                     now - timedelta(days=6), None),
                ],
            },
            {
                "name": "Архив идей",
                "description": "Идеи, которые пока отложены.",
                "color": "#a78bfa",
                "is_archived": True,
                "tasks": [
                    ("Пет-проект: трекер привычек", Task.Priority.LOW, Task.Status.TODO,
                     None, "Подумать над MVP."),
                ],
            },
        ]

        for data in projects:
            tasks = data["tasks"]
            project, _ = Project.objects.update_or_create(
                owner=user,
                name=data["name"],
                defaults={
                    "description": data["description"],
                    "color": data["color"],
                    "is_archived": data.get("is_archived", False),
                },
            )
            for title, priority, status, due_date, description in tasks:
                completed_at = (
                    now - timedelta(days=3)
                    if status == Task.Status.DONE
                    else None
                )
                Task.objects.update_or_create(
                    project=project,
                    title=title,
                    defaults={
                        "priority": priority,
                        "status": status,
                        "due_date": due_date,
                        "completed_at": completed_at,
                        "description": description or "",
                    },
                )
            self.stdout.write(
                f"  • {project.name}: {project.tasks.count()} задач"
            )

        self.stdout.write(self.style.SUCCESS("Демо-данные готовы."))
        self.stdout.write(
            f"Вход: {username} / {password}  (пароль можно изменить после входа)"
        )
