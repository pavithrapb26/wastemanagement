from django.urls import path
from . import views

urlpatterns = [
    path('dashboard/',views.employee_dashboard,name='employee_dashboard'),
    path('mark_attendance/',views.mark_attendance,name='mark_attendance'),
    path('submit-task/<int:task_id>/',views.submit_task_completion,name='submit_task_completion'),
    path('send-message/<int:employee_id>/',views.send_message_to_employee, name='send_message_to_employee'),
    path('messages/',views.employee_messages,name='employee_messages'),
    path('chat/history/', views.get_employee_chat_history, name='get_employee_chat_history'),
    path('chat/send/', views.send_employee_chat_ajax, name='send_employee_chat_ajax'),
    path("submit-work/<int:work_id>/",views.submit_work,name="submit_work"),
    path("start-work/<int:work_id>/",views.start_work,name="start_work"),
    path("submit-leave-request/",views.submit_leave_request,name="submit_leave_request"),
]
