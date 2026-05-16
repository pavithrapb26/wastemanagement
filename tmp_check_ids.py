import os
import django
import sys

sys.path.append(r'c:\pavithra\django project\palakkadewastemanagement')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'palakkadewastemanagement.settings')
django.setup()

from palakkade.models import CustomUser, Official
from palakkade.models_special import SpecialWork

print("--- User & Official IDs ---")
for u in CustomUser.objects.filter(username__in=['officer1', 'officer2']):
    off = Official.objects.get(user=u)
    print(f"User: {u.username}, UserID: {u.id}, OfficialID: {off.id}")

print("\n--- Pavithra Special Work Details ---")
for w in SpecialWork.objects.filter(employee__user__username='pavithra'):
    print(f"Work ID: {w.id}, Official FK (OfficialID): {w.official_id}, Official UserID: {w.official.user.id}")
