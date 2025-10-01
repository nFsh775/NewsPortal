"""
URL configuration for NewsPaper project.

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
from django.conf.urls.i18n import i18n_patterns

# URL-паттерны, которые НЕ должны иметь языковой префикс
urlpatterns = [
    path('i18n/', include('django.conf.urls.i18n')),
    path('admin/', admin.site.urls),

    # API routes - без языкового префикса
    path('api/', include('news.api_urls')),
    path('api-auth/', include('rest_framework.urls')),  # для авторизации API
]

# URL-паттерны, которые ДОЛЖНЫ иметь языковой префикс
urlpatterns += i18n_patterns(
    path('pages/', include('django.contrib.flatpages.urls')),
    path('news/', include('news.urls')),
    path('sign/', include('sign_app.urls')),
    path('accounts/', include('allauth.urls')),
    path('', include('protect.urls')),
)
