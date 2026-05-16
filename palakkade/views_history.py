from django.shortcuts import render
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Q
from palakkade.models import Employee, Attendance, WorkSchedule, WorkSubmission, Ward
from palakkade.models_leave import LeaveRequest
from django.utils.dateparse import parse_date


def is_official(user):
    return user.is_authenticated and user.role == 'official'


@login_required
@user_passes_test(is_official)
def employee_master_history(request):
    """
    Master History page with tab-specific filtering
    """
    
    # Base querysets
    employees = Employee.objects.select_related('user', 'official').all()
    attendances = Attendance.objects.select_related('employee__user').all()
    work_schedules = WorkSchedule.objects.select_related('employee__user', 'landmark').all()
    leave_requests = LeaveRequest.objects.select_related('employee__user').all()
    work_submissions = WorkSubmission.objects.select_related('work_schedule__employee__user').all()
    
    # ===== EMPLOYEE FILTERS =====
    emp_name = request.GET.get('emp_name', '').strip()
    department = request.GET.get('department', '')
    official = request.GET.get('official', '')
    
    if emp_name:
        # Split the search term to handle "First Last" searches
        name_parts = emp_name.split()
        
        if len(name_parts) >= 2:
            # Search for "First Last" combination
            employees = employees.filter(
                Q(user__first_name__icontains=name_parts[0], user__last_name__icontains=name_parts[1]) |
                Q(user__first_name__icontains=name_parts[1], user__last_name__icontains=name_parts[0]) |
                Q(user__username__icontains=emp_name)
            )
        else:
            # Single word search - check all fields
            employees = employees.filter(
                Q(user__username__icontains=emp_name) | 
                Q(user__first_name__icontains=emp_name) | 
                Q(user__last_name__icontains=emp_name)
            )
    
    if department:
        employees = employees.filter(department__icontains=department)
    
    if official:
        employees = employees.filter(official__id=official)
    
    # ===== ATTENDANCE FILTERS =====
    att_emp_name = request.GET.get('att_emp_name', '')
    att_date_from = request.GET.get('att_date_from', '')
    att_date_to = request.GET.get('att_date_to', '')
    att_status = request.GET.get('att_status', '')
    
    if att_emp_name:
        att_emp_name = att_emp_name.strip()
        name_parts = att_emp_name.split()
        if len(name_parts) >= 2:
            attendances = attendances.filter(
                Q(employee__user__first_name__icontains=name_parts[0], employee__user__last_name__icontains=name_parts[1]) |
                Q(employee__user__first_name__icontains=name_parts[1], employee__user__last_name__icontains=name_parts[0]) |
                Q(employee__user__username__icontains=att_emp_name)
            )
        else:
            attendances = attendances.filter(
                Q(employee__user__username__icontains=att_emp_name) |
                Q(employee__user__first_name__icontains=att_emp_name) |
                Q(employee__user__last_name__icontains=att_emp_name)
            )
    
    if att_date_from:
        date_obj = parse_date(att_date_from)
        if date_obj:
            attendances = attendances.filter(date__gte=date_obj)
    
    if att_date_to:
        date_obj = parse_date(att_date_to)
        if date_obj:
            attendances = attendances.filter(date__lte=date_obj)
    
    if att_status:
        attendances = attendances.filter(status=att_status)
    
    # ===== WORK HISTORY FILTERS =====
    work_emp_name = request.GET.get('work_emp_name', '')
    work_date_from = request.GET.get('work_date_from', '')
    work_date_to = request.GET.get('work_date_to', '')
    work_status = request.GET.get('work_status', '')
    
    if work_emp_name:
        work_emp_name = work_emp_name.strip()
        name_parts = work_emp_name.split()
        if len(name_parts) >= 2:
            work_schedules = work_schedules.filter(
                Q(employee__user__first_name__icontains=name_parts[0], employee__user__last_name__icontains=name_parts[1]) |
                Q(employee__user__first_name__icontains=name_parts[1], employee__user__last_name__icontains=name_parts[0]) |
                Q(employee__user__username__icontains=work_emp_name)
            )
        else:
            work_schedules = work_schedules.filter(
                Q(employee__user__username__icontains=work_emp_name) |
                Q(employee__user__first_name__icontains=work_emp_name) |
                Q(employee__user__last_name__icontains=work_emp_name)
            )
    
    if work_date_from:
        date_obj = parse_date(work_date_from)
        if date_obj:
            work_schedules = work_schedules.filter(date__gte=date_obj)
    
    if work_date_to:
        date_obj = parse_date(work_date_to)
        if date_obj:
            work_schedules = work_schedules.filter(date__lte=date_obj)
    
    if work_status:
        work_schedules = work_schedules.filter(status=work_status)
    
    # ===== LEAVE HISTORY FILTERS =====
    leave_emp_name = request.GET.get('leave_emp_name', '')
    leave_type = request.GET.get('leave_type', '')
    leave_date_from = request.GET.get('leave_date_from', '')
    leave_date_to = request.GET.get('leave_date_to', '')
    
    if leave_emp_name:
        leave_emp_name = leave_emp_name.strip()
        name_parts = leave_emp_name.split()
        if len(name_parts) >= 2:
            leave_requests = leave_requests.filter(
                Q(employee__user__first_name__icontains=name_parts[0], employee__user__last_name__icontains=name_parts[1]) |
                Q(employee__user__first_name__icontains=name_parts[1], employee__user__last_name__icontains=name_parts[0]) |
                Q(employee__user__username__icontains=leave_emp_name)
            )
        else:
            leave_requests = leave_requests.filter(
                Q(employee__user__username__icontains=leave_emp_name) |
                Q(employee__user__first_name__icontains=leave_emp_name) |
                Q(employee__user__last_name__icontains=leave_emp_name)
            )
    
    if leave_type:
        leave_requests = leave_requests.filter(leave_type__icontains=leave_type)
    
    if leave_date_from:
        date_obj = parse_date(leave_date_from)
        if date_obj:
            leave_requests = leave_requests.filter(start_date__gte=date_obj)
    
    if leave_date_to:
        date_obj = parse_date(leave_date_to)
        if date_obj:
            leave_requests = leave_requests.filter(end_date__lte=date_obj)
    
    # ===== LATE WORKS FILTERS =====
    late_emp_name = request.GET.get('late_emp_name', '')
    late_date_from = request.GET.get('late_date_from', '')
    late_date_to = request.GET.get('late_date_to', '')
    
    # Get late works (completed but not on time)
    late_works = work_schedules.filter(status='COMPLETED').exclude(completion_status='on_time')
    
    if late_emp_name:
        late_emp_name = late_emp_name.strip()
        name_parts = late_emp_name.split()
        if len(name_parts) >= 2:
            late_works = late_works.filter(
                Q(employee__user__first_name__icontains=name_parts[0], employee__user__last_name__icontains=name_parts[1]) |
                Q(employee__user__first_name__icontains=name_parts[1], employee__user__last_name__icontains=name_parts[0]) |
                Q(employee__user__username__icontains=late_emp_name)
            )
        else:
            late_works = late_works.filter(
                Q(employee__user__username__icontains=late_emp_name) |
                Q(employee__user__first_name__icontains=late_emp_name) |
                Q(employee__user__last_name__icontains=late_emp_name)
            )
    
    if late_date_from:
        date_obj = parse_date(late_date_from)
        if date_obj:
            late_works = late_works.filter(date__gte=date_obj)
    
    if late_date_to:
        date_obj = parse_date(late_date_to)
        if date_obj:
            late_works = late_works.filter(date__lte=date_obj)
    
    # ===== SUBMISSION FILTERS =====
    sub_emp_name = request.GET.get('sub_emp_name', '')
    sub_verification = request.GET.get('sub_verification', '')
    sub_date_from = request.GET.get('sub_date_from', '')
    sub_date_to = request.GET.get('sub_date_to', '')
    
    if sub_emp_name:
        sub_emp_name = sub_emp_name.strip()
        name_parts = sub_emp_name.split()
        if len(name_parts) >= 2:
            work_submissions = work_submissions.filter(
                Q(work_schedule__employee__user__first_name__icontains=name_parts[0], work_schedule__employee__user__last_name__icontains=name_parts[1]) |
                Q(work_schedule__employee__user__first_name__icontains=name_parts[1], work_schedule__employee__user__last_name__icontains=name_parts[0]) |
                Q(work_schedule__employee__user__username__icontains=sub_emp_name)
            )
        else:
            work_submissions = work_submissions.filter(
                Q(work_schedule__employee__user__username__icontains=sub_emp_name) |
                Q(work_schedule__employee__user__first_name__icontains=sub_emp_name) |
                Q(work_schedule__employee__user__last_name__icontains=sub_emp_name)
            )
    
    if sub_verification:
        work_submissions = work_submissions.filter(status=sub_verification)
    
    if sub_date_from:
        date_obj = parse_date(sub_date_from)
        if date_obj:
            work_submissions = work_submissions.filter(submitted_at__gte=date_obj)
    
    if sub_date_to:
        date_obj = parse_date(sub_date_to)
        if date_obj:
            work_submissions = work_submissions.filter(submitted_at__lte=date_obj)
    
    # Get statistics
    total_employees = Employee.objects.count()
    total_attendances = Attendance.objects.count()
    total_works = WorkSchedule.objects.count()
    total_leaves = LeaveRequest.objects.count()
    
    # Get wards for potential future use
    wards = Ward.objects.all()
    
    # Get all officials for the dropdown
    from palakkade.models import Official
    from palakkade.models import CustomUser
    officials = CustomUser.objects.filter(role='official').select_related('official')
    
    context = {
        'employees': employees.order_by('-id')[:200],
        'attendances': attendances.order_by('-date', '-check_in')[:200],
        'work_schedules': work_schedules.order_by('-date')[:200],
        'leave_requests': leave_requests.order_by('-start_date')[:200],
        'work_submissions': work_submissions.order_by('-submitted_at')[:200],
        'late_works': late_works[:200],
        'wards': wards,
        'officials': officials,
        'total_employees': total_employees,
        'total_attendances': total_attendances,
        'total_works': total_works,
        'total_leaves': total_leaves,
        'total_late_works': WorkSchedule.objects.filter(status='COMPLETED').exclude(completion_status='on_time').count(),
    }
    
    return render(request, 'employee_master_history.html', context)
