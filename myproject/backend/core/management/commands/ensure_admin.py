import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Create or update the admin superuser for the Django admin panel.'

    def add_arguments(self, parser):
        parser.add_argument('--username', default=os.getenv('ADMIN_USERNAME', 'admin'))
        parser.add_argument('--password', default=os.getenv('ADMIN_PASSWORD', 'admin'))
        parser.add_argument('--email', default=os.getenv('ADMIN_EMAIL', 'admin@zanzibarutalii.com'))

    def handle(self, *args, **options):
        username = options['username']
        password = options['password']
        email = options['email']
        User = get_user_model()

        user, created = User.objects.get_or_create(
            username=username,
            defaults={'email': email, 'is_staff': True, 'is_superuser': True},
        )
        user.email = email
        user.is_staff = True
        user.is_superuser = True
        user.set_password(password)
        user.save()

        action = 'Created' if created else 'Updated'
        self.stdout.write(self.style.SUCCESS(f'{action} admin user "{username}".'))