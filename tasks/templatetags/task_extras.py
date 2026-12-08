"""Небольшие фильтры для шаблонов."""

from django import template

register = template.Library()


@register.filter
def percent(done, total):
    """Процент done от total, безопасный к нулю и строкам."""
    try:
        done, total = int(done), int(total)
    except (TypeError, ValueError):
        return 0
    return round(done * 100 / total) if total else 0


@register.filter
def kind_label(value):
    """Человекочитаемый тип объекта для страницы удаления."""
    return "проект" if value == "project" else "задачу"
