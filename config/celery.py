import os
from celery import Celery
from celery.schedules import crontab
from django.core.management import call_command

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
app = Celery('config')
# - namespace='CELERY' means all celery-related configuration keys
#   should have a `CELERY_` prefix.
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()


@app.task(name="flush_expired_tokens_task")
def flush_expired_tokens_task():
    call_command('flushexpiredtokens')


# 2. Reference your custom task in the schedule
app.conf.beat_schedule = {
    'flush-expired-tokens-every-midnight': {
        'task': 'flush_expired_tokens_task', # Matches the name above
        'schedule': crontab(hour=0, minute=0),
    },
}
