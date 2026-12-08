"""Корневые маршруты проекта TaskFlow."""

from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "TaskFlow — администрирование"
admin.site.site_title = "TaskFlow"
admin.site.index_title = "Управление данными"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("", include("tasks.urls")),
]

handler403 = "config.views.error_403"
handler404 = "config.views.error_404"
handler500 = "config.views.error_500"
