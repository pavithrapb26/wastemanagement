import os
import django
import traceback

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'palakkadewastemanagement.settings')

from django.conf import settings
django.setup()

from django.test import RequestFactory
from palakkade.views import verify_submissions
from palakkade.models import CustomUser

rf = RequestFactory()
request = rf.get('/official/verify-submissions/?officer_id=4')
request.user = CustomUser.objects.first() # bypass login_required
try:
    response = verify_submissions(request)
    print("STATUS:", response.status_code)
    html = response.content.decode('utf-8')
    if "No pending submissions" in html:
        print("RESULT: No pending submissions shown in HTML")
    else:
        print("RESULT: We have submissions shown in HTML!")
except Exception as e:
    print("ERROR rendering:", e)
    traceback.print_exc()
