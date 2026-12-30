from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path

from common.media import serve_media

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/", include("accounts.urls")),
    path("api/profile/", include("profiles.urls")),
    path("api/learning/", include("learning.urls")),
    path("api/notifications/", include("notifications.urls")),
    path("api/", include("administration.urls")),
    path("api/meetings/", include("meetings.urls")),
    path("api/mails/", include("mails.urls")),
    path("api/closet/", include("closet.urls")),
    path("api/student-performance/", include("student_performance.urls")),
    path("api/planning/", include("planning.urls")),
]
if settings.DEBUG:
    urlpatterns.append(re_path(r"^media/(?P<path>.*)$", serve_media))
