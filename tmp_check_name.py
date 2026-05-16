import os
import django
import sys

sys.path.append(r'c:\pavithra\django project\palakkadewastemanagement')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'palakkadewastemanagement.settings')
django.setup()

from palakkade.models import CustomUser

u = CustomUser.objects.get(username='pavithra')
print(f"Username: {u.username}, Full Name: {u.get_full_name()}")
