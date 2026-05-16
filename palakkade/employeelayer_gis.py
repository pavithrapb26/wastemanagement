from django.http import JsonResponse
from django.utils import timezone
from palakkade.models import Attendance, WorkSchedule


def employee_attendance_layer(request):
    today = timezone.now().date()

    officer_id = request.GET.get('officer_id')

    # Fetch ALL employees who checked in today (even without GPS coords)
    qs = Attendance.objects.filter(
        date=today,
        check_in__isnull=False,
    ).select_related('employee', 'employee__user')

    if officer_id:
        qs = qs.filter(employee__official_id=officer_id)

    records = list(qs)

    # Pre-fetch work schedules for these employees
    emp_ids = [r.employee.id for r in records]

    # Look for active work schedules - not just today, but any active one
    ws_qs = WorkSchedule.objects.filter(
        employee_id__in=emp_ids,
        work_cycle_status='active'
    ).exclude(status='COMPLETED').select_related('landmark').order_by('-date')

    # Map: employee_id -> their most recent active work
    ws_map = {}
    for ws in ws_qs:
        if ws.employee_id not in ws_map:
            ws_map[ws.employee_id] = ws

    data = []

    for a in records:
        ws = ws_map.get(a.employee.id)

        if ws:
            status = 'IN_PROGRESS'
        else:
            status = 'PRESENT'  # No work assigned yet

        location = ws.landmark.name if (ws and ws.landmark) else 'No Assignment'

        # Only include lat/lng if they are not None
        lat = float(a.latitude) if a.latitude is not None else None
        lng = float(a.longitude) if a.longitude is not None else None

        data.append({
            "id": a.employee.id,
            "name": a.employee.user.get_full_name() or a.employee.user.username,
            "image": a.employee.image.url if a.employee.image else "",
            "lat": lat,
            "lng": lng,
            "has_location": (lat is not None and lng is not None),
            "check_in": a.check_in.strftime("%I:%M %p") if a.check_in else "",
            "work_status": status,
            "work_location": location
        })

    return JsonResponse(data, safe=False)
