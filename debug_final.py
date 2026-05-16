import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'palakkadewastemanagement.settings')
django.setup()

from palakkade.models import WorkSubmission, Official

print("CHECK START")
# Check Sona's submission
subs = WorkSubmission.objects.filter(employee__user__username='sona')
for s in subs:
    print(f"Sona Sub ID: {s.id}, Status: {s.status}, Date: {s.work_schedule.date}")
    print(f"Schedule Official User ID: {s.work_schedule.official.user.id if s.work_schedule.official else 'None'}")
    print(f"Schedule Official Model ID: {s.work_schedule.official.id if s.work_schedule.official else 'None'}")

# Check Officer PJ's ID
pj_off = Official.objects.get(user__username='pj') # I assume the username is pj from marker text in image
print(f"Officer PJ User ID: {pj_off.user.id}, Official ID: {pj_off.id}")

# Check if the filter matches
match = subs.filter(work_schedule__official_id=pj_off.user.id).exists()
print(f"Filter work_schedule__official_id={pj_off.user.id} matches? {match}")

match_v2 = subs.filter(work_schedule__official__user_id=pj_off.user.id).exists()
print(f"Filter work_schedule__official__user_id={pj_off.user.id} matches? {match_v2}")
print("CHECK END")
