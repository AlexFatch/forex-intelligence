from celery import shared_task

from .services import SignalService


@shared_task
def expire_due_signals() -> int:
    return SignalService.expire_due()
