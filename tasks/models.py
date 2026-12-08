"""Модели и бизнес-логика TaskFlow: проекты, задачи, дедлайны."""

from datetime import timedelta

from django.conf import settings
from django.core.validators import RegexValidator
from django.db import connection, models
from django.db.models import Case, IntegerField, Q, Value, When
from django.urls import reverse
from django.utils import timezone

HEX_COLOR_VALIDATOR = RegexValidator(
    regex=r"^#[0-9a-fA-F]{6}$",
    message="Цвет должен быть в формате HEX, например #6366f1.",
)


def search_queryset(queryset, query: str, fields: tuple[str, ...]):
    """Регистронезависимый поиск по нескольким полям.

    PostgreSQL делает это силами БД (ILIKE). SQLite не умеет складывать
    регистр кириллицы, поэтому для него фильтруем в Python — иначе поиск
    по русскоязычным названиям в режиме разработки работает неверно.
    """
    query = (query or "").strip()
    if not query:
        return queryset

    if connection.vendor == "sqlite":
        needle = query.casefold()
        matched_ids = [
            row[0]
            for row in queryset.values_list("pk", *fields)
            if needle in " ".join(str(part or "") for part in row[1:]).casefold()
        ]
        return queryset.filter(pk__in=matched_ids)

    condition = Q()
    for field in fields:
        condition |= Q(**{f"{field}__icontains": query})
    return queryset.filter(condition)


class ProjectQuerySet(models.QuerySet):
    """Запросы по проектам с учётом владельца и архива."""

    def for_user(self, user):
        if not user.is_authenticated:
            return self.none()
        return self.filter(owner=user)

    def active(self):
        return self.filter(is_archived=False)

    def search(self, query: str):
        return search_queryset(self, query, ("name", "description"))


class Project(models.Model):
    """Проект — контейнер для задач, принадлежащий одному пользователю."""

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="projects",
        verbose_name="Владелец",
    )
    name = models.CharField("Название", max_length=120)
    description = models.TextField("Описание", blank=True)
    color = models.CharField(
        "Цвет",
        max_length=7,
        default="#6366f1",
        validators=[HEX_COLOR_VALIDATOR],
    )
    is_archived = models.BooleanField("В архиве", default=False)
    created_at = models.DateTimeField("Создан", auto_now_add=True)

    objects = ProjectQuerySet.as_manager()

    class Meta:
        verbose_name = "Проект"
        verbose_name_plural = "Проекты"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "name"],
                name="unique_project_name_per_owner",
            ),
        ]

    def __str__(self) -> str:
        return self.name

    def get_absolute_url(self) -> str:
        return reverse("tasks:project_detail", args=[self.pk])

    @property
    def progress(self) -> int:
        """Процент выполненных задач (0, если задач нет)."""
        total = self.tasks.count()
        if not total:
            return 0
        done = self.tasks.filter(status=Task.Status.DONE).count()
        return round(done * 100 / total)

    @property
    def open_tasks_count(self) -> int:
        return self.tasks.exclude(status=Task.Status.DONE).count()


class TaskQuerySet(models.QuerySet):
    """Переиспользуемые запросы по задачам."""

    def for_user(self, user):
        if not user.is_authenticated:
            return self.none()
        return self.filter(project__owner=user)

    def open(self):
        return self.exclude(status=Task.Status.DONE)

    def overdue(self):
        return self.open().filter(due_date__lt=timezone.now())

    def due_within(self, days: int):
        now = timezone.now()
        return self.open().filter(due_date__gte=now, due_date__lt=now + timedelta(days=days))

    def search(self, query: str):
        return search_queryset(self, query, ("title", "description", "project__name"))

    def by_priority(self):
        """Сортировка по важности, затем по ближайшему дедлайну."""
        model = self.model
        rank = Case(
            When(priority=model.Priority.CRITICAL, then=Value(0)),
            When(priority=model.Priority.HIGH, then=Value(1)),
            When(priority=model.Priority.MEDIUM, then=Value(2)),
            When(priority=model.Priority.LOW, then=Value(3)),
            default=Value(4),
            output_field=IntegerField(),
        )
        return self.annotate(priority_rank=rank).order_by("priority_rank", "due_date")


class Task(models.Model):
    """Задача проекта с приоритетом, статусом и дедлайном."""

    class Status(models.TextChoices):
        TODO = "todo", "К выполнению"
        IN_PROGRESS = "in_progress", "В работе"
        DONE = "done", "Готово"

    class Priority(models.TextChoices):
        LOW = "low", "Низкий"
        MEDIUM = "medium", "Средний"
        HIGH = "high", "Высокий"
        CRITICAL = "critical", "Критический"

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name="tasks",
        verbose_name="Проект",
    )
    title = models.CharField("Название", max_length=200)
    description = models.TextField("Описание", blank=True)
    status = models.CharField(
        "Статус",
        max_length=16,
        choices=Status.choices,
        default=Status.TODO,
    )
    priority = models.CharField(
        "Приоритет",
        max_length=16,
        choices=Priority.choices,
        default=Priority.MEDIUM,
    )
    due_date = models.DateTimeField("Дедлайн", null=True, blank=True)
    completed_at = models.DateTimeField("Выполнена", null=True, blank=True)
    created_at = models.DateTimeField("Создана", auto_now_add=True)
    updated_at = models.DateTimeField("Обновлена", auto_now=True)

    objects = TaskQuerySet.as_manager()

    class Meta:
        verbose_name = "Задача"
        verbose_name_plural = "Задачи"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["project", "status"], name="task_project_status_idx"),
            models.Index(fields=["due_date"], name="task_due_date_idx"),
        ]

    def __str__(self) -> str:
        return self.title

    def get_absolute_url(self) -> str:
        return reverse("tasks:task_detail", args=[self.pk])

    def save(self, *args, **kwargs):
        """Автоматически ведёт completed_at при смене статуса."""
        if self.status == self.Status.DONE and self.completed_at is None:
            self.completed_at = timezone.now()
        elif self.status != self.Status.DONE:
            self.completed_at = None
        super().save(*args, **kwargs)

    def mark_done(self, commit: bool = True) -> None:
        self.status = self.Status.DONE
        self.completed_at = timezone.now()
        if commit:
            self.save(update_fields=["status", "completed_at", "updated_at"])

    def reopen(self, commit: bool = True) -> None:
        self.status = self.Status.TODO
        self.completed_at = None
        if commit:
            self.save(update_fields=["status", "completed_at", "updated_at"])

    def toggle_status(self) -> None:
        """Переключает задачу между «Готово» и «К выполнению»."""
        if self.status == self.Status.DONE:
            self.reopen()
        else:
            self.mark_done()

    @property
    def is_done(self) -> bool:
        return self.status == self.Status.DONE

    @property
    def is_overdue(self) -> bool:
        """Просрочена ли задача (дедлайн в прошлом и работа не закрыта)."""
        return bool(
            self.due_date
            and not self.is_done
            and self.due_date < timezone.now()
        )

    @property
    def days_left(self) -> int | None:
        """Сколько дней осталось до дедлайна (может быть отрицательным)."""
        if not self.due_date:
            return None
        due = self.due_date
        if timezone.is_aware(due):
            due = timezone.localtime(due)
        return (due.date() - timezone.localdate()).days

    @property
    def is_due_today(self) -> bool:
        return self.days_left == 0
