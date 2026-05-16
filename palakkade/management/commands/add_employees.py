from django.core.management.base import BaseCommand
from palakkade.models import CustomUser, Employee, Cluster
import random

class Command(BaseCommand):
    help = 'Adds 20 sample employees with unique usernames and random cluster assignments'

    def handle(self, *args, **kwargs):
        clusters = list(Cluster.objects.all())
        # Try to find an official to assign as the supervisor
        official_user = CustomUser.objects.filter(role='official').first()
        
        created_count = 0
        for i in range(1, 21):
            username = f'emp_new_{i}'
            if not CustomUser.objects.filter(username=username).exists():
                user = CustomUser.objects.create_user(
                    username=username,
                    password='password123',
                    role='employee'
                )
                
                Employee.objects.create(
                    user=user,
                    official=official_user,
                    department='Waste Management',
                    phone=f'9847{random.randint(100000, 999999)}',
                    address=f'Palakkad Municipal Area, Sector {random.randint(1, 5)}',
                    assigned_cluster=random.choice(clusters) if clusters else None
                )
                created_count += 1
                self.stdout.write(self.style.SUCCESS(f'Successfully created employee {username}'))
            else:
                self.stdout.write(self.style.WARNING(f'Employee {username} already exists, skipping.'))
        
        self.stdout.write(self.style.SUCCESS(f'\nTotal employees created: {created_count}'))
        if not clusters:
            self.stdout.write(self.style.WARNING('Warning: No clusters found in database. Employees created without cluster assignment.'))
        if not official_user:
            self.stdout.write(self.style.WARNING('Warning: No official found in database. Employees created without an assigned official.'))
