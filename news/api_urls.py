from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .viewsets import NewsViewSet, ArticlesViewSet

router = DefaultRouter()
router.register(r'news', NewsViewSet, basename='api-news')
router.register(r'articles', ArticlesViewSet, basename='api-articles')

urlpatterns = [
    path('', include(router.urls)),
]