from django.core.management.base import BaseCommand

from signals.services import SignalService


class Command(BaseCommand):
    help = "Expire signals whose current revision expiry time has passed."

    def handle(self, *args, **options):
        count = SignalService.expire_due()
        self.stdout.write(self.style.SUCCESS(f"Expired {count} signal(s)."))
