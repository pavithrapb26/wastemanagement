from django.urls import path,include
from . import views

urlpatterns = [
    path('',views.index,name='index'),
    path('login/',views.login_view,name='login'),
    path('admin_dashboard/',views.admin_dashboard_view,name='admin_dashboard'),
    path('admin_page/',views.admin_page_view,name='admin_page'),
    path('admin-management/', views.admin_management_view, name='admin_management'),
    path('admin-add-employee/', views.admin_add_employee, name='admin_add_employee'),
    path('admin-add-work/', views.admin_add_work, name='admin_add_work'),
    path('admin-add-landmark/', views.admin_add_landmark, name='admin_add_landmark'),
    path('admin-delete-employee/<int:employee_id>/', views.admin_delete_employee, name='admin_delete_employee'),
    path('admin-delete-work/<int:work_id>/', views.admin_delete_work, name='admin_delete_work'),
    path('admin-edit-employee/<int:employee_id>/', views.admin_edit_employee, name='admin_edit_employee'),
    path('admin-edit-work/<int:work_id>/', views.admin_edit_work, name='admin_edit_work'),
    path('create_new_user/',views.create_new_user_view,name='create_new_user'),
    path('create_employee/',views.create_employee_view,name='create_employee'),
    path('create_official/', views.create_official_view,name='create_official'),
    path('employee/',include('palakkade.employee_urls')),
    path('official/',include('palakkade.official_urls')),
    path('ajax/load-areas/',views.load_areas,name='load_areas'),
    path('get_schedule_ajax/',views.get_schedule_ajax,name='get_schedule_ajax'),
    path("submit-grievance/",views.submit_grievance,name="submit_grievance"),
    path('api/live-intelligence/', views.live_intelligence_api, name='live_intelligence_api'),
]