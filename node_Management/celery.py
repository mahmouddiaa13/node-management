import os
from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'node_Management.settings')
app = Celery('node_Management')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()
