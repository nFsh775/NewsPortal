from rest_framework import viewsets, permissions
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters
from .models import Post, Category
from .serializers import PostSerializer, PostCreateSerializer


class NewsViewSet(viewsets.ModelViewSet):
    """
    ViewSet для новостей (post_type='NW')
    Авторизованные: все операции (POST, PUT, DELETE)
    Неавторизованные: только чтение (GET, HEAD, OPTIONS)
    """
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['categories', 'created_at']
    search_fields = ['title', 'text']
    ordering_fields = ['created_at', 'rating']
    ordering = ['-created_at']  # сортировка по умолчанию

    def get_queryset(self):
        # Базовый queryset - только новости
        queryset = Post.objects.filter(post_type='NW')

        # Дополнительная фильтрация по query parameters
        category_id = self.request.query_params.get('category')
        if category_id:
            queryset = queryset.filter(categories__id=category_id)

        date_from = self.request.query_params.get('date_from')
        if date_from:
            queryset = queryset.filter(created_at__gte=date_from)

        date_to = self.request.query_params.get('date_to')
        if date_to:
            queryset = queryset.filter(created_at__lte=date_to)

        return queryset

    def get_serializer_class(self):
        if self.action == 'create':
            return PostCreateSerializer
        return PostSerializer

    def perform_create(self, serializer):
        # Автоматически устанавливаем тип "новость" и автора
        from .models import Author
        author, created = Author.objects.get_or_create(user=self.request.user)
        serializer.save(author=author, post_type='NW')


class ArticlesViewSet(viewsets.ModelViewSet):
    """
    ViewSet для статей (post_type='AR')
    Авторизованные: все операции (POST, PUT, DELETE)
    Неавторизованные: только чтение (GET, HEAD, OPTIONS)
    """
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['categories', 'created_at']
    search_fields = ['title', 'text']
    ordering_fields = ['created_at', 'rating']
    ordering = ['-created_at']  # сортировка по умолчанию

    def get_queryset(self):
        # Базовый queryset - только статьи
        queryset = Post.objects.filter(post_type='AR')

        # Дополнительная фильтрация по query parameters
        category_id = self.request.query_params.get('category')
        if category_id:
            queryset = queryset.filter(categories__id=category_id)

        date_from = self.request.query_params.get('date_from')
        if date_from:
            queryset = queryset.filter(created_at__gte=date_from)

        date_to = self.request.query_params.get('date_to')
        if date_to:
            queryset = queryset.filter(created_at__lte=date_to)

        return queryset

    def get_serializer_class(self):
        if self.action == 'create':
            return PostCreateSerializer
        return PostSerializer

    def perform_create(self, serializer):
        # Автоматически устанавливаем тип "статья" и автора
        from .models import Author
        author, created = Author.objects.get_or_create(user=self.request.user)
        serializer.save(author=author, post_type='AR')