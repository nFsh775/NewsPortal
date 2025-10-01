import logging
from django.contrib.sites.models import Site
from datetime import timedelta
from celery import shared_task
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils import timezone
from django.contrib.auth import get_user_model
from .models import Post, Category

logger = logging.getLogger(__name__)
User = get_user_model()


@shared_task
def send_weekly_digest():
    """Отправка еженедельного дайджеста подписчикам"""
    start_date = timezone.now() - timedelta(days=7)
    logger.info("Starting weekly digest generation...")

    site_url = getattr(settings, 'SITE_URL', 'http://localhost:8000')

    # Получаем всех пользователей с активными подписками
    users = User.objects.filter(
        categories__isnull=False,  # Используем существующее related_name
        is_active=True
    ).distinct()

    logger.info(f"Found {users.count()} users with subscriptions")

    for user in users:
        try:
            # Получаем категории, на которые подписан пользователь
            subscribed_categories = user.categories.all()

            # Находим новые статьи в подписанных категориях
            new_posts = Post.objects.filter(
                categories__in=subscribed_categories,
                created_at__gte=start_date
            ).distinct().order_by('-created_at')

            if not new_posts.exists():
                logger.info(f"No new posts for user {user.username}")
                continue

            logger.info(f"Sending digest to {user.email} with {new_posts.count()} posts")

            # Формируем контекст письма
            context = {
                'user': user,
                'posts': new_posts,
                'site_url': site_url,
            }

            # Генерируем содержимое письма
            subject = "Новые статьи за неделю в ваших подписках"
            text_body = render_to_string('account/email/weekly_digest.txt', context)
            html_body = render_to_string('account/email/weekly_digest.html', context)

            # Отправляем письмо
            email = EmailMultiAlternatives(
                subject=subject,
                body=text_body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[user.email]
            )
            email.attach_alternative(html_body, "text/html")
            email.send()

            logger.info(f"Successfully sent digest to {user.email}")

        except Exception as e:
            logger.error(f"Error sending digest to {user.email}: {str(e)}")


@shared_task
def send_notifications_to_subscribers(post_id):
    """
    Задача Celery для отправки уведомлений подписчикам
    """
    try:
        post = Post.objects.get(id=post_id)
        domain = Site.objects.get_current().domain
        subscribers_sent = set()

        for category in post.categories.all():
            for user in category.subscribers.all():
                if user.email and user not in subscribers_sent:
                    try:
                        # Формирование письма
                        subject = f'Новая новость в категории {category.name}: {post.title}'
                        html_content = render_to_string(
                            'account/email/new_post.html',
                            {
                                'post': post,
                                'user': user,
                                'domain': domain,
                                'category': category
                            }
                        )

                        # Создание и отправка письма
                        msg = EmailMultiAlternatives(
                            subject=subject,
                            body='',
                            from_email=settings.DEFAULT_FROM_EMAIL,
                            to=[user.email]
                        )
                        msg.attach_alternative(html_content, "text/html")
                        msg.send()

                        subscribers_sent.add(user)

                    except Exception as e:
                        # Логирование ошибки
                        print(f"Ошибка отправки письма для {user.email}: {e}")

    except Post.DoesNotExist:
        print(f"Пост с ID {post_id} не найден")