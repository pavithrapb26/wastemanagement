from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.http import JsonResponse
from .models import Employee, Official, SLandmark, Cluster
from .models_special import SpecialWork, SpecialWorkSubmission
from decimal import Decimal

@login_required
def special_work_verifications(request):
    """List pending special work submissions for the officer"""
    user = request.user
    
    # Filter for works that are in 'SUBMITTED' state
    qs = SpecialWorkSubmission.objects.filter(special_work__status='SUBMITTED')
    
    # If not a high-level officer, only show works assigned specifically to you
    if user.official.designation not in ['Health Inspector', 'Chief Officer']:
        qs = qs.filter(special_work__official__user=user)
        
    submissions = qs.select_related('employee__user', 'special_work')
    
    # Debug info for console
    print(f"DEBUG: Showing {qs.count()} special submissions for {user.username}")
    
    return render(request, 'special_work_verification_list.html', {'submissions': submissions})

@login_required
def assign_special_work(request):
    """HI or Chief Officer assigns special work to multiple employees"""
    from datetime import datetime
    if request.user.official.designation not in ['Health Inspector', 'Chief Officer']:
        messages.error(request, "Permission denied.")
        return redirect('health_inspector_dashboard')
        
    if request.method == 'POST':
        employee_ids = request.POST.getlist('employee_ids')
        official_id = request.POST.get('official_id')
        date_str = request.POST.get('date')
        area_text = request.POST.get('area_text')
        service_id = request.POST.get('service_id')
        priority = request.POST.get('priority', 'medium')
        description_base = request.POST.get('description', '')
        ward_id = request.POST.get('ward_id')
        
        monitoring_officer = get_object_or_404(Official, id=official_id)
        
        # Determine Task Type from Service
        from .models import Service, Ward
        task_type = "Special Duty"
        if service_id:
            try:
                service = Service.objects.get(id=service_id)
                task_type = service.name
            except: pass
            
        ward_info = ""
        if ward_id:
            try:
                ward = Ward.objects.get(gid=ward_id)
                ward_info = f" (Ward {ward.wardno})"
            except: pass
            
        full_description = f"{task_type} at {area_text}{ward_info}. {description_base}"
        
        count = 0
        for emp_id in employee_ids:
            try:
                emp = Employee.objects.get(id=emp_id)
                SpecialWork.objects.create(
                    official=monitoring_officer,
                    employee=emp,
                    description=full_description,
                    date=date_str,
                    task_type=task_type,
                    priority=priority,
                    status='ASSIGNED'
                )
                count += 1
            except: pass
            
        messages.success(request, f"Assigned special work to {count} employees.")
        return redirect('health_inspector_dashboard')

    return redirect('health_inspector_dashboard')

@login_required
def employee_submit_special_work(request, work_id):
    """Employee submits special work"""
    work = get_object_or_404(SpecialWork, id=work_id, employee__user=request.user)
    
    if request.method == 'POST':
        before_img = request.FILES.get('before_image')
        after_img = request.FILES.get('after_image')
        lat = request.POST.get('latitude')
        lng = request.POST.get('longitude')
        desc = request.POST.get('description', '')
        
        if not before_img or not after_img or not lat or not lng:
            messages.error(request, "All fields are required.")
            return render(request, 'special_work_submit.html', {'work': work})
            
        submission, created = SpecialWorkSubmission.objects.get_or_create(
            special_work=work,
            employee=work.employee,
            defaults={
                'before_image': before_img,
                'after_image': after_img,
                'latitude': Decimal(lat),
                'longitude': Decimal(lng),
                'description': desc
            }
        )
        
        if not created:
            submission.before_image = before_img
            submission.after_image = after_img
            submission.latitude = Decimal(lat)
            submission.longitude = Decimal(lng)
            submission.description = desc
            submission.save()
            
        work.status = 'SUBMITTED'
        work.save()
        
        # Verify status
        print(f"DEBUG: Work ID {work.id} status updated to {work.status}")
        
        messages.success(request, "Special work submitted for verification.")
        return redirect('employee_dashboard')

    return render(request, 'special_work_submit.html', {'work': work})

@login_required
def verify_special_submission(request, submission_id):
    """Officer verifies special work"""
    submission = get_object_or_404(SpecialWorkSubmission, id=submission_id)
    work = submission.special_work
    
    # Check if this officer is the assigned monitoring officer
    if work.official.user != request.user and request.user.official.designation not in ['Health Inspector', 'Chief Officer']:
        return JsonResponse({'status': 'error', 'message': 'Not authorized'})
        
    if request.method == 'POST':
        action = request.POST.get('action')
        remarks = request.POST.get('remarks', '')
        
        if action == 'verify':
            submission.verified_by = request.user.official
            submission.verified_at = timezone.now()
            submission.remarks = remarks
            submission.save()
            
            work.status = 'VERIFIED'
            work.save()
            return JsonResponse({'status': 'success', 'message': 'Verified'})
            
        elif action == 'reject':
            submission.remarks = remarks
            submission.save()
            
            work.status = 'REJECTED'
            work.save()
            return JsonResponse({'status': 'success', 'message': 'Rejected'})
            
    return JsonResponse({'status': 'error', 'message': 'Invalid request'})

def special_work_layer_data(request):
    """API for special work markers on map"""
    officer_id = request.GET.get('officer_id')
    today = timezone.now().date()
    
    qs = SpecialWork.objects.exclude(status='VERIFIED').select_related('employee__user', 'landmark', 'cluster')
    
    if officer_id:
        qs = qs.filter(official_id=officer_id)
        
    features = []
    for work in qs:
        # If it has a landmark, use its location. 
        # For now, let's assume we use the landmark's center if available, or employee's last location?
        # Requirement 8: "Show both routine and special work simultaneously."
        
        lat, lng = None, None
        if work.landmark and hasattr(work.landmark, 'y') and work.landmark.y:
            lat, lng = float(work.landmark.y), float(work.landmark.x)
        
        if lat and lng:
            features.append({
                'id': work.id,
                'type': 'special',
                'task_type': work.task_type,
                'employee': work.employee.user.get_full_name(),
                'status': work.status,
                'priority': work.priority,
                'lat': lat,
                'lng': lng,
                'description': work.description
            })
            
    return JsonResponse({'status': 'success', 'data': features})
