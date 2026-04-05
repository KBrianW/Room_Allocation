from django.contrib import admin
from .models import StudentProfile, Room, Application, Allocation, FeeRecord, Notification


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ['registration_number', 'user', 'gender', 'course', 'phone']
    search_fields = ['registration_number', 'user__first_name', 'user__last_name']


@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ['room_number', 'hostel', 'room_type', 'gender', 'capacity', 'current_occupancy', 'status']
    list_filter = ['gender', 'hostel', 'room_type']


@admin.register(FeeRecord)
class FeeRecordAdmin(admin.ModelAdmin):
    list_display = ['student', 'deposit_status', 'deposit_reference', 'deposit_submitted_at']
    list_filter = ['deposit_status']


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ['student', 'preferred_room', 'status', 'submitted_at']
    list_filter = ['status']


@admin.register(Allocation)
class AllocationAdmin(admin.ModelAdmin):
    list_display = ['student', 'room', 'allocated_at', 'is_active', 'auto_allocated']
    list_filter = ['is_active', 'auto_allocated']


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['student', 'title', 'type', 'is_read', 'created_at']
    list_filter = ['type', 'is_read']