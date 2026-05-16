from django.shortcuts import render,redirect,get_object_or_404
from django.http import HttpResponseForbidden
from django.contrib.auth import authenticate,logout
from .models import CustomUser,WorkSchedule,Attendance,Employee,Location,WorkSubmission, Cluster, SLandmark, Official, Ward, EmployeeMessage, Grievance, Service
from django.contrib.auth.decorators import login_required
from datetime import date,datetime
import json
from django.contrib import messages
from .forms import EmployeeUserCreationForm, EmployeeProfileForm
from django.contrib.auth import login
from geopy.geocoders import Nominatim
from .forms import EmployeeMessageForm
from django.utils.dateparse import parse_date
from django.core.management import call_command
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import user_passes_test
from palakkade.services.auto_assignment import generate_daily_assignments
from django.utils import timezone
from decimal import Decimal
from django.db.models import Max, Count, Q
from django.core.exceptions import ValidationError
from django.http import JsonResponse
from datetime import timedelta
from django.http import JsonResponse
import random
from .models_leave import LeaveRequest
from .models_special import SpecialWork





def is_official(user):
    return user.is_authenticated and user.role == 'official'



def index(request):
    today = timezone.now().date()
    total_employees = Employee.objects.count()
    total_wards = Ward.objects.count()
    present_employees = Attendance.objects.filter(date=today, check_in__isnull=False).count()
    total_grievances = Grievance.objects.count()
    resolved_grievances = Grievance.objects.filter(is_resolved=True).count()
    total_clusters = Cluster.objects.count()
    
    # Calculate coverage percentage
    # Calculate coverage percentage
    coverage_percent = 0
    if total_employees > 0:
        coverage_percent = min(100, int((present_employees / total_employees) * 100))

    # Calculate Leaves
    leave_count = LeaveRequest.objects.filter(start_date__lte=today, end_date__gte=today, status='APPROVED').count()
    
    # Calculate Real Absentees (Total - Present - Leave)
    absent_employees = max(0, total_employees - present_employees - leave_count)

    # --- Find the most recent date that actually has WorkSchedule records ---
    # Falls back to 'today' if nothing exists at all
    latest_work_date = (
        WorkSchedule.objects.exclude(date__isnull=True)
        .order_by('-date').values_list('date', flat=True).first() or today
    )

    # --- Daily Operations Metrics ---
    # TOTAL WORKS: Every employee has work allocated (present or absent)
    total_tasks_today = Employee.objects.count()

    # COMPLETED: Works officially verified
    completed_tasks_today = WorkSchedule.objects.filter(
        date=latest_work_date, completion_status='verified'
    ).count()

    # PRESENT: Employees who checked in today
    in_progress_tasks = Attendance.objects.filter(
        date=today, check_in__isnull=False
    ).count()

    # ABSENT WORKS: Total employees minus those present today
    # (every absent employee = one unexecuted work)
    pending_real = max(0, total_employees - in_progress_tasks)

    # --- Ward Performance (based on verified completion) ---
    ward_stats = WorkSchedule.objects.filter(
        date=latest_work_date, landmark__wardno__isnull=False
    ).values('landmark__wardno').annotate(
        total=Count('id'),
        completed=Count('id', filter=Q(completion_status='verified'))
    )
    ward_performance = []
    for w in ward_stats:
        if w['landmark__wardno']:
            pct = int((w['completed'] / w['total']) * 100) if w['total'] > 0 else 0
            ward_performance.append({'ward': int(w['landmark__wardno']), 'percent': pct})
    ward_performance.sort(key=lambda x: x['percent'], reverse=True)
    top_ward = ward_performance[0] if ward_performance else None

    # --- Completion Percentage ---
    completion_percent = 0
    if total_tasks_today > 0:
        completion_percent = int((completed_tasks_today / total_tasks_today) * 100)

    # --- Most Pending Ward (most unverified works) ---
    most_pending_ward_data = WorkSchedule.objects.filter(
        date=latest_work_date, landmark__wardno__isnull=False
    ).exclude(completion_status='verified').values('landmark__wardno').annotate(
        count=Count('id')
    ).order_by('-count').first()
    most_pending_ward = int(most_pending_ward_data['landmark__wardno']) if most_pending_ward_data else None

    # --- Work Type Distribution ---
    work_type_dist = WorkSchedule.objects.filter(date=latest_work_date).values('task_type').annotate(count=Count('id')).order_by('-count')[:4]
    work_types_final = []
    type_names = {
        'general': 'General Work', 'road_sweeping_main': 'Road Cleaning', 'road_sweeping_small': 'Road Sweeping',
        'drain_cleaning': 'Drain Cleaning', 'waste_collection': 'Waste Coll.', 'emergency': 'Emergency',
        'footpath_cleaning': 'Footpath', 'bus_stand_cleaning': 'Bus Stand', 'market_area_cleaning': 'Market',
        'junction_cleaning': 'Junction', 'beach_cleaning': 'Beach', 'park_cleaning': 'Park',
        'public_ground_cleaning': 'Public Ground',
    }
    for wt in work_type_dist:
        name = type_names.get(wt['task_type'], wt['task_type'].replace('_', ' ').title())
        work_types_final.append({'name': name, 'count': wt['count']})

    # Dashboard Data
    works_today = WorkSchedule.objects.filter(date=latest_work_date).select_related('employee', 'landmark').order_by('-id')[:5]
    recent_grievances = Grievance.objects.filter(is_resolved=False).order_by('-id')[:5]
    
    # --- GIS DATA PREPARATION ---
    # 1. Employees (from Attributes)
    employee_locations = []
    active_attendance = Attendance.objects.filter(date=today, check_in__isnull=False).select_related('employee', 'employee__user')
    for att in active_attendance:
        if att.latitude and att.longitude:
            status = 'working'
            if att.check_out: status = 'completed'
            
            # Try to get active work details
            work_desc = "On Duty"
            active_work = att.employee.get_active_work()
            if active_work: work_desc = active_work.landmark.name if active_work.landmark else active_work.description
            
            employee_locations.append({
                'name': att.employee.user.get_full_name() or att.employee.user.username,
                'lat': att.latitude,
                'lng': att.longitude,
                'status': status,
                'work': work_desc,
                'photo': att.employee.image.url if att.employee.image else '',
                'time': att.check_in.strftime('%I:%M %p')
            })

    # 2. Clusters
    cluster_locations = []
    clusters = Cluster.objects.filter(x__isnull=False, y__isnull=False)
    for c in clusters:
        cluster_locations.append({
            'name': c.name,
            'lat': c.y, # Y is typically Latitude (Northing)
            'lng': c.x, # X is typically Longitude (Easting)
            'id': c.id
        })

    # 3. Works (Today)
    work_locations = []
    todays_works = WorkSchedule.objects.filter(date=today, landmark__x__isnull=False, landmark__y__isnull=False).select_related('landmark')
    for w in todays_works:
        status = 'pending'
        if w.completion_status == 'verified': status = 'completed'
        elif w.status == 'ASSIGNED': status = 'assigned'
        
        work_locations.append({
            'title': w.landmark.name,
            'lat': float(w.landmark.y), # Swap X/Y
            'lng': float(w.landmark.x),
            'status': status,
            'desc': w.description
        })

    context = {
        'total_employees': total_employees,
        'total_wards': total_wards,
        'present_employees': present_employees,
        'absent_employees': absent_employees,
        'leave_count': leave_count,
        'total_grievances': total_grievances,
        'resolved_grievances': resolved_grievances,
        'total_clusters': total_clusters,
        'coverage_percent': coverage_percent,
        'total_tasks_today': total_tasks_today,
        'completed_tasks_today': completed_tasks_today,
        'total_tasks_today': total_tasks_today,
        'completed_tasks_today': completed_tasks_today,
        'in_progress_tasks': in_progress_tasks,
        'pending_real': pending_real,
        'completion_percent': completion_percent,
        'top_ward': top_ward,
        'most_pending_ward': most_pending_ward,
        'ward_performance': ward_performance,
        'work_types_final': work_types_final,
        'pending_works_count': pending_real + in_progress_tasks,
        'works_today': works_today,
        'recent_grievances': recent_grievances,
        'alert_count': pending_real + recent_grievances.count(),
        'latest_work_date': latest_work_date,   # The cycle date shown on the card
        # GIS Data
        'employee_locations': employee_locations,
        'cluster_locations': cluster_locations,
        'work_locations': work_locations,
    }
    return render(request, 'index.html', context)


def live_intelligence_api(request):
    """Lightweight API endpoint for Live Intelligence section (called by JS every 45s)."""
    # Use the most recent date with data, same strategy as index view
    today = timezone.now().date()
    latest_work_date = WorkSchedule.objects.exclude(date__isnull=True).order_by('-date').values_list('date', flat=True).first() or today
    alerts = []

    # 1. VERIFICATION NEEDED — works submitted but not yet verified
    verification_work = WorkSchedule.objects.filter(
        date=latest_work_date, completion_status='submitted'
    ).select_related('landmark').order_by('-id').first()
    if verification_work:
        ward = verification_work.landmark.wardno if verification_work.landmark else '?'
        location = verification_work.landmark.name if verification_work.landmark else 'Unknown Location'
        alerts.append({
            'type': 'verification',
            'title': 'Verification Needed',
            'message': f'{location} (Ward {ward}) work submitted for officer review.',
            'icon': 'fa-search-location',
            'color': 'blue'
        })

    # 2. CLEANING COMPLETED — most recent verified work
    completed_work = WorkSchedule.objects.filter(
        date=latest_work_date, completion_status='verified'
    ).select_related('landmark', 'employee__user').order_by('-id').first()
    if completed_work:
        ward = completed_work.landmark.wardno if completed_work.landmark else '?'
        location = completed_work.landmark.name if completed_work.landmark else 'Task'
        alerts.append({
            'type': 'completed',
            'title': 'Cleaning Completed',
            'message': f'Ward {ward} – {location} verified complete.',
            'icon': 'fa-check-circle',
            'color': 'green'
        })

    # 3. COLLECTION IN PROGRESS — any active/assigned work
    active_work = WorkSchedule.objects.filter(
        date=latest_work_date
    ).filter(
        Q(is_active=True) | Q(status='ASSIGNED')
    ).exclude(completion_status='verified').select_related('landmark').order_by('-id').first()
    if active_work:
        ward = active_work.landmark.wardno if active_work.landmark else '?'
        task_type = active_work.task_type.replace('_', ' ').title() if active_work.task_type else 'Work'
        alerts.append({
            'type': 'ongoing',
            'title': 'Collection Ongoing',
            'message': f'Ward {ward} — {task_type} currently in progress.',
            'icon': 'fa-truck',
            'color': 'orange'
        })

    # 4. NEW COMPLAINT — latest unresolved grievance
    latest_grievance = Grievance.objects.filter(is_resolved=False).order_by('-submitted_at', '-id').first()
    if latest_grievance:
        category = latest_grievance.subcategory or latest_grievance.category or 'Waste Issue'
        alerts.append({
            'type': 'complaint',
            'title': 'New Complaint',
            'message': f'{category} reported by {latest_grievance.full_name}.',
            'icon': 'fa-exclamation-circle',
            'color': 'red'
        })

    return JsonResponse({'alerts': alerts[:4]})


def user_login(request):
    return render(request,'login.html')


def login_view(request):
    if request.method == 'POST':
        user_type = request.POST.get('user_type')
        username = request.POST.get('username')
        password = request.POST.get('password')
        print(f"Login attempt: username={username}, role={user_type}, password={password}")
        user = CustomUser.objects.filter(username=username).first()

        if user and user.check_password(password) and user.role == user_type:
            login(request, user)
            if user.role == 'admin':
                return redirect('admin_dashboard')  # Redirect to admin dashboard
            elif user.role == 'official':
                # Redirect officials based on designation
                official_profile = getattr(user, 'official', None)
                designation = official_profile.designation if official_profile else ''
                
                if designation in ['Chief Officer', 'Health Inspector']:
                    return redirect('hierarchy_dashboard')
                else:
                    return redirect('gis_map')
            elif user.role == 'employee':
                return redirect('employee_dashboard')
        else:
            # Return to index page with error message
            return render(request, 'index.html', {'error': 'Invalid username, password, or user type'})
    return render(request, 'index.html')
      

@login_required
def admin_dashboard_view(request):
    return render(request,'admin_dashboard.html')


@login_required
def admin_page_view(request):
    return render(request,'admin_page.html')


@login_required
def create_new_user_view(request):
    return render(request,'create_new_user.html')



def create_employee_view(request):
    return render(request,'create_employee.html')


def create_official_view(request):
    return render(request,'create_official.html')



def employee_dashboard(request):
    try:
        employee = request.user.employee
    except Employee.DoesNotExist:
        return render(request, 'employee/404.html', {'error': 'Employee profile not found.'})

    today = timezone.now().date()
    # FIX: Show ANY active work for this employee (including carry-over from previous days)
    schedule = WorkSchedule.objects.filter(
        employee=employee,
        work_cycle_status='active'
    ).exclude(status='COMPLETED').order_by('-date')
    attendance = Attendance.objects.filter(
        employee=employee, date=today).first()

    attendance_status = None
    if attendance:
        if attendance.status == 'LEAVE':
            attendance_status = 'leave'
        elif attendance.status == 'ABSENT':
            attendance_status = 'absent'
        elif attendance.check_out:
            attendance_status = 'out'
        elif attendance.check_in:
            attendance_status = 'in'


    has_unread_messages= EmployeeMessage.objects.filter(employee=employee, is_read=False).exists()      

    today_leave_request = LeaveRequest.objects.filter(employee=employee, start_date=today).last()

    routine_schedule = [t for t in schedule if t.work_type == 'routine' or not t.work_type]
    # Existing special_schedule (if any) - keeping it for compatibility
    special_schedule = [t for t in schedule if t.work_type == 'special']
    
    # NEW Independent Special Work system
    special_schedule_new = SpecialWork.objects.filter(
        employee=employee,
        date=today
    ).exclude(status='VERIFIED')

    return render(request,'employee_dashboard.html', {
        'employee':employee,
        'routine_schedule': routine_schedule,
        'special_schedule': special_schedule,
        'special_schedule_new': special_schedule_new,
        'attendance_status':attendance_status,
        'attendance':attendance,
        'has_unread_messages': has_unread_messages,
        'leave_request': today_leave_request,
    })


@login_required
def submit_leave_request(request):
    if request.method == 'POST':
        reason = request.POST.get('reason')
        leave_type = request.POST.get('leave_type')
        date_option = request.POST.get('leave_date') # 'today' or 'tomorrow'
        
        try:
            employee = request.user.employee
        except Employee.DoesNotExist:
             messages.error(request, "Employee not found.")
             return redirect('employee_dashboard')

        today = timezone.now().date()
        target_date = today
        
        if date_option == 'tomorrow':
            target_date = today + timedelta(days=1)
            
        # Check if already requested for target date
        existing = LeaveRequest.objects.filter(employee=employee, start_date=target_date).exists()
        if existing:
            messages.warning(request, f"You have already submitted a leave request for {target_date}.")
        else:
            LeaveRequest.objects.create(
                employee=employee,
                reason=reason,
                leave_type=leave_type,
                start_date=target_date,
                end_date=target_date,
                status='PENDING'
            )
            # Notify employee via message logic if system supports it, or just UI feedback
            messages.success(request, "Leave request sent to Health Inspector for approval.")
            
    return redirect('employee_dashboard')

    
@login_required
# def mark_attendance(request):
#     if request.method == 'POST':
#         employee = request.user.employee
#         today = timezone.now().date()
#         photo = request.FILES.get('selfie')
#         latitude = request.POST.get('latitude')
#         longitude = request.POST.get('longitude')
#         # Get today's active work
#         work_schedule = WorkSchedule.objects.filter(
#             employee=employee,
#             date=today,
#             work_cycle_status='active'
#         ).first()
#         if not work_schedule:
#             return render(request, 'employee/404.html', {
#                 'error': 'No work schedule found for today.'
#             })
#         attendance, created = Attendance.objects.get_or_create(
#             employee=employee,
#             date=today,
#             defaults={
#                 'work_schedule': work_schedule,
#                 'latitude': latitude,
#                 'longitude': longitude,
#                 'photo': photo,
#                 'check_in': timezone.now()
#             }
#         )

#         # If already checked in → treat as checkout
#         if not created:
#             if not attendance.check_out:
#                 attendance.check_out = timezone.now()
#                 attendance.latitude = latitude
#                 attendance.longitude = longitude
#                 attendance.photo = photo
#                 attendance.save()

#         # 🔑 IMPORTANT: Move work to IN_PROGRESS on check-in
#         if created and work_schedule.status == "ASSIGNED":
#             work_schedule.status = "IN_PROGRESS"
#             work_schedule.save()

#         return redirect('employee_dashboard')



def mark_attendance(request):
    if request.method != 'POST':
        return redirect('employee_dashboard')

    employee = request.user.employee
    today = timezone.now().date()
    photo = request.FILES.get('selfie')

    # --- Validation ---
    if not photo:
        messages.error(request, "Please take/upload a selfie to mark attendance.")
        return redirect('employee_dashboard')

    # --- SAFE latitude/longitude parsing ---
    lat = request.POST.get('latitude', '').strip()
    lng = request.POST.get('longitude', '').strip()

    try:
        import math
        latitude = float(lat) if lat else None
        longitude = float(lng) if lng else None
        # Reject NaN values (happen when browser sends empty GPS field)
        if latitude is not None and math.isnan(latitude):
            latitude = None
        if longitude is not None and math.isnan(longitude):
            longitude = None
    except (ValueError, TypeError):
        latitude = None
        longitude = None

    # --- Validate GPS ---
    if latitude is None or longitude is None:
        messages.error(request, "Location not detected. Please enable GPS and allow location access, then try again.")
        return redirect('employee_dashboard')

    # --- Get today's active work ---
    # --- Get active work (Today or Carry-Over) ---
    # FIX: Fetch any active incomplete work regardless of date
    work_schedule = WorkSchedule.objects.filter(
        employee=employee,
        work_cycle_status='active'
    ).exclude(status='COMPLETED').order_by('-date').first()

    if not work_schedule:
        # Should not happen if auto-assignment works, but safety net
        messages.error(request, "No work schedule found for today. Please contact your officer.")
        return redirect('employee_dashboard')

    # --- Get or create attendance ---
    attendance, created = Attendance.objects.get_or_create(
        employee=employee,
        date=today,
        defaults={
            'work_schedule': work_schedule,
            'latitude': latitude,
            'longitude': longitude,
            'photo': photo,
            'check_in': timezone.now(),
            'status': 'PRESENT'
        }
    )

    if created:
        if work_schedule and work_schedule.status == 'ASSIGNED':
            work_schedule.status = 'IN_PROGRESS'
            work_schedule.save()
        messages.success(request, f"Attendance Marked (IN). Work: {work_schedule.landmark.name if work_schedule.landmark else 'Assigned'}")
    else:
        # If record existed (e.g. status was ABSENT or LEAVE, or just created without check_in)
        if not attendance.check_in:
            attendance.check_in = timezone.now()
            attendance.latitude = latitude
            attendance.longitude = longitude
            attendance.photo = photo
            attendance.status = 'PRESENT'
            attendance.work_schedule = work_schedule
            attendance.save()
            
            if work_schedule and work_schedule.status == 'ASSIGNED':
                work_schedule.status = 'IN_PROGRESS'
                work_schedule.save()
                
            messages.success(request, "Attendance Marked (IN - Updated).")
            
        elif not attendance.check_out:
            attendance.check_out = timezone.now()
            attendance.latitude = latitude
            attendance.longitude = longitude
            attendance.photo_out = photo # Save exit photo
            attendance.save()
            messages.success(request, "Attendance Marked (OUT).")
        else:
            messages.info(request, "You have already marked attendance for today (In & Out).")

    return redirect('employee_dashboard')











            

@login_required
def official_dashboard(request):
    try:
        official=request.user  # assuming official is just a CustomUser
    except:
        return render(request,'official/404.html',{'error':'Official not found'})

    today = timezone.now().date()
    employees = Employee.objects.filter(official=official)

    total_present = Attendance.objects.filter(
        employee__in=employees, 
        date=today,
        check_in__isnull=False
    ).count()
    
    total_employees = employees.count()
    
    total_leaves = Attendance.objects.filter(
        employee__in=employees, 
        date=today,
        status='LEAVE'
    ).count()
    allocated_wards = WorkSchedule.objects.filter(employee__in=employees, date=today).values('landmark__wardno').distinct().count()


    # Special Work Count
    from .models_special import SpecialWorkSubmission
    special_pending = SpecialWorkSubmission.objects.filter(
        special_work__official__user=request.user,
        special_work__status='SUBMITTED'
    ).count()

    return render(request,'official_dashboard.html',{'official':official,
                                                    'total_present':total_present,
                                                    'total_employees':total_employees,
                                                    'total_leaves':total_leaves,
                                                    'allocated_wards':allocated_wards,
                                                    'special_pending': special_pending,
                                                    })


@login_required
def official_dashboard_view(request):
    official=request.user  
    return render(request,'official_dashboard.html',{'official':official})


def assign_work_view(request):
    if request.method == 'POST':
        ward_id = request.POST.get('ward')
        area_id = request.POST.get('area')
        employee_id = request.POST.get('employee')
        selected_date = request.POST.get('date')
        description = request.POST.get('description')
        location = Location.objects.get(id=area_id) if area_id else None
        employee = Employee.objects.get(id=employee_id) if employee_id else None
        official = Official.objects.get(user=request.user)

        WorkSchedule.objects.create(
            employee=employee,
            date=selected_date,
            location=location,
            description=description,
            official=official
        )
        return redirect('official_dashboard')

    wards = Ward.objects.all()
    employees = Employee.objects.all()
    default_date = date.today()
    return render(request, 'assign_work.html', {'wards': wards, 'employees': employees, 'default_date': default_date})

# AJAX view for getting areas of a ward








def load_areas(request):
    ward_id=request.GET.get('ward_id')
    areas=Location.objects.filter(ward_number_id=ward_id).values('id','name')
    return JsonResponse(list(areas),safe=False)


def work_schedule_history(request):
    history=WorkSchedule.objects.all().order_by('-date')
    return render(request,'work_schedule_history.html',{'history':history})


def present_employees_view(request):
    today=timezone.now().date()
    # Only fetch records with actual check-in time
    attendance_records=Attendance.objects.filter(
        timestamp__date=today,
        employee__isnull=False,
        check_in__isnull=False
    ).select_related('employee__user')

    geolocator=Nominatim(user_agent="employee_locator")
    employees_with_location = []

    for record in attendance_records:
        location="Unknown"
        if record.latitude and record.longitude:
            try:
                loc=geolocator.reverse((record.latitude,record.longitude),exactly_one=True)
                location=loc.address if loc else "Unknown"
            except Exception as e:
                location = "Error getting location"
    
        emp=record.employee
        emp.latitude=record.latitude
        emp.longitude=record.longitude
        emp.location=location
        employees_with_location.append(emp)
    return render(request,'present_employees.html',{
        'employees':employees_with_location
    })



@login_required
def employee_popup_data(request, employee_id):
    """JSON API: Returns real-time employee data for the map popup card."""
    from datetime import date as date_cls
    today = date_cls.today()
    now = timezone.now()

    employee = get_object_or_404(Employee, id=employee_id)

    # Today's attendance
    attendance = Attendance.objects.filter(
        employee=employee,
        date=today
    ).first()

    # Active work (today or carry-over)
    work = WorkSchedule.objects.filter(
        employee=employee,
        work_cycle_status='active'
    ).exclude(status='COMPLETED').select_related(
        'landmark', 'cluster'
    ).order_by('-date').first()
    
    # Active Special work
    special_work = SpecialWork.objects.filter(
        employee=employee,
        date=today
    ).exclude(status='VERIFIED').first()

    # --- Ward Name & Ward No ---
    ward_info = "Ward Not Assigned"
    ward_no = "-"
    if work and work.cluster:
        ward_info = work.cluster.wardname or f"Ward {work.cluster.wardno}" or ward_info
        ward_no = str(int(work.cluster.wardno)) if work.cluster.wardno else "-"
    elif employee.assigned_cluster:
        ward_info = employee.assigned_cluster.wardname or f"Ward {employee.assigned_cluster.wardno}" or ward_info
        ward_no = str(int(employee.assigned_cluster.wardno)) if employee.assigned_cluster.wardno else "-"

    # --- Login Time & Location ---
    check_in_str = "Not Logged In"
    loc_str = "GPS Not Captured"
    if attendance:
        if attendance.check_in:
            check_in_str = attendance.check_in.strftime('%I:%M %p')
        if attendance.latitude and attendance.longitude:
            loc_str = f"{attendance.latitude:.5f}, {attendance.longitude:.5f}"

    # --- Task Name, Task Type, Work Type ---
    task_display = "No Active Assignment"
    task_type_display = "-"
    work_type_display = "-"
    if work:
        if work.landmark and work.landmark.name:
            task_display = work.landmark.name
        else:
            task_display = work.get_task_type_display()
        task_type_display = work.get_task_type_display()
        work_type_display = work.get_work_type_display()

    # --- Status ---
    work_status = "PRESENT"
    if work:
        work_status = work.status

    # --- Delay & Expected Completion ---
    expected_str = "-"
    delay_str = "No Delay"

    if work:
        if work.date < today:
            delta = today - work.date
            delay_str = f"Delayed by {delta.days} Days"
            expected_str = f"Due: {work.date.strftime('%d %b')}"
        elif work.date == today:
            if attendance and attendance.check_in:
                deadline = attendance.check_in + timedelta(hours=4)
                expected_str = deadline.strftime('%I:%M %p')
                if now > deadline:
                    diff = now - deadline
                    hours, remainder = divmod(diff.seconds, 3600)
                    minutes = remainder // 60
                    delay_str = f"Delayed by {hours}h {minutes}m"
                else:
                    delay_str = "On Track"
            else:
                expected_str = "Waiting for Login"

    return JsonResponse({
        'name': employee.user.get_full_name() or employee.user.username,
        'phone': employee.phone or 'N/A',
        'department': employee.department or '-',
        'image': employee.image.url if employee.image else '/static/images/default_user.png',
        'ward': ward_info,
        'ward_no': ward_no,
        'check_in': check_in_str,
        'work_location': loc_str,
        'work_status': work_status,
        'task_name': task_display,
        'task_type': task_type_display,
        'work_type': work_type_display,
        'expected_accept_time': expected_str,
        'delay_info': delay_str,
        'has_special_work': special_work is not None,
        'special_work_status': special_work.status if special_work else None,
        'special_work_type': special_work.task_type if special_work else None,
    })


def employee_attendance_detail_view(request,employee_id):

    employee=get_object_or_404(Employee,id=employee_id)
    today=date.today()

    # FIX: Show ANY active work (Today or Carry-Over)
    schedule = WorkSchedule.objects.filter(
        employee=employee,
        work_cycle_status='active'
    ).exclude(status='COMPLETED').order_by('-date')

    # FIX: Check attendance for TODAY, regardless of which task date it is linked to
    attendance = Attendance.objects.filter(
        employee=employee, 
        date=today
    ).first()
    can_submit_work = bool(attendance and attendance.check_in)
    attendance_history = Attendance.objects.filter(employee=employee).order_by('-timestamp')


    return render(request,'employee_attendance_detail.html',{
        'employee':employee,
        'schedule':schedule,
        'attendance':attendance,
        'attendance_history':attendance_history,
    })


def submit_task_completion(request,task_id):
    task=WorkSubmission.objects.get(id=task_id,employee__user=request.user)
    task.status='submitted'
    task.submitted_at=timezone.now()
    task.save()
    return redirect('employee_dashboard')


@login_required
@login_required
def verify_submissions(request):
    """Integrated verification view: Handles both Routine and Special Work"""
    from .models_special import SpecialWorkSubmission
    officer_id = request.GET.get('officer_id')
    user = request.user
    # Determine if we should show everything (Global View for HI/Chief)
    is_high_level = False
    try:
        is_high_level = user.official.designation in ['Health Inspector', 'Chief Officer']
    except:
        pass

    # If officer_id is provided, check if it's the HI's own ID or a subordinate
    target_is_high_level = False
    if officer_id:
        target_is_high_level = Official.objects.filter(user_id=officer_id, designation__in=['Health Inspector', 'Chief Officer']).exists()

    # --- 1. ROUTINE WORK SUBMISSIONS ---
    routine_qs = WorkSubmission.objects.filter(status="SUBMITTED")
    if officer_id:
        if not target_is_high_level:
            routine_qs = routine_qs.filter(employee__official_id=officer_id)
        # If target is HI (global view), show all
    else:
        if not is_high_level:
            routine_qs = routine_qs.filter(employee__official=user)
        # If HI looks directly, show all
        
    submitted_tasks = routine_qs.select_related(
        "employee", "employee__user", "work_schedule", 
        "work_schedule__cluster", "work_schedule__landmark",
    ).order_by('-submitted_at')
    
    # --- 2. SPECIAL WORK SUBMISSIONS ---
    special_qs = SpecialWorkSubmission.objects.filter(special_work__status='SUBMITTED')
    if officer_id:
        if not target_is_high_level:
            special_qs = special_qs.filter(special_work__official__user_id=officer_id)
        # If target is HI (global view), show all
    else:
        if not is_high_level:
            special_qs = special_qs.filter(special_work__official__user=user)
        # If HI looks directly, show all
            
    special_submissions = special_qs.select_related(
        'employee__user', 'special_work'
    )
    
    return render(
        request,
        "verify_submissions.html",
        {
            "submitted_tasks": submitted_tasks,
            "special_submissions": special_submissions
        }
    )



# def verify_task(request,submission_id):
#     submission =get_object_or_404(WorkSubmission,id=submission_id)
#     if request.method == 'POST':
#         action = request.POST.get('action')

#         if action == 'verify':
#             submission.status = 'APPROVED'
#             submission.verified_by = request.user.official
#             submission.verified_at = timezone.now()
#             submission.work_schedule.status = 'COMPLETED'
#             submission.work_schedule.save()

#         elif action == 'flag':
#             submission.status = 'REJECTED'

#         submission.save()
#         return redirect('verify_submissions')



@login_required
def verify_task(request, submission_id):
    submission = get_object_or_404(WorkSubmission,id=submission_id)
    work_schedule = submission.work_schedule

    if request.method == "POST":
        action = request.POST.get("action")
        remarks = request.POST.get("remarks", "")

        if action == "verify":
            submission.status = "VERIFIED"
            submission.verified_by = request.user.official
            submission.verified_at = timezone.now()
            submission.save()

            work_schedule.status = "COMPLETED"
            work_schedule.completion_status = 'verified'
            work_schedule.save()

        elif action == "flag":
            submission.status = "REJECTED"
            submission.remarks = remarks
            submission.save()

            work_schedule.status = "REJECTED"
            work_schedule.completion_status = 'flagged'
            work_schedule.save()

            EmployeeMessage.objects.create(
                employee=submission.employee,
                sender=request.user,
                message=f"Your work was rejected.\nReason: {remarks}\nPlease correct and resubmit."
            )
        if request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.POST.get('is_ajax') == 'true':
            return JsonResponse({'status': 'success', 'message': f'Task {action}ed successfully.'})
        
        return redirect("verify_submissions")




@login_required
@login_required
def today_schedule_view(request):
    today = timezone.now().date()
    schedule = WorkSchedule.objects.filter(date=today).select_related('employee__user', 'landmark')

    return render(request, 'today_schedule.html', {
        'schedule': schedule,
        'today': today,
        'wards': Ward.objects.all(),
        'areas': Location.objects.all(),
        'employees': Employee.objects.select_related('user').all(),


    })



@login_required
def attendance_history_page(request):
    official = request.user.official
    assigned_employees = WorkSchedule.objects.filter(official=official).values_list('employee', flat=True).distinct()
    wards = Ward.objects.all()
    areas = Location.objects.all()
    employees = Employee.objects.filter(id__in=assigned_employees)

    return render(request, 'attendance_history.html', {
        'wards': wards,
        'areas': areas,
        'employees': employees,
    })


@login_required
def get_attendance_ajax(request):
    official = request.user.official
    today = timezone.now().date()

    assigned_employees = WorkSchedule.objects.filter(official=official).values_list('employee', flat=True).distinct()
    attendance_qs = Attendance.objects.filter(employee__in=assigned_employees).select_related(
        'employee', 'employee__user', 'work_schedule__location__ward_number'
    )
    date = request.GET.get('date')
    ward_id = request.GET.get('ward')
    area_id = request.GET.get('area')
    employee_id = request.GET.get('employee')

    if date:
        attendance_qs = attendance_qs.filter(timestamp__date=date)
    if ward_id:
        attendance_qs = attendance_qs.filter(work_schedule__location__ward_number__id=ward_id)
    if area_id:
        attendance_qs = attendance_qs.filter(work_schedule__location__id=area_id)
    if employee_id:
        attendance_qs = attendance_qs.filter(employee_id=employee_id)

    data = []
    for a in attendance_qs:
        work = a.work_schedule
        location = work.location if work else None
        data.append({
            'date': a.timestamp.date(),
            'ward': location.ward_number.name if location else '—',
            'area': location.name if location else '—',
            'employee': a.employee.user.get_full_name(),
            'check_in': a.check_in.strftime('%H:%M:%S') if a.check_in else '—',
            'check_out': a.check_out.strftime('%H:%M:%S') if a.check_out else '—',
            'photo_in': a.photo.url if a.photo else '',
            'photo_out': a.photo_out.url if a.photo_out else '',
            'status': a.status,

        })

    return JsonResponse({'data': data})



@login_required
def all_employees_view(request):
    employees=Employee.objects.select_related('user','official')  # Optimized query
    return render(request,'all_employees.html',{'employees': employees})







@login_required
def send_message_to_employee(request, employee_id):
    employee = get_object_or_404(Employee, id=employee_id)

    if request.method == 'POST':
        form = EmployeeMessageForm(request.POST, request.FILES)
        if form.is_valid():
            message = form.save(commit=False)
            message.employee = employee
            message.sender = request.user
            message.save()
            messages.success(request, 'Message sent successfully.')
            return redirect('verify_submissions')
    else:
        form = EmployeeMessageForm()

    return render(request,'send_message.html',{'form': form, 'employee': employee})


@login_required
def send_message_ajax(request, employee_id):
    if request.method == "POST":
        try:
            employee = get_object_or_404(Employee, id=employee_id)
            message_text = request.POST.get('message', '')
            image_file = request.FILES.get('image')
            
            if not message_text and not image_file:
                return JsonResponse({'status': 'error', 'message': 'Message or attachment required.'})

            msg = EmployeeMessage(
                employee=employee,
                sender=request.user,
                message=message_text,
                image=image_file,
                sent_at=timezone.now()
            )
            msg.save()
            
            return JsonResponse({
                'status': 'success', 
                'message': {
                    'text': msg.message, 
                    'image': msg.image.url if msg.image else None,
                    'time': msg.sent_at.strftime('%I:%M %p')
                }
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    
    return JsonResponse({'status': 'error', 'message': 'Invalid request method.'})


@login_required
def get_officer_chat_contacts(request):
    try:
        # Get employees assigned to this official
        # Assuming request.user.official exists and Employee has 'official' FK
        try:
            official = request.user.official
            employees = Employee.objects.filter(official=official)
        except:
             # Fallback if no specific assignment logic or superuser
            employees = Employee.objects.all()

        contacts = []
        for emp in employees:
            # Get last message
            last_msg = EmployeeMessage.objects.filter(employee=emp).order_by('-sent_at').first()
            unread_count = EmployeeMessage.objects.filter(employee=emp, is_read=False).exclude(sender=request.user).count()
            
            contacts.append({
                'id': emp.id,
                'name': emp.user.get_full_name() or emp.user.username,
                'image': emp.image.url if emp.image else None,
                'last_message': last_msg.message[:30] + '...' if last_msg and last_msg.message else ('Attachment' if last_msg and last_msg.image else ''),
                'last_time': last_msg.sent_at.strftime('%m/%d %H:%M') if last_msg else '',
                'unread': unread_count,
                 # Sort key: unread first, then recent time
                '_sort_time': last_msg.sent_at.timestamp() if last_msg else 0
            })
        
        # Sort contacts: Unread count desc, then recent activity desc
        contacts.sort(key=lambda x: (x['unread'], x['_sort_time']), reverse=True)
            
        return JsonResponse({'status': 'success', 'contacts': contacts})
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)})


@login_required
def get_official_chat_history_ajax(request, employee_id):
    try:
        employee = get_object_or_404(Employee, id=employee_id)
        
        # Mark unread messages from this employee as read
        EmployeeMessage.objects.filter(employee=employee, is_read=False).exclude(sender=request.user).update(is_read=True)
        
        # Get messages
        msgs = EmployeeMessage.objects.filter(employee=employee).order_by('sent_at')
        
        data = []
        for m in msgs:
            # Logic: If sender is ME (official), it's 'me'. Else (employee) it's 'other'.
            sender_type = 'me' if m.sender == request.user else 'other'
            
            data.append({
                'id': m.id,
                'text': m.message,
                'image': m.image.url if m.image else None,
                'sender': sender_type, 
                'sender_name': m.sender.get_full_name() or m.sender.username,
                'time': m.sent_at.strftime('%I:%M %p'),
                'date': m.sent_at.strftime('%Y-%m-%d')
            })
            
        return JsonResponse({'status': 'success', 'messages': data, 'employee_name': employee.user.get_full_name() or employee.user.username})
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)})


@login_required
def get_employee_chat_history(request):
    try:
        employee = request.user.employee  # Assuming OneToOne or related_name working
        # Mark unread as read
        EmployeeMessage.objects.filter(employee=employee, is_read=False).exclude(sender=request.user).update(is_read=True)
        
        # Get messages
        msgs = EmployeeMessage.objects.filter(employee=employee).order_by('sent_at')
        
        data = []
        for m in msgs:
            data.append({
                'id': m.id,
                'text': m.message,
                'image': m.image.url if m.image else None,
                'sender': 'me' if m.sender == request.user else 'official', # Simple check
                'sender_name': m.sender.get_full_name() or m.sender.username,
                'time': m.sent_at.strftime('%I:%M %p'), # 12-hour format
                'date': m.sent_at.strftime('%Y-%m-%d')
            })
            
        return JsonResponse({'status': 'success', 'messages': data})
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)})


@login_required
def send_employee_chat_ajax(request):
    if request.method == "POST":
        try:
            employee = request.user.employee
            message_text = request.POST.get('message', '')
            image_file = request.FILES.get('image')

            if not message_text and not image_file:
                return JsonResponse({'status': 'error', 'message': 'Empty message.'})

            # Create message
            msg = EmployeeMessage(
                employee=employee,
                sender=request.user,
                message=message_text,
                image=image_file,
                sent_at=timezone.now(),
                is_read=False 
            )
            msg.save()
            
            return JsonResponse({
                'status': 'success', 
                'message': {
                    'text': msg.message,
                    'image': msg.image.url if msg.image else None,
                    'time': msg.sent_at.strftime('%I:%M %p')
                }
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})

    return JsonResponse({'status': 'error', 'message': 'Invalid request'})


@login_required
def employee_messages(request):
    employee = get_object_or_404(Employee, user=request.user)
    messages = employee.employeemessage_set.order_by('-sent_at')

    # Mark all unread messages as read
    messages.filter(is_read=False).update(is_read=True)

    return render(request, 'employee_messages.html', {'messages': messages})



def get_schedule_ajax(request):
    date = request.GET.get('date')
    
    # Prefetch 'employee__official' (CustomUser) to get the permanent officer name
    qs = WorkSchedule.objects.select_related('employee__user', 'landmark', 'official__user', 'employee__official')

    if date:
        from datetime import datetime
        from django.db.models import Q
        try:
             query_date = datetime.strptime(date, '%Y-%m-%d').date()
             today = timezone.now().date()
             
             if query_date == today:
                 # Today's tasks (All statuses) OR Past Active Work (Not completed)
                 qs = qs.filter(
                     Q(date=today) |
                     (Q(date__lt=today) & Q(work_cycle_status='active') & ~Q(status='COMPLETED'))
                 )
             else:
                 # Historical lookup (exact date)
                 qs = qs.filter(date=query_date)
        except ValueError:
             # Fallback if invalid date format
             pass

    data = []
    
    # Pre-fetch cluster to avoid N+1 if not already
    if 'cluster' not in str(qs.query):
        qs = qs.select_related('cluster')

    today = timezone.now().date() # Define today outside the try block for delay calculation
    for task in qs:
        # Determine Officer Name: Prefer Permanent Link (Employee -> Officer User)
        officer_name = 'Unassigned'
        
        # 1. Try Permanent Link
        if task.employee and task.employee.official:
             officer_name = task.employee.official.get_full_name() or task.employee.official.username
        # 2. Fallback to Task Link
        elif task.official:
             officer_name = task.official.user.get_full_name() or task.official.user.username
        
        # Delay Calculation
        delay_msg = "No Delay"
        is_delayed = False
        current_status = str(task.status).upper().strip()
        
        if task.date and task.date < today and current_status not in ['COMPLETED', 'VERIFIED', 'ARCHIVED']:
             delta = (today - task.date).days
             if delta > 0:
                 delay_msg = f"{delta} Days Delayed"
                 is_delayed = True

        data.append({
            'employee': task.employee.user.get_full_name() if task.employee else "Unknown",
            'date': task.date.strftime('%Y-%m-%d') if task.date else "-",
            'ward': f"Ward {int(task.landmark.wardno)}" if task.landmark and task.landmark.wardno else "-",
            'cluster': task.cluster.name if task.cluster else "-",
            'priority': task.get_priority_display() if hasattr(task, 'get_priority_display') else task.priority.title(),
            'landmark': task.landmark.name if task.landmark else f"ID: {task.landmark_id}",
            'officer': officer_name,
            'description': task.description or "-",
            'status': "Completed" if task.status == 'COMPLETED' else (task.get_completion_status_display() if task.completion_status and task.completion_status != 'pending' else task.get_status_display()),
            'delay': delay_msg,
            'is_delayed': is_delayed
        })

    return JsonResponse({'data': data})



@login_required
def hierarchy_dashboard(request):
    user = request.user
    if user.role != 'official':
        return redirect('index')
    
    official_profile = getattr(user, 'official', None)
    designation = official_profile.designation if official_profile else ''
    
    # Logic for Chief/HI
    if designation in ['Chief Officer', 'Health Inspector']:
        # If HI, redirect to specific HI Dashboard (Feature Request)
        if designation == 'Health Inspector':
            return redirect('health_inspector_dashboard')
            
        # Get all officers
        officers = Official.objects.filter(designation='Officer').select_related('user')
        
        # HI Access?
        hi_user = Official.objects.filter(designation='Health Inspector').first()
        
        context = {
            'designation': designation,
            'officers': officers,
            'hi_user': hi_user,
            'is_chief': designation == 'Chief Officer'
        }
        return render(request, 'hierarchy_dashboard.html', context)
    
    else:
        # Regular Officer -> redirect to their map
        return redirect('gis_map')

@user_passes_test(is_official)
def gis_map_view(request, officer_id=None):
    user = request.user
    
    # Determine context official
    if officer_id:
        target_user = get_object_or_404(CustomUser, id=officer_id)
        
        # Permission Check
        official_profile = getattr(user, 'official', None)
        designation = official_profile.designation if official_profile else ''
        
        # Allow if:
        # 1. User is the target (Self)
        # 2. User is Chief Officer or Health Inspector
        if user.id != target_user.id and designation not in ['Chief Officer', 'Health Inspector']:
             return HttpResponseForbidden("You do not have permission to view this dashboard.")
        
        context_official = target_user
    else:
        context_official = user

    today = timezone.now().date()
    current_time = timezone.now()

    # --- AUTO-GENERATE ASSIGNMENTS ---
    # Only generate if looking at own dashboard or by admin/chief logic?
    # For now, keep original logic but verify it doesn't duplicate insanely
    # Note: original logic grabbed *any* official. We might want to fix this later.
    if not WorkSchedule.objects.filter(date=today, work_cycle_status='active').exists():
        official = Official.objects.first()
        if official:
            generate_daily_assignments(official)

    # Filter Attendances by the context official's employees
    attendances_today = Attendance.objects.filter(
        date=today,
        employee__official=context_official
    )
    
    # Feature 1: Live Work Monitor (Ordered by Priority)
    # Filter by official
    schedule_qs = WorkSchedule.objects.select_related(
        'employee__user',
        'cluster',
        'landmark'
    ).filter(
        date__lte=today,
        work_cycle_status='active',
        official__user=context_official
    ).exclude(status='COMPLETED').order_by('-priority', 'status')

    # Feature 3: Verification Queue
    # Filter by official
    verification_queue = WorkSchedule.objects.select_related(
        'employee__user', 'landmark', 'cluster', 'submission'
    ).filter(
        submission__status='SUBMITTED',
        employee__official=context_official
    ).order_by('-submission__submitted_at')

    # Feature 4: Completed Works — completed TODAY
    # IMPORTANT: WorkSchedule.submitted_at is always NULL in this system.
    # The actual completion data lives in WorkSubmission table.
    # A work is "completed today" if its WorkSubmission was VERIFIED today.
    from palakkade.models import WorkSubmission
    verified_today_ws_ids = WorkSubmission.objects.filter(
        verified_at__date=today
    ).values_list('work_schedule_id', flat=True)

    completed_works = WorkSchedule.objects.select_related(
        'employee__user', 'landmark', 'cluster', 'submission'
    ).filter(
        id__in=verified_today_ws_ids,
        official__user=context_official,
    ).order_by('-submission__verified_at')

    # Feature 5: Officer Alerts
    alerts = []
    
    # 1. HIGH priority + status = ASSIGNED for too long (> 2 hours)
    two_hours_ago = current_time - timedelta(hours=2)
    # Note: Using an arbitrary "created_at" logic or just high priority assigned today
    late_high_priority = schedule_qs.filter(priority='high', status='ASSIGNED')
    for task in late_high_priority:
        landmark_name = "Unknown"
        if task.landmark:
            landmark_name = task.landmark.name or task.landmark.gid
            
        alerts.append({
            'type': 'warning',
            'message': f"Critical: {task.employee.user.get_full_name() if task.employee else 'Unknown'} hasn't started HIGH priority task at {landmark_name}.",
            'task_id': task.id
        })

    # 2. No attendance for assigned employee
    present_ids = attendances_today.values_list('employee_id', flat=True)
    absent_with_work = schedule_qs.exclude(employee_id__in=present_ids)
    for task in absent_with_work:
        alerts.append({
            'type': 'danger',
            'message': f"Alert: Assigned employee {task.employee.user.get_full_name() if task.employee else 'Unknown'} is ABSENT today.",
            'task_id': task.id
        })

    # Use actual database priorities
    schedule = list(schedule_qs)
    priority_map = {'high': 0, 'medium': 1, 'low': 2}
    
    # Re-sort based on the priorities (safe check for priority string)
    schedule.sort(key=lambda x: (priority_map.get(str(x.priority).lower(), 1), x.status))

    # --- Categorize Works for Side Panel ---
    # NEW LOGIC: All employees who marked attendance are "In Progress"
    present_ids_set = set(present_ids)
    
    # works_not_started is now DEPRECATED - kept as empty list for backward compatibility
    works_not_started = []
    
    # works_in_progress = ALL employees who are PRESENT (marked attendance)
    # This includes both ASSIGNED and IN_PROGRESS status
    works_in_progress = [
        t for t in schedule 
        if t.employee_id in present_ids_set
    ]
    
    # works_blocked = employees with work assigned but are ABSENT
    works_blocked = [
        t for t in schedule
        if t.employee_id not in present_ids_set
    ]

    # --- DELAYED WORKS LOGIC ---
    # Rule 1: Work assigned on a PAST day (date < today) and still not COMPLETED → delayed by N days
    # Rule 2: Work assigned TODAY and not completed after 6 hours from schedule start (midnight) → same-day delay
    # Only count works where the employee IS PRESENT (they showed up but work is still pending)
    six_hours_ago = current_time - timedelta(hours=6)
    works_delayed = []

    for task in schedule:
        # Only flag present employees (absent ones go to works_blocked)
        if task.employee_id not in present_ids_set:
            continue

        if task.date < today:
            # Past day assignment not yet completed
            delay_days = (today - task.date).days
            task.delay_days = delay_days
            task.delay_label = f"{delay_days} Day{'s' if delay_days > 1 else ''} Overdue"
            works_delayed.append(task)

        elif task.date == today:
            # Same-day: flag if more than 6 hours have passed since midnight today
            today_midnight = timezone.make_aware(
                timezone.datetime.combine(today, timezone.datetime.min.time())
            )
            hours_elapsed = (current_time - today_midnight).total_seconds() / 3600
            if hours_elapsed >= 6:
                task.delay_days = 0
                task.delay_label = "Same-Day Delay (6h+)"
                works_delayed.append(task)

    # Sort: most overdue first
    works_delayed.sort(key=lambda x: x.delay_days, reverse=True)

    employee_data = []
    for record in attendances_today:
        emp = record.employee
        if record.latitude and record.longitude:
            employee_data.append({
                'name': f"{emp.user.first_name} {emp.user.last_name}",
                'lat': float(record.latitude),
                'lng': float(record.longitude),
            })

    # Available employees for reassignment (present and not fully loaded)
    # For now, just all employees for simplicity in demo
    # Filter by official
    available_employees = Employee.objects.select_related('user').filter(
        id__in=present_ids,
        official=context_official
    )

    # Grievances for Escalation
    grievances = Grievance.objects.filter(is_resolved=False).select_related('cluster_fk', 'location_fk')

    # --- TEAM STATS (Feature Request) ---
    total_team_count = Employee.objects.filter(official=context_official).count()
    present_team_count = attendances_today.count() # Already filtered by context_official

    # Count Present employees who are actively working (IN_PROGRESS)
    # Filter schedule_qs (which is filtered by official and date=today)
    working_ids = schedule_qs.filter(
        status='IN_PROGRESS', 
        employee_id__in=present_ids
    ).values_list('employee_id', flat=True).distinct()
    working_team_count = len(working_ids)

    idle_team_count = max(0, present_team_count - working_team_count)

    gps_offline_count = attendances_today.filter(latitude__isnull=True).count()

    # Calculate percentages for UI bars
    def calc_pct(val, total):
        return int((val / total * 100)) if total > 0 else 0

    team_stats = {
        'total': total_team_count,
        'present': present_team_count,
        'absent': max(0, total_team_count - present_team_count),
        'working': working_team_count,
        'working_pct': calc_pct(working_team_count, present_team_count),
        'idle': idle_team_count,
        'idle_pct': calc_pct(idle_team_count, present_team_count),
        'gps_offline': gps_offline_count,
        'offline_pct': calc_pct(gps_offline_count, present_team_count),
    }

    # --- SIDEBAR DATA PREPARATION ---
    
    present_employees_list = []
    leave_employees_list = []
    
    # Prefetch relevant data to avoid N+1
    detailed_attendances = attendances_today.select_related(
        'employee', 'employee__user', 'employee__assigned_cluster',
        'work_schedule', 'work_schedule__landmark', 'work_schedule__cluster'
    )

    for att in detailed_attendances:
        emp = att.employee
        work = att.work_schedule
        
        # Fallback: Find active work if not linked
        if not work:
            work = WorkSchedule.objects.filter(
                employee=emp, 
                work_cycle_status='active'
            ).exclude(status='COMPLETED').order_by('-date').first()

        # 1. WARD Info
        ward_info = "Ward Not Assigned"
        if work and work.cluster and (work.cluster.wardname or work.cluster.wardno):
             ward_info = work.cluster.wardname or f"Ward {work.cluster.wardno}"
        elif emp.assigned_cluster and (emp.assigned_cluster.wardname or emp.assigned_cluster.wardno):
             ward_info = emp.assigned_cluster.wardname or f"Ward {emp.assigned_cluster.wardno}"

        # 2. DELAY & EXPECTED TIME Logic
        expected_str = "-"
        delay_str = "No Delay"
        
        if work:
            # Check Date Difference
            if work.date < today:
                delta = today - work.date
                delay_str = f"Delayed by {delta.days} Days"
                expected_str = f"Due: {work.date.strftime('%d %b')}"
            
            elif work.date == today:
                # Today's Logic: 4 Hours Grace from Check-in
                if att.check_in:
                    # Deadline is 4 hours after check-in
                    deadline = att.check_in + timedelta(hours=4)
                    expected_str = deadline.strftime('%I:%M %p')
                    
                    now = timezone.now()
                    if now > deadline:
                        diff = now - deadline
                        hours, remainder = divmod(diff.seconds, 3600)
                        minutes = remainder // 60
                        delay_str = f"Delayed by {hours}h {minutes}m"
                    else:
                        delay_str = "On Track"
                else:
                    expected_str = "Waiting for Login"
                    
        # 3. TASK Name
        task_display = "No Active Assignment"
        if work:
            if work.landmark and work.landmark.name:
                task_display = work.landmark.name
            else:
                task_display = work.get_task_type_display()

        # 4. LOCATION
        loc_str = "GPS Not Captured"
        if att.latitude and att.longitude:
             # Basic formatted string
             loc_str = f"{att.latitude:.5f}, {att.longitude:.5f}"

        emp_data = {
            'id': emp.id,
            'name': emp.user.get_full_name() or emp.user.username,
            'phone': emp.phone,
            'image': emp.image.url if emp.image else '/static/images/default_user.png',
            'lat': att.latitude,
            'lng': att.longitude,
            'check_in': att.check_in.strftime('%I:%M %p') if att.check_in else 'Not Logged In',
            'work_location': loc_str,
            'work_status': work.status if work else 'PRESENT',
            'task_name': task_display,
            'ward': ward_info,
            'allotted_time': f"{work.estimated_minutes} mins" if work else '-',
            'work_priority': work.priority if work else 'low',
            'expected_accept_time': expected_str, 
            'delay_info': delay_str
        }

        # CATEGORIZATION LOGIC
        if att.status == 'LEAVE':
            leave_employees_list.append(emp_data)
        elif att.check_in:
            present_employees_list.append(emp_data)
        # Else: Record exists but no check-in and not leave? (e.g. Absent record)
        # For now, we skip them from Present list. 
        # Usually Absent people are handled in separate query below, but check validity.

    # 2. Absent Employees
    # Get all employees for this official, exclude those who are Present OR On Leave
    # Note: Ramani (Leave) has a record, so she is in attendances_today.
    # We must exclude her from Absent list (she is on Leave, not Absent without permission).
    # But current logic below calculates "Absent = Total - Records".
    # If Ramani has a record, she is Excluded from Absent list. Correct.
    
    all_emp_ids = Employee.objects.filter(official=context_official).values_list('id', flat=True)
    
    # Employees who have ANY record today (Present, Leave, Absent)
    recorded_ids = attendances_today.values_list('employee_id', flat=True)
    
    absent_emp_qs = Employee.objects.filter(
        id__in=set(all_emp_ids) - set(recorded_ids)
    ).select_related('user')
    
    absent_employees_list = []
    for emp in absent_emp_qs:
        absent_employees_list.append({
            'name': emp.user.get_full_name() or emp.user.username,
            'department': emp.department
        })

    # Serialize for JS (Present Only covers map markers generally)
    present_employees_json = json.dumps(present_employees_list)

    total_works_count = len(schedule) + completed_works.count()
    
    # Recalculate Stats for Sidebar Counts
    team_stats['present'] = len(present_employees_list)
    team_stats['leave'] = len(leave_employees_list)
    team_stats['absent'] = len(absent_employees_list) + attendances_today.filter(status='ABSENT').count()

    total_works_count = len(schedule) + completed_works.count()

    return render(request, 'gis_map_new.html', {
        'context_official_id': context_official.id,
        'employee_data': employee_data,
        'schedule': schedule,
        'works_not_started': works_not_started,
        'works_in_progress': works_in_progress,
        'works_blocked': works_blocked,
        'works_delayed': works_delayed,
        'verification_queue': verification_queue,
        'completed_works': completed_works,
        'total_works_count': total_works_count,
        'alerts': alerts,
        'available_employees': available_employees,
        'grievances': grievances,
        'today': today,
        'current_officer': context_official,
        'is_viewer_admin': user.id != context_official.id,
        'team_stats': team_stats,
        'present_employees_list': present_employees_list,
        'present_employees_json': present_employees_json, # For JS
        'absent_employees_list': absent_employees_list,
        'leave_employees_list': leave_employees_list,
    })

@require_POST
@user_passes_test(is_official)
def reassign_work_ajax(request):
    task_id = request.POST.get('task_id')
    new_employee_id = request.POST.get('employee_id')
    
    task = get_object_or_404(WorkSchedule, id=task_id)
    new_emp = get_object_or_404(Employee, id=new_employee_id)
    
    task.employee = new_emp
    task.reassigned_by = request.user
    task.reassigned_at = timezone.now()
    task.save()
    
    return JsonResponse({"status": "success", "message": f"Task reassigned to {new_emp.user.get_full_name()}"})

@login_required
def health_inspector_dashboard(request):
    # AUTO-REJECT LOGIC (Daily Cutoff 3 PM)
    now = timezone.localtime(timezone.now())
    today_date = now.date()
    if now.hour >= 15: # 3 PM
        expired_requests = LeaveRequest.objects.filter(status='PENDING', start_date=today_date)
        for req in expired_requests:
            req.status = 'REJECTED'
            req.save()
            att, _ = Attendance.objects.get_or_create(employee=req.employee, date=today_date)
            att.status = 'ABSENT'
            att.save()
            
            # Block Today's Works (User Requirement 4)
            WorkSchedule.objects.filter(
                employee=req.employee, 
                date=today_date
            ).update(status='BLOCKED')

            EmployeeMessage.objects.create(
                employee=req.employee,
                sender=request.user,
                message=f"Leave request for {today_date} rejected automatically (3 PM cutoff). Marked ABSENT."
            )

    user = request.user
    official_profile = getattr(user, 'official', None)
    if not official_profile or official_profile.designation not in ['Health Inspector', 'Chief Officer']:
        return redirect('index') # or forbidden

    today = timezone.now().date()
    
    # 1. Officers & Stats
    officers = Official.objects.filter(designation='Officer').select_related('user')
    officer_stats = {}
    reports = {}
    
    for off in officers:
        employees_count = Employee.objects.filter(official=off.user).count()
        officer_stats[off.user.id] = employees_count
        
        # Report Data
        # Fetch Employees under this officer
        officer_employees = Employee.objects.filter(official=off.user)
        employees_count = officer_employees.count()
        
        # 1. Employee Leave Status
        # Check Attendance status='LEAVE' for today
        leave_count = Attendance.objects.filter(
            employee__in=officer_employees, 
            date=today, 
            status='LEAVE'
        ).count()
        # 2. Work Statuses
        # Fix: Filter works by Employee's Supervisor (the Officer), not the assignment creator
        # Fix 2: Include Past Active Works (Carry-over tasks) + Today's Works
        from django.db.models import Q
        ws = WorkSchedule.objects.filter(
            employee__official=off.user
        ).filter(
            Q(date=today) | 
            (Q(date__lt=today) & Q(work_cycle_status='active') & ~Q(status='COMPLETED'))
        )
        
        total_works = ws.count()
        doing_works = ws.filter(status='IN_PROGRESS').count()
        not_started = ws.filter(status__in=['ASSIGNED', 'PENDING', 'pending']).count() 
        completed_works = ws.filter(status='COMPLETED').count()
        
        # 3. Work Submission Statuses
        # Routine
        routine_pending = WorkSubmission.objects.filter(
            work_schedule__in=ws, 
            status='SUBMITTED'
        ).count()
        
        # Special
        from .models_special import SpecialWorkSubmission
        special_pending = SpecialWorkSubmission.objects.filter(
            special_work__official__user=off.user,
            special_work__status='SUBMITTED'
        ).count()

        pending_verification = routine_pending + special_pending
        
        verified_submissions = WorkSubmission.objects.filter(
            work_schedule__in=ws, 
            status='VERIFIED'
        ).count()
        
        rejected_submissions = WorkSubmission.objects.filter(
            work_schedule__in=ws, 
            status='REJECTED'
        ).count()

        reports[off.user.id] = {
            'total_employees': employees_count,
            'leave_count': leave_count,
            'total_works': total_works,
            'doing_works': doing_works,
            'not_started': not_started,
            'completed': completed_works,
            'pending_verification': pending_verification,
            'routine_pending': routine_pending,
            'special_pending': special_pending,
            'verified': verified_submissions,
            'rejected': rejected_submissions,
            'locations': list(ws.values_list('landmark__name', flat=True).distinct())
        }

    # 2. Leave Requests
    leave_requests = list(LeaveRequest.objects.filter(status='PENDING').select_related('employee__user'))
    for req in leave_requests:
        works = WorkSchedule.objects.filter(employee=req.employee, date=req.start_date)
        req.work_count = works.count()
        req.work_locations = list(works.values_list('landmark__name', flat=True))

    # 3. Master Attendance History
    # Fetch all for now, maybe pagination later
    attendance_history = Attendance.objects.all().select_related('employee__user', 'employee__official', 'work_schedule__landmark').order_by('-date')[:50]
    
    # 4. Recent Completions (Notifications)
    recent_completions = WorkSubmission.objects.filter(
        work_schedule__date=today
    ).select_related('employee__user', 'work_schedule').order_by('-submitted_at')[:10]

    # Calculate hours (simplified)
    # Note: real calculation would be more complex
    
    # 5. Dropdown Data for Manual Assignment
    all_employees = Employee.objects.select_related('user').all()
    all_officers = Official.objects.select_related('user').filter(designation__in=['Officer', 'Monitor'])
    all_clusters = Cluster.objects.all().order_by('name')
    all_landmarks = SLandmark.objects.all().order_by('name')[:1000] # Limit for performance
    
    all_wards = Ward.objects.all().order_by('wardno')
    all_services = Service.objects.filter(active=True).order_by('name')
    
    context = {
        'officers': officers,
        'today': today,
        'officer_stats': officer_stats,
        'leave_requests': leave_requests,
        'attendance_history': attendance_history,
        'reports': reports,
        'recent_completions': recent_completions,
        'all_employees': all_employees,
        'all_officers': all_officers,
        'clusters': all_clusters,
        'landmarks': all_landmarks,
        'wards': all_wards,
        'services': all_services,
        'task_types': WorkSchedule._meta.get_field('task_type').choices,
    }
    
    return render(request, 'health_inspector_dashboard.html', context)


@require_POST
@login_required
def health_inspector_assign_special_work(request):
    """Assign a special work (event/emergency) to multiple employees at once"""
    from datetime import datetime
    user = request.user
    official_profile = getattr(user, 'official', None)
    if not official_profile or official_profile.designation not in ['Health Inspector', 'Chief Officer']:
        messages.error(request, "Access denied. Action restricted to Health Inspectors.")
        return redirect('index')
        
    try:
        employee_ids = request.POST.getlist('employee_ids')
        official_id = request.POST.get('official_id') # Monitoring officer
        date_str = request.POST.get('date')
        ward_id = request.POST.get('ward_id')
        area_text = request.POST.get('area_text') # TYPING FIELD as requested
        service_id = request.POST.get('service_id') # Special work type from Service table
        priority = request.POST.get('priority', 'medium')
        description_base = request.POST.get('description', 'Special Work Assignment')
        
        if not employee_ids or not official_id or not date_str:
            messages.error(request, "Missing essential data: Employees, Date, or Monitoring Officer.")
            return redirect('health_inspector_dashboard')
            
        monitoring_officer = get_object_or_404(Official, id=official_id)
        work_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        
        # Ward info
        ward_info = ""
        if ward_id:
            try:
                ward = Ward.objects.get(gid=ward_id)
                ward_info = f" | {ward}"
            except: pass
            
        # Service/Task Type Name
        special_task_name = "Special Duty"
        if service_id:
            try:
                service = Service.objects.get(id=service_id)
                special_task_name = service.name
            except: pass

        # Compile full description
        full_desc = f"{special_task_name} at {area_text}{ward_info}. {description_base}"

        count = 0
        for emp_id in employee_ids:
            try:
                employee = Employee.objects.get(id=emp_id)
                WorkSchedule.objects.create(
                    official=monitoring_officer,
                    employee=employee,
                    date=work_date,
                    task_type='general', 
                    work_type='special', 
                    priority=priority,
                    status='ASSIGNED',
                    description=full_desc,
                    is_auto_generated=False,
                    is_finalized=True,
                    work_cycle_status='active',
                    is_active=True
                )
                count += 1
            except Exception as e:
                print(f"Error assigning to {emp_id}: {e}")
            
        messages.success(request, f"Successfully distributed '{special_task_name}' to {count} employees!")
        
    except Exception as e:
        messages.error(request, f"Global Assignment Error: {str(e)}")
        
    return redirect('health_inspector_dashboard')
def health_inspector_assign_work(request):
    """View to manually assign work by Health Inspector/Chief Officer"""
    from datetime import datetime
    user = request.user
    official_profile = getattr(user, 'official', None)
    if not official_profile or official_profile.designation not in ['Health Inspector', 'Chief Officer']:
        messages.error(request, "Access denied. High-level authorization required.")
        return redirect('index')
        
    try:
        employee_id = request.POST.get('employee_id')
        official_id = request.POST.get('official_id') # Monitoring officer
        date_str = request.POST.get('date')
        cluster_id = request.POST.get('cluster_id')
        landmark_id = request.POST.get('landmark_id')
        task_type = request.POST.get('task_type', 'general')
        work_type = request.POST.get('work_type', 'routine')
        priority = request.POST.get('priority', 'medium')
        status = request.POST.get('status', 'ASSIGNED')
        description = request.POST.get('description', 'Manually assigned by Health Inspector')
        
        # Validation
        if not employee_id or not official_id or not date_str:
            messages.error(request, "Employee, Monitoring Officer, and Date are required.")
            return redirect('health_inspector_dashboard')
            
        employee = get_object_or_404(Employee, id=employee_id)
        monitoring_officer = get_object_or_404(Official, id=official_id)
        work_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        
        # Optional cluster/landmark
        cluster = None
        if cluster_id:
            cluster = Cluster.objects.get(id=cluster_id)
            
        # Create work schedule
        # Note: We set is_active=True as it's a manual override/addition
        work = WorkSchedule.objects.create(
            official=monitoring_officer,
            employee=employee,
            date=work_date,
            cluster=cluster,
            task_type=task_type,
            work_type=work_type,
            priority=priority,
            status=status,
            description=description,
            is_auto_generated=False,
            is_finalized=True,
            immutable=False,
            work_cycle_status='active',
            is_active=True
        )
        
        if landmark_id:
            work.landmark_id = int(landmark_id)
            work.save()
            
        messages.success(request, f"New work assigned to {employee.user.get_full_name()} successfully!")
        
    except Exception as e:
        messages.error(request, f"Assignment Error: {str(e)}")
        
    return redirect('health_inspector_dashboard')


@require_POST
@login_required
def handle_leave_request(request):
    req_id = request.POST.get('req_id')
    action = request.POST.get('action')
    
    req = get_object_or_404(LeaveRequest, id=req_id)
    official = request.user.official
    
    if action == 'approve':
        req.status = 'APPROVED'
        req.reviewed_by = official
        req.save()
        
        # 1. Update Attendance -> LEAVE
        attendance, created = Attendance.objects.get_or_create(
            employee=req.employee,
            date=req.start_date
        )
        attendance.status = 'LEAVE'
        # If they haven't checked in, we can leave check_in null or maybe set a dummy?
        # User implies attendance record should just SHOW leave.
        attendance.save()
        
        # 2. Block Today's Works
        WorkSchedule.objects.filter(
            employee=req.employee, 
            date=req.start_date
        ).update(status='BLOCKED')
        
        # Notify Employee
        EmployeeMessage.objects.create(
            employee=req.employee,
            sender=request.user,
            message=f"Your leave request for {req.start_date} has been APPROVED. Work is blocked."
        )
        
    elif action == 'reject':
        req.status = 'REJECTED'
        req.reviewed_by = official
        req.save()
        
        # 1. Update Attendance -> ABSENT
        attendance, created = Attendance.objects.get_or_create(
            employee=req.employee,
            date=req.start_date
        )
        attendance.status = 'ABSENT'
        attendance.save()
         
        # Work stays ASSIGNED (no change needed)
        
        EmployeeMessage.objects.create(
            employee=req.employee,
            sender=request.user,
            message=f"Your leave request for {req.start_date} has been REJECTED. You must work today."
        )
        
    return JsonResponse({'status': 'success'})

@require_POST
@user_passes_test(is_official)
def verify_work_ajax(request):
    task_id = request.POST.get('task_id')
    action = request.POST.get('action') # 'verify', 'reject', 'flag'
    remarks = request.POST.get('remarks', '')

    task = get_object_or_404(WorkSchedule, id=task_id)
    
    if action == 'verify':
        task.completion_status = 'verified'
        task.status = 'COMPLETED'
        task.work_cycle_status = 'completed'
    elif action == 'reject':
        task.completion_status = 'pending'
        task.status = 'ASSIGNED'
    elif action == 'flag':
        task.completion_status = 'flagged'
    
    task.save()
    
    # If using WorkSubmission model, update that too if it exists
    submission = getattr(task, 'submission', None)
    if submission:
        if action == 'verify':
            submission.status = 'VERIFIED'
            submission.verified_at = timezone.now()
            submission.save()
        elif action == 'reject':
            submission.status = 'REJECTED'
            submission.save()
            
    return JsonResponse({"status": "success", "message": f"Work {action}ed successfully."})

@require_POST
@user_passes_test(is_official)
def escalate_grievance_ajax(request):
    grievance_id = request.POST.get('grievance_id')
    employee_id = request.POST.get('employee_id')
    
    grievance = get_object_or_404(Grievance, id=grievance_id)
    employee = get_object_or_404(Employee, id=employee_id)
    official = get_object_or_404(Official, user=request.user)
    
    # Create high-priority work schedule
    work = WorkSchedule.objects.create(
        official=official,
        employee=employee,
        date=timezone.now().date(),
        cluster=grievance.cluster_fk or employee.assigned_cluster,
        task_type=f"Grievance: {grievance.category}",
        priority='high',
        description=f"Escalated from Grievance #{grievance.id}: {grievance.description}",
        status='ASSIGNED',
        work_cycle_status='active'
    )
    
    # Mark grievance as "resolved" (or linked)
    grievance.is_resolved = True
    grievance.save()
    
    return JsonResponse({
        "status": "success", 
        "message": f"Grievance escalated to high-priority task for {employee.user.get_full_name()}"
    })



def submit_grievance(request):
    if request.method == "POST":
        is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.POST.get('is_ajax') == 'true'
        
        import string
        import random
        comp_id = 'PKD-' + ''.join(random.choices(string.digits, k=6))
        
        try:
            # For dashboard form data or existing form data
            full_name = request.POST.get("full_name")
            phone = request.POST.get("phone")
            email = request.POST.get("email")
            address = request.POST.get("address")
            category = request.POST.get("category")
            description = request.POST.get("description")
            ward_number = request.POST.get("ward_number")
            
            grievance = Grievance.objects.create(
                complaint_id=comp_id,
                full_name=full_name,
                phone=phone,
                email=email,
                address=address,
                category=category,
                description=description,
                ward_number=ward_number if ward_number else None,
                image=request.FILES.get("image"),
                video=request.FILES.get("video")
            )
            
            if is_ajax:
                return JsonResponse({
                    'status': 'success',
                    'message': 'Grievance submitted successfully.',
                    'complaint_id': comp_id
                })
            
            messages.success(request, f"Your grievance has been submitted successfully. ID: {comp_id}")
            return redirect('submit_grievance')
            
        except Exception as e:
            if is_ajax:
                return JsonResponse({
                    'status': 'error',
                    'message': str(e)
                })
            messages.error(request, f"Submission failed: {str(e)}")

    return render(request, "grievance_form.html")


def view_grievances(request):
    # Show all grievances to the official, newest first
    grievances=Grievance.objects.all().order_by('-submitted_at')
    return render(request,'view_grievances.html',{'grievances':grievances})


@login_required
def resolve_grievance(request,grievance_id):
    grievance = get_object_or_404(Grievance, id=grievance_id)
    grievance.is_resolved = True
    grievance.save()
    messages.success(request, f"Grievance {grievance.complaint_id} has been marked as resolved.")
    return redirect('view_grievances')






def employee_work_view(request):
    today = timezone.now().date()
    works = WorkSchedule.objects.filter(
        employee__user=request.user,
        date=today
    )
    return render(request, "employee_work.html", {"works": works})



def is_official(user):
    return user.is_authenticated and user.role == 'official'


@user_passes_test(is_official)
def generate_assignments_view(request):
    if request.method == "POST":
        call_command("generate_daily_assignments")
        return JsonResponse({"status": "success", "message": "Assignments generated"})
    return JsonResponse({"status": "fail", "message": "Invalid request"})



@user_passes_test(is_official)
def gis_preview_view(request):
    today = timezone.now().date()
    schedule = WorkSchedule.objects.select_related(
        'employee__user',
        'cluster',
        'landmark'
    ).filter(
        date=today,
        work_cycle_status='active'
    ).order_by('employee_id')

    return render(request, 'gis_preview.html', {
        'schedule': schedule,
        'today': today
    })





@require_POST
@user_passes_test(is_official)
def finalize_assignments_view(request):
    today = timezone.now().date()

    WorkSchedule.objects.filter(
        date=today,
        is_auto_generated=True,
        is_finalized=False
    ).update(is_finalized=True)

    return JsonResponse({
        "status": "success",
        "message": "Assignments finalized"
    })







# @login_required
# # def submit_work(request,work_id):
# #     employee = request.user.employee

# #     work_schedule = get_object_or_404(
# #         WorkSchedule,
# #         id=work_id,
# #         employee=employee,
# #         status__in=["ASSIGNED","IN_PROGRESS"]
# #     )
# #     if request.method == "POST":
# #         before_image = request.FILES.get("before_image")
# #         after_image = request.FILES.get("after_image")
# #         latitude = request.POST.get("latitude")
# #         longitude = request.POST.get("longitude")
# #         description = request.POST.get("description")
# #         if not before_image or not after_image:
# #             messages.error(request, "At least two images are required.")
# #             return redirect(request.path)
# #         WorkSubmission.objects.create(
# #             work_schedule=work_schedule,
# #             employee=employee,
# #             before_image=before_image,   # ✅ FIXED
# #             after_image=after_image,     # ✅ FIXED
# #             latitude=latitude,
# #             longitude=longitude,
# #             description=description)
# #         work_schedule.status = "IN_PROGRESS"
# #         work_schedule.save()
# #         messages.success(request, "Work submitted successfully.")
# #         return redirect("employee_dashboard")
# #     return render(request,"employee_submit_work.html",{
# #         "work": work_schedule   # ✅ IMPORTANT (see template fix below)
# #     })




# def submit_work(request,work_id):
#     employee = request.user.employee

#     work_schedule = get_object_or_404(
#         WorkSchedule,
#         id=work_id,
#         employee=employee,
#         status__in=["ASSIGNED", "IN_PROGRESS"]
#     )

#     if request.method == "POST":
#         before_image = request.FILES.get("before_image")
#         after_image = request.FILES.get("after_image")
#         latitude = request.POST.get("latitude")
#         longitude = request.POST.get("longitude")
#         description = request.POST.get("description")

#         # 1️⃣ Image validation
#         if not before_image or not after_image:
#             messages.error(request, "At least two images are required.")
#             return redirect(request.path)
        


#         # 2️⃣ GPS validation (THIS FIXES YOUR ERROR)
#         if not latitude or not longitude:
#             messages.error(request, "Location not captured. Please enable GPS and try again.")
#             return redirect(request.path)

#         try:
#             latitude = Decimal(latitude)
#             longitude = Decimal(longitude)
#         except:
#             messages.error(request, "Invalid location data.")
#             return redirect(request.path)
        

#         submission,created = WorkSubmission.objects.get_or_create(
#             work_schedule=work_schedule,
#             defaults={
#                 "employee": employee
#             }
#         )
#         if submission.status == "VERIFIED":
#             messages.error(request, "This work is already verified and cannot be modified.")
#             return redirect("employee_dashboard")

#         # 3️⃣ Create submission
#         WorkSubmission.objects.create(
#             work_schedule=work_schedule,
#             employee=employee,
#             before_image=before_image,
#             after_image=after_image,
#             latitude=latitude,
#             longitude=longitude,
#             description=description
#         )

#         # 4️⃣ Update work status
#         submission.before_image = before_image
#         submission.after_image = after_image
#         submission.latitude = latitude
#         submission.longitude = longitude
#         submission.description = description
#         submission.status = "SUBMITTED"
#         work_schedule.status = "IN_PROGRESS"
#         work_schedule.save()

#         messages.success(request, "Work submitted successfully.")
#         return redirect("employee_dashboard")

#     return render(
#         request,
#         "employee_submit_work.html",
#         {"work": work_schedule}
#     )






# @login_required
# def submit_work(request, work_id):
#     employee = request.user.employee
#     work_schedule = get_object_or_404(
#         WorkSchedule,
#         id=work_id,
#         employee=employee,
#         status__in=["ASSIGNED", "IN_PROGRESS", "REJECTED"]
#     )
#     if request.method == "POST":
#         before_image = request.FILES.get("before_image")
#         after_image = request.FILES.get("after_image")
#         latitude = request.POST.get("latitude")
#         longitude = request.POST.get("longitude")
#         description = request.POST.get("description")
#         # Image validation
#         if not before_image or not after_image:
#             messages.error(request, "Both before and after images are required.")
#             return redirect(request.path)

#         # GPS validation
#         if not latitude or not longitude:
#             messages.error(request, "Location not captured. Please enable GPS.")
#             return redirect(request.path)

#         try:
#             latitude = Decimal(latitude)
#             longitude = Decimal(longitude)
#         except:
#             messages.error(request, "Invalid location data.")
#             return redirect(request.path)

#         # Get existing submission (ONLY ONE PER WORK)
#         # submission, created = get_object_or_404(
#         #     WorkSubmission,
#         #     work_schedule=work_schedule,
#         #     employee=employee
#         # )
#         submission, created = WorkSubmission.objects.get_or_create(
#     work_schedule=work_schedule,
#     employee=employee,
#     defaults={
#         "status": "SUBMITTED",
#         "latitude": latitude,
#         "longitude": longitude,
#         "description": description,
#         "before_image": before_image,
#         "after_image": after_image,
#     }
# )


#         # Protect verified submissions
#         if submission.status == "VERIFIED":
#             messages.error(
#                 request,
#                 "This work has already been verified and cannot be modified."
#             )
#             return redirect("employee_dashboard")

#         # Update rejected / in-progress submission
#         submission.before_image = before_image
#         submission.after_image = after_image
#         submission.latitude = latitude
#         submission.longitude = longitude
#         submission.description = description
#         submission.status = "SUBMITTED"
#         submission.save()

#         # Update work schedule
#         work_schedule.status = "IN_PROGRESS"
#         work_schedule.save()

#         messages.success(request, "Work submitted successfully.")
#         return redirect("employee_dashboard")

#     return render(
#         request,
#         "employee_submit_work.html",
#         {"work": work_schedule}
#     )








# @login_required
# def attendance_map_data(request):
#     date = request.GET.get("date", timezone.now().date())

#     employees = Employee.objects.select_related("user", "assigned_cluster")
#     data = []

#     for emp in employees:
#         today = Attendance.objects.filter(employee=emp, date=date)\
#                                   .select_related("work_schedule").first()

#         if today:
#             data.append({
#                 "id": emp.id,
#                 "name": emp.user.get_full_name(),
#                 "image": emp.image.url if emp.image else "",
#                 "status": "PRESENT",
#                 "lat": today.latitude,
#                 "lng": today.longitude,
#                 "photo": today.photo.url,
#                 "check_in": today.check_in,
#                 "check_out": today.check_out,
#                 "cluster": today.work_schedule.cluster.name if today.work_schedule.cluster else "",
#                 "landmark": str(today.work_schedule.landmark) if today.work_schedule.landmark else ""
#             })
#         else:
#             last = Attendance.objects.filter(employee=emp).order_by("-date").first()
#             if last:
#                 data.append({
#                     "id": emp.id,
#                     "name": emp.user.get_full_name(),
#                     "image": emp.image.url if emp.image else "",
#                     "status": "LAST_ACTIVE",
#                     "lat": last.latitude,
#                     "lng": last.longitude,
#                     "last_date": last.date
#                 })

#     return JsonResponse(data, safe=False)


@login_required
def submit_work(request, work_id):
    employee = request.user.employee

    work_schedule = get_object_or_404(
        WorkSchedule,
        id=work_id,
        employee=employee,
        status__in=["ASSIGNED", "IN_PROGRESS", "REJECTED"]
    )

    if request.method == "POST":
        before_image = request.FILES.get("before_image")
        after_image = request.FILES.get("after_image")
        latitude = request.POST.get("latitude")
        longitude = request.POST.get("longitude")
        description = request.POST.get("description")

        if not before_image or not after_image:
            messages.error(request, "Both before and after images are required.")
            return redirect(request.path)

        if not latitude or not longitude:
            messages.error(request, "Location not captured. Please enable GPS.")
            return redirect(request.path)

        try:
            latitude = Decimal(latitude)
            longitude = Decimal(longitude)
        except:
            messages.error(request, "Invalid location data.")
            return redirect(request.path)

        submission, created = WorkSubmission.objects.get_or_create(
            work_schedule=work_schedule,
            employee=employee,
            defaults={
                "before_image": before_image,
                "after_image": after_image,
                "latitude": latitude,
                "longitude": longitude,
                "description": description,
                "status": "SUBMITTED",
            }
        )

        if not created:
            if submission.status == "VERIFIED":
                messages.error(
                    request,
                    "This work has already been verified and cannot be modified."
                )
                return redirect("employee_dashboard")

            submission.before_image = before_image
            submission.after_image = after_image
            submission.latitude = latitude
            submission.longitude = longitude
            submission.description = description
            submission.status = "SUBMITTED"
            submission.save()

        work_schedule.status = "IN_PROGRESS"
        work_schedule.completion_status = 'submitted'
        work_schedule.save()

        messages.success(request, "Work submitted successfully.")
        return redirect("employee_dashboard")

    return render(
        request,
        "employee_submit_work.html",
        {"work": work_schedule}
    )
















@login_required
def attendance_map_data(request):
    today = timezone.now().date()
    officer_id = request.GET.get('officer_id')
    result = []

    employees = Employee.objects.select_related("user", "assigned_cluster")
    
    if officer_id:
        employees = employees.filter(official_id=officer_id)

    for emp in employees:
        # get today's attendance
        attendance = Attendance.objects.filter(
            employee=emp,
            date=today
        ).select_related("work_schedule", "work_schedule__landmark").first()

        # if not present today → last attendance
        status = "ABSENT"
        latitude = None
        longitude = None
        
        # 1. Check Today's Record
        if attendance:
             status = attendance.status
             latitude = attendance.latitude
             longitude = attendance.longitude
             
        # 2. If Today has no location (Leave/Absent), fetch Last Known
        if not latitude or not longitude:
             last_att = Attendance.objects.filter(employee=emp, latitude__isnull=False).order_by("-date").first()
             if last_att:
                 latitude = last_att.latitude
                 longitude = last_att.longitude
                 # Do NOT overwrite status (Keep 'LEAVE' or 'ABSENT')
                 # Unless today had no record at all -> Then status is ABSENT
                 if not attendance:
                     status = "ABSENT"

        if not latitude or not longitude:
            continue
            
        # 3. Proceed to append with (status, latitude, longitude)

        if not latitude or not longitude:
             continue

        result.append({
            "employee_id": emp.id,
            "name": emp.user.get_full_name(),
            "status": status,
            "latitude": latitude,
            "longitude": longitude,
            "check_in": attendance.check_in.strftime("%H:%M") if attendance and attendance.check_in else None,
            "check_out": attendance.check_out.strftime("%H:%M") if attendance and attendance.check_out else None,
            "date": attendance.date.strftime("%Y-%m-%d") if attendance else today.strftime("%Y-%m-%d"),
            "employee_image": emp.image.url if emp.image else "",
            "cluster": emp.assigned_cluster.name if emp.assigned_cluster else "",
            "location_name": (
                attendance.work_schedule.landmark.name
                if attendance and attendance.work_schedule and attendance.work_schedule.landmark
                else ""
            ),
        })

    return JsonResponse(result, safe=False)










# @login_required
# def work_layer_data(request):
#     today = timezone.now().date()

#     data = WorkSchedule.objects.filter(
#         date=today,
#         attendance__check_in__isnull=False
#     ).select_related("employee").values(
#         "employee__name",
#         "employee__id",
#         "status",
#         "attendance__latitude",
#         "attendance__longitude"
#     )

#     result = []
#     for w in data:
#         if w["attendance__latitude"] and w["attendance__longitude"]:
#             result.append({
#                 "name": w["employee__name"],
#                 "employee_id": w["employee__id"],
#                 "status": w["status"],
#                 "lat": w["attendance__latitude"],
#                 "lng": w["attendance__longitude"],
#             })

#     return JsonResponse(result, safe=False)

# @login_required
# def work_layer_data(request):

#     submissions = (
#         WorkSubmission.objects
#         .filter(work_schedule__status__in=["IN_PROGRESS", "COMPLETED"])
#         .select_related("employee", "employee__user", "work_schedule")
#     )

#     data = []

#     for sub in submissions:
#         if not sub.latitude or not sub.longitude:
#             continue

#         data.append({
#             "employee_id": sub.employee.id,
#             "name": sub.employee.name,   # ✅ SAFE NOW
#             "latitude": float(sub.latitude),
#             "longitude": float(sub.longitude),
#             "work_status": sub.work_schedule.status,
#         })

#     return JsonResponse(data, safe=False)





# from django.http import JsonResponse
# from django.utils.timezone import now

# @login_required
# def work_layer_data(request):
#     today = now().date()

#     data = []

#     attendances = Attendance.objects.filter(
#         date=today,
#         check_in__isnull=False,
#         check_out__isnull=True
#     ).select_related(
#         "employee",
#         "employee__user",
#         "employee__workschedule"
#     )

#     for att in attendances:
#         work = WorkSchedule.objects.filter(
#             employee=att.employee,
#             date=today
#         ).first()

#         data.append({
#             "employee_id": att.employee.id,
#             "name": att.employee.user.get_full_name() or att.employee.user.username,
#             "lat": float(att.latitude),
#             "lng": float(att.longitude),
#             "work_status": work.status if work else "NOT_ASSIGNED"
#         })

#     return JsonResponse(data, safe=False)












@login_required
def work_layer_data(request):
    today = now().date()
    officer_id = request.GET.get('officer_id')

    qs = (
        Attendance.objects
        .filter(date=today, check_in__isnull=False)
        .select_related("employee", "employee__user", "work_schedule")
    )
    
    if officer_id:
        qs = qs.filter(employee__official_id=officer_id)

    data = []

    for a in qs:
        data.append({
            "employee_id": a.employee.id,
            "name": a.employee.user.get_full_name() or a.employee.user.username,
            "image": a.employee.image.url if a.employee.image else "",
            "lat": float(a.latitude),
            "lng": float(a.longitude),
            "check_in": a.check_in.strftime('%I:%M %p') if a.check_in else "",
            "work_status": a.work_schedule.status if a.work_schedule else "UNKNOWN",
            "work_location": a.work_schedule.landmark.name if (a.work_schedule and a.work_schedule.landmark) else "Unknown" 
        })

    return JsonResponse(data, safe=False)








def action_queue_data(request):
    today = timezone.now().date()
    now = timezone.now()

    # 1. Works pending verification
    pending_works = WorkSubmission.objects.filter(
        status="SUBMITTED"
    ).count()

    # 2. Rejected works not resubmitted
    rejected_works = WorkSubmission.objects.filter(
        status="REJECTED"
    ).count()

    # 3. Absent employees today
    total_employees = Employee.objects.count()

    present_today = Attendance.objects.filter(
        date=today,
        check_in__isnull=False
    ).values_list("employee_id", flat=True)

    absent_employees = total_employees - len(set(present_today))

    # 4. Old grievances (>8 hours & unresolved)
    eight_hours_ago = now - timedelta(hours=8)

    old_grievances = Grievance.objects.filter(
        is_resolved=False,
        submitted_at__lt=eight_hours_ago
    ).count()

    return JsonResponse({
        "pending_works": pending_works,
        "rejected_works": rejected_works,
        "absent_employees": absent_employees,
        "old_grievances": old_grievances,
    })




@login_required
def generate_assignments_view(request):
    official = getattr(request.user, 'official', None)
    if not official:
        messages.error(request, "Only officials can generate assignments.")
        return redirect('health_inspector_dashboard')

    count = generate_daily_assignments(official)
    messages.success(request, f"Successfully created {count} task assignments.")
    return redirect('health_inspector_dashboard')

@login_required
def start_work(request, work_id):
    work = get_object_or_404(WorkSchedule, id=work_id)
    if request.method == "POST":
        work.status = 'IN_PROGRESS'
        work.save()
    return redirect('employee_dashboard')


# ==================== ADMIN MANAGEMENT VIEWS ====================

@login_required
def admin_management_view(request):
    """Professional Municipality Admin Control Panel"""
    if request.user.role != 'admin':
        messages.error(request, "Access denied. Admin only.")
        return redirect('index')
    
    today = timezone.now().date()
    from datetime import timedelta
    
    # ===== EMPLOYEES =====
    employees = Employee.objects.select_related('user', 'assigned_cluster', 'official').all()
    total_employees = employees.count()
    
    # Calculate ready vs blocked employees
    ready_employees_count = 0
    blocked_employees_count = 0
    for emp in employees:
        if emp.is_ready_for_new_work():
            ready_employees_count += 1
        else:
            blocked_employees_count += 1
    
    # ===== OFFICIALS =====
    officials = Official.objects.select_related('user').all()
    clusters = Cluster.objects.all()
    landmarks = SLandmark.objects.all()[:100]
    
    # ===== TODAY'S WORKS =====
    todays_works = WorkSchedule.objects.filter(
        date=today,
        work_cycle_status='active'
    ).select_related('employee__user', 'cluster', 'landmark', 'official')
    
    today_assigned = todays_works.count()
    today_completed = todays_works.filter(status='COMPLETED').count()
    in_progress_count = todays_works.filter(status='IN_PROGRESS').count()
    not_started_count = todays_works.filter(status='ASSIGNED').count()
    
    # ===== RECENT COMPLETIONS (NOTIFICATIONS) =====
    # Fetch recent submissions to notify admin about employees who finished work
    recent_completions = WorkSubmission.objects.filter(
        work_schedule__date=today
    ).select_related('employee__user', 'work_schedule').order_by('-submitted_at')[:10]
    
    # ===== PENDING WORKS =====
    # Works from previous days that are NOT completed
    pending_works_qs = WorkSchedule.objects.filter(
        date__lt=today,
        work_cycle_status__in=['active', 'archived']
    ).exclude(
        status='COMPLETED'
    ).select_related('employee__user', 'cluster', 'landmark')
    
    pending_works = pending_works_qs.count()
    
    # Calculate days pending for each work
    pending_works_list = []
    for work in pending_works_qs[:50]:  # Limit to 50 for performance
        days_pending = (today - work.date).days
        pending_works_list.append({
            'id': work.id,
            'description': work.description or f"{work.task_type} - {work.landmark.name if work.landmark else 'Standby'}",
            'date': work.date,
            'days_pending': days_pending,
            'employee': work.employee,
            'pending_reason': 'Employee absent/on leave' if days_pending > 0 else 'Not completed'
        })
    
    # ===== DELAYED WORKS (>2 days pending) =====
    delayed_works = sum(1 for work in pending_works_list if work['days_pending'] > 2)
    
    # ===== COMPLETED WORKS =====
    completed_works = WorkSchedule.objects.filter(
        status='COMPLETED'
    ).select_related('employee__user', 'cluster', 'landmark').order_by('-date')[:100]
    
    # ===== TOTAL WORKS IN SYSTEM =====
    total_works_in_system = WorkSchedule.objects.filter(
        work_cycle_status__in=['active', 'archived']
    ).count()
    
    # ===== ALL ACTIVE WORKS (for table display) =====
    works = WorkSchedule.objects.select_related(
        'employee__user', 'cluster', 'landmark', 'official'
    ).filter(work_cycle_status='active').order_by('-date')[:100]
    
    # ===== COMPLETION PERCENTAGE =====
    if today_assigned > 0:
        completed_percent = round((today_completed / today_assigned) * 100)
    else:
        completed_percent = 0
    
    # ===== ALL WORKS (FOR TOTAL WORKS SECTION) =====
    # Fetch ALL works in the system regardless of status
    # Get a mix of all types of works by fetching more records
    all_works = WorkSchedule.objects.select_related(
        'employee__user', 'cluster', 'landmark', 'official'
    ).all().order_by('-id')[:1500]  # Large limit to capture all works (user has ~1331)
    
    # Calculate statistics for all works
    all_completed_count = WorkSchedule.objects.filter(status='COMPLETED').count()
    all_active_count = WorkSchedule.objects.filter(work_cycle_status='active').count()
    all_archived_count = WorkSchedule.objects.filter(work_cycle_status='archived').count()
    
    # Calculate available future works (Landmarks not currently active)
    total_landmarks_count = SLandmark.objects.count()
    active_landmarks_count = WorkSchedule.objects.filter(is_active=True).values('landmark').distinct().count()
    available_future_works = total_landmarks_count - active_landmarks_count
    
    # ===== CONTEXT =====
    context = {
        # Basic data
        'employees': employees,
        'officials': officials,
        'clusters': clusters,
        'landmarks': landmarks,
        'works': works,
        'today': today,
        
        # Dashboard statistics
        'total_employees': total_employees,
        'ready_employees_count': ready_employees_count,  # 👈 NEW
        'blocked_employees_count': blocked_employees_count,  # 👈 NEW
        'total_works_in_system': total_works_in_system,
        'today_assigned': today_assigned,
        'today_completed': today_completed,
        'pending_works': pending_works,
        'delayed_works': delayed_works,
        'completed_percent': completed_percent,
        'in_progress_count': in_progress_count,
        'not_started_count': not_started_count,
        
        # Today's works
        'todays_works': todays_works,
        
        # Pending/Delayed works
        'pending_works_list': pending_works_list,
        
        # Completed works
        'completed_works': completed_works,
        
        # Total Works Section (NEW)
        'all_works': all_works,
        'all_completed_count': all_completed_count,
        'all_active_count': all_active_count,
        'all_archived_count': all_archived_count,
        'all_archived_count': all_archived_count,
        'available_future_works': available_future_works,
        'recent_completions': recent_completions,
        'future_works': WorkSchedule.objects.filter(
            date__gt=today
        ).select_related('employee__user', 'cluster', 'landmark').order_by('date'),
    }
    
    return render(request, 'admin_professional.html', context)


@login_required
@require_POST
def admin_add_employee(request):
    """Add new employee"""
    if request.user.role != 'admin':
        messages.error(request, "Access denied.")
        return redirect('index')
    
    try:
        # Create user account
        username = request.POST.get('username')
        password = request.POST.get('password')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        email = request.POST.get('email', '')
        
        # Check if username already exists
        if CustomUser.objects.filter(username=username).exists():
            messages.error(request, f"Username '{username}' already exists!")
            return redirect('admin_management')
        
        user = CustomUser.objects.create_user(
            username=username,
            password=password,
            first_name=first_name,
            last_name=last_name,
            email=email,
            role='employee'
        )
        
        # Create employee profile
        phone = request.POST.get('phone', '')
        department = request.POST.get('department', '')
        address = request.POST.get('address', '')
        cluster_id = request.POST.get('cluster')
        official_id = request.POST.get('official')
        
        employee = Employee.objects.create(
            user=user,
            phone=phone,
            department=department,
            address=address
        )
        
        # Assign cluster if provided
        if cluster_id:
            employee.assigned_cluster_id = cluster_id
        
        # Assign official if provided
        if official_id:
            employee.official_id = official_id
        
        # Handle image upload
        if 'image' in request.FILES:
            employee.image = request.FILES['image']
        
        employee.save()
        
        messages.success(request, f"Employee '{user.get_full_name()}' created successfully!")
        
    except Exception as e:
        messages.error(request, f"Error creating employee: {str(e)}")
    
    return redirect('admin_management')


@login_required
@require_POST
def admin_add_work(request):
    """Add new work assignment"""
    if request.user.role != 'admin':
        messages.error(request, "Access denied.")
        return redirect('index')
    
    try:
        employee_id = request.POST.get('employee')
        official_id = request.POST.get('official')
        date_str = request.POST.get('date')
        cluster_id = request.POST.get('cluster')
        landmark_id = request.POST.get('landmark')
        task_type = request.POST.get('task_type', 'collection')
        priority = request.POST.get('priority', 'medium')
        status = request.POST.get('status', 'ASSIGNED')
        description = request.POST.get('description', 'Manual assignment')
        is_finalized = request.POST.get('is_finalized') == 'true'
        
        # Get objects
        employee = Employee.objects.get(id=employee_id)
        official = Official.objects.get(id=official_id)
        cluster = Cluster.objects.get(id=cluster_id)
        work_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        
        # Create work schedule
        work = WorkSchedule.objects.create(
            official=official,
            employee=employee,
            date=work_date,
            cluster=cluster,
            task_type=task_type,
            priority=priority,
            status=status,
            description=description,
            is_auto_generated=False,
            is_finalized=is_finalized,
            immutable=False,
            work_cycle_status='active'
        )
        
        # Assign landmark if provided
        if landmark_id:
            work.landmark_id = landmark_id
            work.save()
        
        messages.success(request, f"Work assignment created for {employee.user.get_full_name()}!")
        
    except Employee.DoesNotExist:
        messages.error(request, "Employee not found!")
    except Official.DoesNotExist:
        messages.error(request, "Official not found!")
    except Cluster.DoesNotExist:
        messages.error(request, "Cluster not found!")
    except Exception as e:
        messages.error(request, f"Error creating work assignment: {str(e)}")
    
    return redirect('admin_management')


@login_required
@require_POST
def admin_add_landmark(request):
    """Add new permanent work location (Landmark) for future assignments"""
    if request.user.role != 'admin':
        messages.error(request, "Access denied.")
        return redirect('index')
    
    try:
        name = request.POST.get('name')
        cluster_id = request.POST.get('cluster')
        latitude = request.POST.get('latitude')
        longitude = request.POST.get('longitude')
        category = request.POST.get('category', 'General Work')
        
        if not name or not cluster_id or not latitude or not longitude:
            messages.error(request, "Missing required fields: Name, Cluster, Latitude, and Longitude.")
            return redirect('admin_management')
            
        # Create the Landmark entry in SLandmark table
        # SLandmark gid is AutoField, so it handles itself
        SLandmark.objects.create(
            name=name,
            cluster_id=cluster_id,
            y=Decimal(latitude), # y is Northing/Latitude
            x=Decimal(longitude), # x is Easting/Longitude
            cat=category,
            lsgi='Palakkad Municipality',
            formstatus='active'
        )
        
        messages.success(request, f"New permanent work location '{name}' added successfully to the master list!")
        
    except Exception as e:
        messages.error(request, f"Error creating work location: {str(e)}")
        
    return redirect('admin_management')

@login_required
@require_POST
def admin_delete_employee(request, employee_id):
    """Delete employee"""
    if request.user.role != 'admin':
        messages.error(request, "Access denied.")
        return redirect('index')
    
    try:
        employee = Employee.objects.get(id=employee_id)
        user = employee.user
        name = user.get_full_name()
        
        # Delete employee (user will cascade delete)
        employee.delete()
        user.delete()
        
        messages.success(request, f"Employee '{name}' deleted successfully!")
        
    except Employee.DoesNotExist:
        messages.error(request, "Employee not found!")
    except Exception as e:
        messages.error(request, f"Error deleting employee: {str(e)}")
    
    return redirect('admin_management')


@login_required
@require_POST
def admin_delete_work(request, work_id):
    """Delete work assignment"""
    if request.user.role != 'admin':
        messages.error(request, "Access denied.")
        return redirect('index')
    
    try:
        work = WorkSchedule.objects.get(id=work_id)
        employee_name = work.employee.user.get_full_name()
        
        work.delete()
        
        messages.success(request, f"Work assignment for '{employee_name}' deleted successfully!")
        
    except WorkSchedule.DoesNotExist:
        messages.error(request, "Work assignment not found!")
    except Exception as e:
        messages.error(request, f"Error deleting work: {str(e)}")
    
    return redirect('admin_management')


@login_required
def admin_edit_employee(request, employee_id):
    """Edit employee page"""
    if request.user.role != 'admin':
        messages.error(request, "Access denied.")
        return redirect('index')
    
    employee = get_object_or_404(Employee, id=employee_id)
    
    if request.method == 'POST':
        try:
            # Update user info
            employee.user.first_name = request.POST.get('first_name')
            employee.user.last_name = request.POST.get('last_name')
            employee.user.email = request.POST.get('email', '')
            employee.user.save()
            
            # Update employee info
            employee.phone = request.POST.get('phone', '')
            employee.department = request.POST.get('department', '')
            employee.address = request.POST.get('address', '')
            
            cluster_id = request.POST.get('cluster')
            if cluster_id:
                employee.assigned_cluster_id = cluster_id
            
            official_id = request.POST.get('official')
            if official_id:
                employee.official_id = official_id
            
            if 'image' in request.FILES:
                employee.image = request.FILES['image']
            
            employee.save()
            
            messages.success(request, f"Employee '{employee.user.get_full_name()}' updated successfully!")
            return redirect('admin_management')
            
        except Exception as e:
            messages.error(request, f"Error updating employee: {str(e)}")
    
    # Get data for form
    clusters = Cluster.objects.all()
    officials = Official.objects.select_related('user').all()
    
    context = {
        'employee': employee,
        'clusters': clusters,
        'officials': officials,
    }
    
    return render(request, 'admin_edit_employee.html', context)


@login_required
def admin_edit_work(request, work_id):
    """Edit work assignment page"""
    if request.user.role != 'admin':
        messages.error(request, "Access denied.")
        return redirect('index')
    
    work = get_object_or_404(WorkSchedule, id=work_id)
    
    if request.method == 'POST':
        try:
            employee_id = request.POST.get('employee')
            official_id = request.POST.get('official')
            date_str = request.POST.get('date')
            cluster_id = request.POST.get('cluster')
            landmark_id = request.POST.get('landmark')
            
            work.employee_id = employee_id
            work.official_id = official_id
            work.date = datetime.strptime(date_str, '%Y-%m-%d').date()
            work.cluster_id = cluster_id
            work.task_type = request.POST.get('task_type', 'collection')
            work.priority = request.POST.get('priority', 'medium')
            work.status = request.POST.get('status', 'ASSIGNED')
            work.description = request.POST.get('description', '')
            work.is_finalized = request.POST.get('is_finalized') == 'true'
            
            if landmark_id:
                work.landmark_id = landmark_id
            else:
                work.landmark = None
            
            work.save()
            
            messages.success(request, "Work assignment updated successfully!")
            return redirect('admin_management')
            
        except Exception as e:
            messages.error(request, f"Error updating work: {str(e)}")
    
    # Get data for form
    employees = Employee.objects.select_related('user').all()
    officials = Official.objects.select_related('user').all()
    clusters = Cluster.objects.all()
    landmarks = SLandmark.objects.all()[:100]
    
    context = {
        'work': work,
        'employees': employees,
        'officials': officials,
        'clusters': clusters,
        'landmarks': landmarks,
    }
    
    return render(request, 'admin_edit_work.html', context)


@login_required
def admin_add_employee(request):
    """View to handle adding a new employee"""
    from .forms import EmployeeUserCreationForm, EmployeeProfileForm
    from django.contrib.auth.models import Group
    from django.contrib import messages

    if request.method == 'POST':
        user_form = EmployeeUserCreationForm(request.POST)
        profile_form = EmployeeProfileForm(request.POST, request.FILES)
        
        if user_form.is_valid() and profile_form.is_valid():
            # Save User first
            user = user_form.save(commit=False)
            user.role = 'employee'  # Enforce role
            user.save()
            
            # Add to Group
            group, created = Group.objects.get_or_create(name='EMPLOYEE')
            user.groups.add(group)
            
            # Save Profile linked to user
            profile = profile_form.save(commit=False)
            profile.user = user
            profile.save()
            
            messages.success(request, f"Employee {user.username} created successfully!")
            return redirect('admin_management')
    
    else:
        user_form = EmployeeUserCreationForm(initial={'role': 'employee'})
        profile_form = EmployeeProfileForm()
        
    context = {
        'user_form': user_form,
        'profile_form': profile_form
    }
    return render(request, 'admin_add_employee.html', context)


@login_required
def admin_add_employee_page(request):
    """Render the employee addition page"""
    from .forms import EmployeeUserCreationForm, EmployeeProfileForm
    
    if request.method == 'POST':
        # Handled by admin_add_employee view
        pass
    else:
        user_form = EmployeeUserCreationForm(initial={'role': 'employee'})
        profile_form = EmployeeProfileForm()
        
    context = {
        'user_form': user_form,
        'profile_form': profile_form
    }
    return render(request, 'admin_add_employee.html', context)

