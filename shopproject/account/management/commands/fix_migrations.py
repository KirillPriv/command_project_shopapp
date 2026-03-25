from django.core.management.base import BaseCommand
from django.db import connection


class Command(BaseCommand):
    help = "Remove account migrations records"

    def handle(self, *args, **options):
        with connection.cursor() as cursor:
            cursor.execute("DELETE FROM django_migrations WHERE app='account'")
        self.stdout.write("Migrations records removed")
