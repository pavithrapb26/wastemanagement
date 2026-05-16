from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.html import format_html
from .models import (
    Cluster, CustomUser, Attendance, Employee, Official, 
    Location, Ward, Grievance, WorkSchedule, SLandmark,
    EmployeeMessage, TaskHistory, Service, WorkSubmission
)
from .models_leave import LeaveRequest

class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ('Custom Fields', {'fields': ('role',)}),
    )

class EmployeeAdmin(admin.ModelAdmin):
    list_display = ('user', 'department', 'phone', 'official')
    search_fields = ('user__username', 'department')

class OfficialAdmin(admin.ModelAdmin):
    list_display = ('user', 'designation', 'phone')
    search_fields = ('user__username', 'designation')

class AttendanceAdmin(admin.ModelAdmin):
    list_display = ('employee', 'work_schedule', 'timestamp', 'latitude', 'longitude')
    list_filter = ('timestamp', 'date')
    search_fields = ('employee__user__username',)

class LocationAdmin(admin.ModelAdmin):
    list_display = ('wardno', 'name')
    search_fields = ('name',)

class WardAdmin(admin.ModelAdmin):
    list_display = ('wardno', 'wardname')
    search_fields = ('wardname',)

class GrievanceAdmin(admin.ModelAdmin):
    list_display = (
        'full_name', 'phone', 'category', 'submitted_at', 'is_resolved'
    )
    search_fields = ('full_name', 'phone', 'category', 'description')
    list_filter = ('category', 'submitted_at', 'is_resolved')
    ordering = ('-submitted_at',)
    
class ClusterAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "lsgi", "wardname")
    search_fields = ("name", "wardname")

class WorkScheduleAdmin(admin.ModelAdmin):
    list_display = ("id", "date", "employee", "landmark", "status", "is_active")
    list_filter = ("date", "status", "is_active")
    search_fields = ("employee__user__username", "landmark__name")

class SLandmarkAdmin(admin.ModelAdmin):
    list_display = ("gid", "name", "cluster", "cat", "formstatus")
    list_filter = ("cat", "formstatus")
    search_fields = ("name", "gid")

class EmployeeMessageAdmin(admin.ModelAdmin):
    list_display = ("employee", "sender", "sent_at", "is_read")
    list_filter = ("sent_at", "is_read")
    search_fields = ("employee__user__username", "message")

class TaskHistoryAdmin(admin.ModelAdmin):
    list_display = ("task", "status", "updated_by", "updated_at")
    list_filter = ("updated_at", "status")

class ServiceAdmin(admin.ModelAdmin):
    list_display = ("name", "active")
    list_filter = ("active",)

class WorkSubmissionAdmin(admin.ModelAdmin):
    list_display = ("employee", "work_schedule", "status", "submitted_at")
    list_filter = ("status", "submitted_at")
    search_fields = ("employee__user__username",)

class LeaveRequestAdmin(admin.ModelAdmin):
    list_display = ("employee", "leave_type", "start_date", "end_date", "status")
    list_filter = ("status", "leave_type")
    search_fields = ("employee__user__username",)



admin.site.register(CustomUser, CustomUserAdmin)
admin.site.register(Employee, EmployeeAdmin)
admin.site.register(Official, OfficialAdmin)
admin.site.register(Attendance, AttendanceAdmin)
admin.site.register(Location, LocationAdmin)
admin.site.register(Ward, WardAdmin)
admin.site.register(Grievance, GrievanceAdmin)
admin.site.register(Cluster, ClusterAdmin)
admin.site.register(WorkSchedule, WorkScheduleAdmin)
admin.site.register(SLandmark, SLandmarkAdmin)
admin.site.register(EmployeeMessage, EmployeeMessageAdmin)
admin.site.register(TaskHistory, TaskHistoryAdmin)
admin.site.register(Service, ServiceAdmin)
admin.site.register(WorkSubmission, WorkSubmissionAdmin)
admin.site.register(LeaveRequest, LeaveRequestAdmin)



