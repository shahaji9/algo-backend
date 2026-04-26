"""
URL configuration for s2trade project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include

admin.site.site_header = 'S2Trade' # default: "Django Administration"
admin.site.index_title = 'S2Trade' # default: "Site administration"
admin.site.site_title = 'S2Trade' # default: "Django site admin"


urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/accounts/', include('s2trade.apps.accounts.urls')),
    path('api/broker/', include('s2trade.apps.broker.urls')),
    path('api/strategy/', include('s2trade.apps.strategy.urls')),
    path('api/permission_management/', include('s2trade.apps.permission_management.urls')),
    path('api/logs/', include('s2trade.apps.logs.urls')),
    path('api/configurations/', include('s2trade.apps.configurations.urls')),
]
