"""Регистрация, вход и профиль пользователя."""

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils import timezone

from tasks.models import Project, Task

from .forms import RegisterForm


def register(request):
    if request.user.is_authenticated:
        return redirect("tasks:dashboard")

    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(
            request, f"Добро пожаловать, {user.username}! Аккаунт создан."
        )
        return redirect("tasks:dashboard")
    return render(request, "accounts/register.html", {"form": form})


@login_required
def profile(request):
    tasks = Task.objects.for_user(request.user)
    projects = Project.objects.for_user(request.user)
    context = {
        "stats": {
            "projects": projects.count(),
            "tasks": tasks.count(),
            "done": tasks.filter(status=Task.Status.DONE).count(),
            "overdue": tasks.overdue().count(),
        },
        "member_since": request.user.date_joined,
        "recent": tasks.filter(status=Task.Status.DONE)
        .select_related("project")
        .order_by("-completed_at")[:5],
        "today": timezone.localdate(),
    }
    return render(request, "accounts/profile.html", context)
