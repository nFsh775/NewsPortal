from django.utils import timezone
from datetime import timedelta
from django.db.models.signals import m2m_changed
from django.dispatch import receiver
from .models import Post,PostCategory
from .tasks import send_notifications_to_subscribers  # Импортируем Celery task


@receiver(m2m_changed, sender=Post.categories.through)
def notify_about_new_post(sender, instance, action, **kwargs):
    """
    Сигнал для отправки уведомлений при создании новости
    """
    if action == "post_add" and instance.post_type == 'NW':
        # Запускаем асинхронную задачу в Celery
        send_notifications_to_subscribers.delay(instance.id)


@receiver(m2m_changed, sender=Post)
def check_news_limit(sender, instance, **kwargs):
    if instance.pk is None and instance.post_type == 'NW':
        twenty_four_hours_ago = timezone.now() - timedelta(hours=24)
        news_count = Post.objects.filter(
            author=instance.author,
            post_type='NW',
            created_at__gte=twenty_four_hours_ago
        ).count()

        if news_count >= 3:
            from django.core.exceptions import ValidationError
            raise ValidationError('Вы превысили лимит публикаций (3 новости в сутки)')