from celery import shared_task, Task
import time
import logging
from .services import NodeService

logger = logging.getLogger(__name__)

class BaseTaskWithRetry(Task):
    autoretry_for = (Exception,)
    retry_kwargs = {'max_retries': 3, 'countdown': 5}
    retry_backoff = True
    retry_backoff_max = 60
    retry_jitter = True

@shared_task(bind=True, base=BaseTaskWithRetry)
def async_find_path(self, from_name, to_name):
    try:
        logger.info(f"[Task Start] async_find_path from {from_name} to {to_name}")
        time.sleep(5)
        result = NodeService.find_path(from_name, to_name)
        logger.info(f"[Task End] Result: {result}")
        return result
    except Exception as e:
        logger.error(f"[Task Error] {e}", exc_info=True)
        raise self.retry(exc=e)
