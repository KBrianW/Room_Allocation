from django.urls import path
from . import views

urlpatterns = [
    path('', views.login_view, name='login'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register_view, name='register'),

    path('dashboard/', views.dashboard, name='dashboard'),

    path('student/dashboard/', views.student_dashboard, name='student_dashboard'),
    path('student/rooms/', views.browse_rooms, name='browse_rooms'),
    path('student/apply/', views.apply_view, name='apply'),
    path('student/my-room/', views.my_room_view, name='my_room'),
    path('student/payment/', views.payment_view, name='payment'),
    path('student/notifications/', views.notifications_view, name='notifications'),
    path('student/profile/', views.profile_update_view, name='profile_update'),

    path('manager/dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('manager/rooms/', views.manage_rooms, name='manage_rooms'),
    path('manager/rooms/edit/<int:room_id>/', views.edit_room, name='edit_room'),
    path('manager/rooms/delete/<int:room_id>/', views.delete_room, name='delete_room'),
    path('manager/applications/', views.manage_applications, name='manage_applications'),
    path('manager/applications/<int:app_id>/<str:action>/', views.review_application, name='review_application'),
    path('manager/payments/', views.manage_payments, name='manage_payments'),
    path('manager/payments/<int:fee_id>/<str:action>/', views.verify_payment, name='verify_payment'),
    path('manager/allocations/', views.manage_allocations, name='manage_allocations'),
    path('manager/allocations/assign/', views.allocate_room, name='allocate_room'),
    path('manager/allocations/remove/<int:alloc_id>/', views.remove_allocation, name='remove_allocation'),
    path('manager/reports/', views.reports_view, name='reports'),
]