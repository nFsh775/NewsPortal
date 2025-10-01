from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView, TemplateView
from django.urls import reverse_lazy, reverse
from django.shortcuts import render, redirect, get_object_or_404
from django.core.paginator import Paginator
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.cache import cache
from django.utils.translation import gettext as _
from django.http import HttpResponse
from django.utils import timezone
import pytz

from .models import Post, Category
from .filters import PostFilter
from .forms import PostForm, SearchForm


def get_user_timezone_time(request):
    """Получаем текущее время с учетом часового пояса пользователя"""
    try:
        # Получаем часовой пояс из сессии или используем UTC по умолчанию
        user_timezone = request.session.get('django_timezone', 'UTC')
        tz = pytz.timezone(user_timezone)
        return timezone.now().astimezone(tz)
    except (pytz.UnknownTimeZoneError, AttributeError):
        # Если часовой пояс неизвестен или возникла ошибка, используем UTC
        return timezone.now()


class PostsList(ListView):
    model = Post
    ordering = '-created_at'
    template_name = 'news.html'
    context_object_name = 'posts'
    paginate_by = 10

    def get_queryset(self):
        queryset = super().get_queryset()
        self.filterset = PostFilter(self.request.GET, queryset)
        return self.filterset.qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        posts = self.get_queryset()

        # Используем функцию для получения времени с учетом часового пояса
        current_time = get_user_timezone_time(self.request)

        context.update({
            'models': posts,
            'current_time': current_time,
            'timezones': pytz.common_timezones,
            'filterset': self.filterset,
            'posts': posts,
        })

        return context

    def post(self, request, *args, **kwargs):
        request.session['django_timezone'] = request.POST['timezone']
        return redirect('news:posts_list')


class PostDetail(DetailView):
    model = Post
    template_name = 'new.html'
    context_object_name = 'post'

    def get_object(self, *args, **kwargs):
        obj = cache.get(f'product-{self.kwargs["pk"]}', None)
        if not obj:
            obj = super().get_object(queryset=self.queryset)
            cache.set(f'product-{self.kwargs["pk"]}', obj)
        return obj

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        post = self.get_object()

        current_time = get_user_timezone_time(self.request)

        context.update({
            'post': post,
            'current_time': current_time,
            'timezones': pytz.common_timezones,
        })

        return context

    def post(self, request, *args, **kwargs):
        request.session['django_timezone'] = request.POST['timezone']
        return redirect('news:post_detail', pk=self.kwargs['pk'])


class PostCreate(PermissionRequiredMixin, CreateView):
    form_class = PostForm
    model = Post
    template_name = 'post_edit.html'

    def get_permission_required(self):
        post_type = self.kwargs.get('post_type')
        if post_type == 'news':
            return ['news.add_post']
        return ['news.add_post']

    def form_valid(self, form):
        post = form.save(commit=False)
        if 'news/create' in self.request.path:
            post.post_type = 'NW'
        elif 'articles/create' in self.request.path:
            post.post_type = 'AR'
        post.save()
        form.save_m2m()
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('news:post_detail', kwargs={'pk': self.object.pk})

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        current_time = get_user_timezone_time(self.request)

        context.update({
            'current_time': current_time,
            'timezones': pytz.common_timezones,
        })

        return context

    def post(self, request, *args, **kwargs):
        if 'timezone' in request.POST:
            request.session['django_timezone'] = request.POST['timezone']
            return redirect('news:post_create')
        return super().post(request, *args, **kwargs)


class PostUpdate(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    form_class = PostForm
    model = Post
    template_name = 'post_edit.html'
    success_url = reverse_lazy('posts_list')
    login_url = reverse_lazy('login')

    def get_permission_required(self):
        post = self.get_object()
        if post.post_type == 'news':
            return ['news.change_post']
        return ['news.change_post']

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        post = self.get_object()

        current_time = get_user_timezone_time(self.request)

        context.update({
            'post_type': self.kwargs.get('post_type'),
            'post': post,
            'current_time': current_time,
            'timezones': pytz.common_timezones,
        })

        return context

    def get_queryset(self):
        queryset = super().get_queryset()
        self.filterset = PostFilter(self.request.GET, queryset)
        return self.filterset.qs

    def form_valid(self, form):
        post = form.save()
        return redirect('news:posts_list')

    def post(self, request, *args, **kwargs):
        if 'timezone' in request.POST:
            request.session['django_timezone'] = request.POST['timezone']
            return redirect('news:post_update', pk=self.kwargs['pk'])
        return super().post(request, *args, **kwargs)


class PostDelete(DeleteView):
    model = Post
    template_name = 'post_delete.html'
    success_url = reverse_lazy('posts_list')

    def get_queryset(self):
        queryset = super().get_queryset()
        self.filterset = PostFilter(self.request.GET, queryset)
        return self.filterset.qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        post = self.get_object()

        current_time = get_user_timezone_time(self.request)

        context.update({
            'post_type': self.kwargs.get('post_type'),
            'post': post,
            'current_time': current_time,
            'timezones': pytz.common_timezones,
        })

        return context

    def post(self, request, *args, **kwargs):
        if 'timezone' in request.POST:
            request.session['django_timezone'] = request.POST['timezone']
            return redirect('news:post_delete', pk=self.kwargs['pk'])
        return super().post(request, *args, **kwargs)


class SearchView(TemplateView):
    template_name = 'search.html'
    paginate_by = 10

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        form = SearchForm(self.request.GET or None)
        queryset = Post.objects.all().order_by('-created_at')

        if form.is_valid():
            data = form.cleaned_data

            if data.get('title'):
                queryset = queryset.filter(title__icontains=data['title'])

            if data.get('author'):
                queryset = queryset.filter(author__user__username=data['author'])

            if data.get('created_after'):
                queryset = queryset.filter(created_at__gte=data['created_after'])

        paginator = Paginator(queryset, self.paginate_by)
        page_number = self.request.GET.get('page')
        page_obj = paginator.get_page(page_number)

        current_time = get_user_timezone_time(self.request)

        context.update({
            'form': form,
            'posts': page_obj.object_list,
            'page_obj': page_obj,
            'paginator': paginator,
            'current_time': current_time,
            'timezones': pytz.common_timezones,
        })

        return context

    def post(self, request, *args, **kwargs):
        request.session['django_timezone'] = request.POST['timezone']
        return redirect('news:search')


class CategoryListView(ListView):
    model = Post
    template_name = 'news/category_list.html'
    context_object_name = 'category_news_list'

    def get_queryset(self):
        self.category = get_object_or_404(Category, pk=self.kwargs['pk'])
        queryset = Post.objects.filter(categories=self.category).order_by('-created_at')
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        category = self.category
        posts = self.get_queryset()

        current_time = get_user_timezone_time(self.request)

        context.update({
            'is_not_subscriber': self.request.user not in self.category.subscribers.all(),
            'category': category,
            'posts': posts,
            'current_time': current_time,
            'timezones': pytz.common_timezones,
        })

        return context

    def post(self, request, *args, **kwargs):
        request.session['django_timezone'] = request.POST['timezone']
        return redirect('news:category_list', pk=self.kwargs['pk'])


class CategoryDetailView(DetailView):
    model = Category
    template_name = 'news/category_detail.html'
    context_object_name = 'category'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        category = self.get_object()

        current_time = get_user_timezone_time(self.request)

        context.update({
            'category': category,
            'current_time': current_time,
            'timezones': pytz.common_timezones,
        })

        if self.request.user.is_authenticated:
            context['is_subscribed'] = self.request.user in self.object.subscribers.all()

        return context

    def post(self, request, *args, **kwargs):
        request.session['django_timezone'] = request.POST['timezone']
        return redirect('news:category_detail', pk=self.kwargs['pk'])


@login_required
def subscribe(request, category_id):
    category = get_object_or_404(Category, id=category_id)
    user = request.user

    if user in category.subscribers.all():
        category.subscribers.remove(user)
        messages.success(request, _('You have unsubscribed from the category %s') % category.name)
    else:
        category.subscribers.add(user)
        messages.success(request, _('You have subscribed to the category %s') % category.name)

    return redirect('news:category_detail', pk=category_id)
