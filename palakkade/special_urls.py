from django.urls import path
from . import views_special

urlpatterns = [
    path('assign-special/', views_special.assign_special_work, name='assign_special_work'),
    path('verifications/', views_special.special_work_verifications, name='special_work_verifications'),
    path('submit-special/<int:work_id>/', views_special.employee_submit_special_work, name='employee_submit_special_work'),
    path('verify-special-task-ajax/<int:submission_id>/', views_special.verify_special_submission, name='verify_special_task_ajax'),
    path('special-work-layer-data/', views_special.special_work_layer_data, name='special_work_layer_data'),
]
