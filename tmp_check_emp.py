import os
import django
import sys

sys.path.append(r'c:\pavithra\django project\palakkadewastemanagement')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'palakkadewastemanagement.settings')
django.setup()

from palakkade.models import Employee, CustomUser

print("--- Employee Supervisor Check ---")
for e in Employee.objects.filter(user__username__in=['pavithra']):
    print(f"Employee: {e.user.username}, Supervisor: {e.official.username if e.official else 'N/A'}")
