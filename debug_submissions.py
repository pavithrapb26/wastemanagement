import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'palakkadewastemanagement.settings')
django.setup()

from palakkade.models import WorkSubmission

subs = WorkSubmission.objects.filter(status='SUBMITTED')
print('Submissions with images:')
for s in subs:
    try:
        url1 = s.before_image.url if s.before_image else None
        url2 = s.after_image.url if s.after_image else None
        print(f"ID: {s.id}, Before: {url1}, After: {url2}")
    except Exception as e:
        print(f"ID: {s.id} Error: {e}")
