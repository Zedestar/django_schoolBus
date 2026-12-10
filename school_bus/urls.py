from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from apps.common.graphql.graphql_context import CustomGraphQLView
from apps.common.graphql.schema import schema

urlpatterns = [
    path("admin/", admin.site.urls),
    # CSRF-exempt: the API is authenticated by a token in the Authorization header, never by a cookie.
    path(
        settings.GRAPHQL_PATH,
        csrf_exempt(CustomGraphQLView.as_view(schema=schema, multipart_uploads_enabled=True)),
    ),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
