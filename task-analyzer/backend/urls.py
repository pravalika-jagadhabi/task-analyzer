from django.contrib import admin
from django.urls import path, include
from django.views.generic import RedirectView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/tasks/', include('tasks.urls')),
    # Redirect root to frontend index
    path('', RedirectView.as_view(url='/static/index.html', permanent=False)),
]
