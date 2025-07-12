from django.contrib import admin
from django.urls import include, path
from django.conf import settings
from django.conf.urls.static import static
from graphene_django.views import GraphQLView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('user/', include('user.urls')),
    path('graphql/', GraphQLView.as_view(graphiql=True), name='graphql')
]


urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
