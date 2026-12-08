"""Формы TaskFlow с валидацией пользовательского ввода."""

from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone

from .models import Project, Task


class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = ["name", "description", "color"]
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "Например, Учёба"}),
            "description": forms.Textarea(
                attrs={"rows": 4, "placeholder": "Коротко о целях проекта"}
            ),
            "color": forms.TextInput(attrs={"type": "color", "class": "color-input"}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

    def clean_name(self) -> str:
        name = self.cleaned_data["name"].strip()
        if len(name) < 2:
            raise ValidationError("Название проекта должно быть не короче 2 символов.")
        if self.user is not None:
            duplicates = Project.objects.filter(owner=self.user)
            if self.instance.pk:
                duplicates = duplicates.exclude(pk=self.instance.pk)
            # Сравниваем в Python: SQLite не умеет регистронезависимый поиск по кириллице.
            if any(
                existing.casefold() == name.casefold()
                for existing in duplicates.values_list("name", flat=True)
            ):
                raise ValidationError("Проект с таким названием уже существует.")
        return name


class TaskForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = ["project", "title", "description", "status", "priority", "due_date"]
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "Что нужно сделать?"}),
            "description": forms.Textarea(
                attrs={"rows": 5, "placeholder": "Детали, критерии готовности, ссылки"}
            ),
            "due_date": forms.DateTimeInput(
                attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"
            ),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user is not None:
            self.fields["project"].queryset = Project.objects.for_user(user).active()
            self.fields["project"].empty_label = "Выберите проект"
        self.fields["due_date"].input_formats = ["%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M"]
        self.fields["due_date"].help_text = "Можно оставить пустым, если дедлайна нет."

    def clean_title(self) -> str:
        title = self.cleaned_data["title"].strip()
        if len(title) < 3:
            raise ValidationError("Название задачи должно быть не короче 3 символов.")
        return title

    def clean(self):
        cleaned = super().clean()
        due_date = cleaned.get("due_date")
        # Дедлайн в прошлом нельзя ставить новой задаче. У существующей задачи
        # дату можно не менять, даже если она уже просрочена.
        if due_date and self.instance.pk is None and due_date < timezone.now():
            self.add_error("due_date", "Дедлайн не может быть в прошлом.")
        return cleaned
