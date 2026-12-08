"""Представления TaskFlow: дашборд, проекты, задачи, фильтры."""

from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme

from .forms import ProjectForm, TaskForm
from .models import Project, Task

TASKS_PER_PAGE = 15
PROJECTS_PER_PAGE = 9


def home(request):
    """Лендинг для гостей, дашборд — для авторизованных пользователей."""
    if request.user.is_authenticated:
        return redirect("tasks:dashboard")
    return render(request, "landing.html")


@login_required
def dashboard(request):
    """Сводка: счётчики, просроченные и ближайшие задачи, активные проекты."""
    now = timezone.now()
    tasks = Task.objects.for_user(request.user).filter(project__is_archived=False)

    stats = {
        "open": tasks.open().count(),
        "overdue": tasks.overdue().count(),
        "due_week": tasks.due_within(7).count(),
        "done_week": tasks.filter(
            status=Task.Status.DONE,
            completed_at__gte=now - timedelta(days=7),
        ).count(),
        "total": tasks.count(),
    }
    stats["completion_rate"] = (
        round((stats["total"] - stats["open"]) * 100 / stats["total"])
        if stats["total"]
        else 0
    )
    stats["done"] = stats["total"] - stats["open"]

    projects = (
        Project.objects.for_user(request.user)
        .active()
        .annotate(
            total_count=Count("tasks", distinct=True),
            done_count=Count(
                "tasks",
                filter=Q(tasks__status=Task.Status.DONE),
                distinct=True,
            ),
        )
        .order_by("-created_at")[:6]
    )

    context = {
        "stats": stats,
        "overdue_tasks": tasks.overdue().select_related("project").order_by("due_date")[:5],
        "upcoming_tasks": tasks.due_within(7)
        .select_related("project")
        .order_by("due_date")[:6],
        "projects": projects,
    }
    return render(request, "tasks/dashboard.html", context)


@login_required
def project_list(request):
    query = request.GET.get("q", "").strip()
    show_archived = request.GET.get("archived") == "1"

    projects = Project.objects.for_user(request.user)
    if show_archived:
        projects = projects.filter(is_archived=True)
    else:
        projects = projects.filter(is_archived=False)
    if query:
        projects = projects.search(query)

    projects = projects.annotate(
        total_count=Count("tasks", distinct=True),
        done_count=Count(
            "tasks",
            filter=Q(tasks__status=Task.Status.DONE),
            distinct=True,
        ),
    ).order_by("-created_at")

    page = Paginator(projects, PROJECTS_PER_PAGE).get_page(request.GET.get("page"))
    context = {
        "page_obj": page,
        "projects": page.object_list,
        "query": query,
        "show_archived": show_archived,
        "querystring": _querystring(request),
        "archived_count": Project.objects.for_user(request.user)
        .filter(is_archived=True)
        .count(),
    }
    return render(request, "tasks/project_list.html", context)


@login_required
def project_detail(request, pk):
    project = get_object_or_404(Project.objects.for_user(request.user), pk=pk)
    tasks = project.tasks.select_related("project")

    status = request.GET.get("status", "")
    priority = request.GET.get("priority", "")
    query = request.GET.get("q", "").strip()
    ordering = request.GET.get("ordering", "-created_at")

    if status in Task.Status.values:
        tasks = tasks.filter(status=status)
    if priority in Task.Priority.values:
        tasks = tasks.filter(priority=priority)
    if query:
        tasks = tasks.search(query)

    allowed_orderings = {
        "-created_at": ("-created_at",),
        "due_date": ("due_date", "-priority"),
        "priority": ("priority", "due_date"),
        "title": ("title",),
    }
    tasks = tasks.order_by(*allowed_orderings.get(ordering, ("-created_at",)))

    page = Paginator(tasks, TASKS_PER_PAGE).get_page(request.GET.get("page"))
    all_tasks = project.tasks.all()
    context = {
        "project": project,
        "page_obj": page,
        "tasks": page.object_list,
        "status": status,
        "priority": priority,
        "query": query,
        "ordering": ordering,
        "querystring": _querystring(request),
        "status_choices": Task.Status.choices,
        "priority_choices": Task.Priority.choices,
        "counters": {
            "total": all_tasks.count(),
            "done": all_tasks.filter(status=Task.Status.DONE).count(),
            "overdue": all_tasks.overdue().count(),
        },
    }
    return render(request, "tasks/project_detail.html", context)


@login_required
def task_list(request):
    """Все задачи пользователя с фильтрами по статусу, приоритету и проекту."""
    tasks = (
        Task.objects.for_user(request.user)
        .filter(project__is_archived=False)
        .select_related("project")
    )

    status = request.GET.get("status", "")
    priority = request.GET.get("priority", "")
    project_id = request.GET.get("project", "")
    query = request.GET.get("q", "").strip()
    only_overdue = request.GET.get("overdue") == "1"

    if status in Task.Status.values:
        tasks = tasks.filter(status=status)
    if priority in Task.Priority.values:
        tasks = tasks.filter(priority=priority)
    if project_id.isdigit():
        tasks = tasks.filter(project_id=project_id)
    if query:
        tasks = tasks.search(query)
    if only_overdue:
        tasks = tasks.overdue()

    page = Paginator(tasks.order_by("-created_at"), TASKS_PER_PAGE).get_page(
        request.GET.get("page")
    )
    context = {
        "page_obj": page,
        "tasks": page.object_list,
        "projects": Project.objects.for_user(request.user)
        .filter(is_archived=False)
        .order_by("name"),
        "status": status,
        "priority": priority,
        "project_id": project_id,
        "query": query,
        "only_overdue": only_overdue,
        "querystring": _querystring(request),
        "status_choices": Task.Status.choices,
        "priority_choices": Task.Priority.choices,
        "total_count": tasks.count(),
    }
    return render(request, "tasks/task_list.html", context)


@login_required
def task_detail(request, pk):
    task = get_object_or_404(
        Task.objects.for_user(request.user).select_related("project"), pk=pk
    )
    return render(request, "tasks/task_detail.html", {"task": task})


@login_required
def project_create(request):
    form = ProjectForm(request.POST or None, user=request.user)
    if request.method == "POST" and form.is_valid():
        project = form.save(commit=False)
        project.owner = request.user
        project.save()
        messages.success(request, f"Проект «{project.name}» создан.")
        return redirect(project)
    return render(
        request,
        "tasks/project_form.html",
        {"form": form, "title": "Новый проект", "submit_label": "Создать проект"},
    )


@login_required
def project_update(request, pk):
    project = get_object_or_404(Project.objects.for_user(request.user), pk=pk)
    form = ProjectForm(request.POST or None, instance=project, user=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Проект обновлён.")
        return redirect(project)
    return render(
        request,
        "tasks/project_form.html",
        {
            "form": form,
            "project": project,
            "title": "Редактировать проект",
            "submit_label": "Сохранить изменения",
        },
    )


@login_required
def project_delete(request, pk):
    project = get_object_or_404(Project.objects.for_user(request.user), pk=pk)
    if request.method == "POST":
        name = project.name
        project.delete()
        messages.success(request, f"Проект «{name}» удалён вместе с задачами.")
        return redirect("tasks:project_list")
    return render(
        request,
        "tasks/confirm_delete.html",
        {
            "object": project,
            "title": "Удалить проект?",
            "warning": "Все задачи проекта будут удалены без возможности восстановления.",
            "cancel_url": project.get_absolute_url(),
        },
    )


@login_required
def project_toggle_archive(request, pk):
    project = get_object_or_404(Project.objects.for_user(request.user), pk=pk)
    if request.method == "POST":
        project.is_archived = not project.is_archived
        project.save(update_fields=["is_archived"])
        state = "в архиве" if project.is_archived else "возвращён в работу"
        messages.success(request, f"Проект «{project.name}» {state}.")
    return _redirect_back(request, "tasks:project_list")


@login_required
def task_create(request):
    initial = {}
    project_id = request.GET.get("project", "")
    if project_id.isdigit() and Project.objects.for_user(request.user).filter(
        pk=project_id
    ).exists():
        initial["project"] = project_id

    form = TaskForm(request.POST or None, user=request.user, initial=initial)
    if request.method == "POST" and form.is_valid():
        task = form.save()
        messages.success(request, f"Задача «{task.title}» добавлена.")
        return redirect(task.project)

    has_projects = Project.objects.for_user(request.user).active().exists()
    return render(
        request,
        "tasks/task_form.html",
        {
            "form": form,
            "title": "Новая задача",
            "submit_label": "Создать задачу",
            "has_projects": has_projects,
        },
    )


@login_required
def task_update(request, pk):
    task = get_object_or_404(Task.objects.for_user(request.user), pk=pk)
    form = TaskForm(request.POST or None, instance=task, user=request.user)
    if request.method == "POST" and form.is_valid():
        task = form.save()
        messages.success(request, "Задача обновлена.")
        return redirect(task)
    return render(
        request,
        "tasks/task_form.html",
        {
            "form": form,
            "task": task,
            "title": "Редактировать задачу",
            "submit_label": "Сохранить изменения",
            "has_projects": True,
        },
    )


@login_required
def task_delete(request, pk):
    task = get_object_or_404(Task.objects.for_user(request.user), pk=pk)
    if request.method == "POST":
        project = task.project
        title = task.title
        task.delete()
        messages.success(request, f"Задача «{title}» удалена.")
        return redirect(project)
    return render(
        request,
        "tasks/confirm_delete.html",
        {
            "object": task,
            "title": "Удалить задачу?",
            "warning": "Действие нельзя отменить.",
            "cancel_url": task.get_absolute_url(),
        },
    )


@login_required
def task_toggle(request, pk):
    """POST-переключатель статуса: выполнить / вернуть в работу."""
    task = get_object_or_404(Task.objects.for_user(request.user), pk=pk)
    if request.method == "POST":
        task.toggle_status()
        if task.is_done:
            messages.success(request, f"Задача «{task.title}» выполнена. Так держать!")
        else:
            messages.info(request, f"Задача «{task.title}» возвращена в работу.")
    return _redirect_back(request, "tasks:task_list")


def _redirect_back(request, fallback: str):
    next_url = request.POST.get("next") or request.GET.get("next")
    if next_url and url_has_allowed_host_and_scheme(
        next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return HttpResponseRedirect(next_url)
    return redirect(fallback)


def _querystring(request) -> str:
    """Строка GET-параметров без page — для ссылок пагинации."""
    params = request.GET.copy()
    params.pop("page", None)
    return params.urlencode()
