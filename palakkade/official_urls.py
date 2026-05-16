from django.urls import path
from . import views, views_special
from palakkade.employeelayer_gis import employee_attendance_layer
from palakkade.views_history import employee_master_history


urlpatterns = [
    path('dashboard/',views.official_dashboard, name='official_dashboard'),
    path('assign-work/',views.assign_work_view, name='assign_work'),
    path('present-employees/',views.present_employees_view, name='present_employees'),
    path('employee/<int:employee_id>/attendance/',views.employee_attendance_detail_view,name='employee_attendance_detail'),
    path('work-history/',views.work_schedule_history,name='work_schedule_history'),
    path('verify-submissions/',views.verify_submissions,name='verify_submissions'),
    path('verify-task/<int:submission_id>/',views.verify_task,name='verify_task'),
    path('today-schedule/',views.today_schedule_view,name='today_schedule'),
    path('attendance-history/',views.attendance_history_page,name='attendance_history_page'),
    path('ajax/get-attendance/',views.get_attendance_ajax,name='get_attendance_ajax'),
    path('all-employees/',views.all_employees_view,name='all_employees'),
    path('hierarchy/', views.hierarchy_dashboard, name='hierarchy_dashboard'),
    path('health-inspector/', views.health_inspector_dashboard, name='health_inspector_dashboard'),
    path('handle-leave/', views.handle_leave_request, name='handle_leave_request'),
    path('manual-assign/', views.health_inspector_assign_work, name='health_inspector_assign_work'),
    path('special-assign/', views_special.assign_special_work, name='health_inspector_assign_special_work'),
    path('gis-map/',views.gis_map_view,name='gis_map'),
    path('gis-map/<int:officer_id>/', views.gis_map_view, name='gis_map_officer'),
    path('submit-grievance/',views.submit_grievance,name='submit_grievance'),
    path('grievances/',views.view_grievances,name='view_grievances'),
    path('grievances/resolve/<int:grievance_id>/',views.resolve_grievance,name='resolve_grievance'),
    path('generate-assignments/',views.generate_assignments_view,name='generate_assignments'),
    path("gis_preview/", views.gis_preview_view, name="gis_preview"),
    path("finalize-assignments/",views.finalize_assignments_view, name="finalize_assignments"),
    path('api/map/employees/',employee_attendance_layer,name='employee_attendance_layer'),
    path("attendance-map-data/",views.attendance_map_data,name="attendance_map_data"),
    path("work-layer-data/", views.work_layer_data, name="work_layer_data"),
    path("action-queue-data/", views.action_queue_data, name="action_queue_data"),
    path("reassign-work-ajax/", views.reassign_work_ajax, name="reassign_work_ajax"),
    path("verify-work-ajax/", views.verify_work_ajax, name="verify_work_ajax"),
    path("escalate-grievance-ajax/", views.escalate_grievance_ajax, name="escalate_grievance_ajax"),
    path('employee-history/', employee_master_history, name='employee_master_history'),
    path('api/employee/<int:employee_id>/popup/', views.employee_popup_data, name='employee_popup_data'),
    path('send-message-ajax/<int:employee_id>/', views.send_message_ajax, name='send_message_ajax'),
    path('chat/contacts/', views.get_officer_chat_contacts, name='get_officer_chat_contacts'),
    path('chat/history/<int:employee_id>/', views.get_official_chat_history_ajax, name='get_official_chat_history_ajax'),
]
