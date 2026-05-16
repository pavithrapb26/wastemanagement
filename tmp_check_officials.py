import os
import django
import sys

sys.path.append(r'c:\pavithra\django project\palakkadewastemanagement')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'palakkadewastemanagement.settings')
django.setup()

from palakkade.models import Official, CustomUser
from django.db import connection

print("--- Official Table Check ---")
try:
    with connection.cursor() as cursor:
        cursor.execute("SELECT * FROM palakkade_official")
        rows = cursor.fetchall()
        for row in rows:
            print(row)
except Exception as e:
    print(f"Error: {e}")

print("\n--- Official objects via ORM ---")
for o in Official.objects.all():
    print(f"ID: {o.id}, User: {o.user.username}, Designation: {o.designation}")
