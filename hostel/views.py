from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.forms import AuthenticationForm
from django.contrib import messages
from django.utils import timezone
from django.db.models import Count, Q

from .models import Room, Application, Allocation, StudentProfile, FeeRecord, Notification
from .forms import (
    StudentRegistrationForm, ApplicationForm, RoomForm,
    PaymentSubmissionForm, PaymentVerificationForm, ProfileUpdateForm
)
from .utils import auto_allocate


# ── Helpers ───────────────────────────────────────────────────────────────────

def is_manager(user):
    return user.is_staff

def get_profile(user):
    try:
        return user.profile
    except StudentProfile.DoesNotExist:
        return None


# ── Auth ──────────────────────────────────────────────────────────────────────

def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        form = StudentRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Account created successfully. Welcome!')
            return redirect('dashboard')
    else:
        form = StudentRegistrationForm()
    return render(request, 'registration/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
            return redirect('dashboard')
    else:
        form = AuthenticationForm()
    return render(request, 'registration/login.html', {'form': form})


def logout_view(request):
    logout(request)
    return redirect('login')


# ── Dashboard router ──────────────────────────────────────────────────────────

@login_required
def dashboard(request):
    if request.user.is_staff:
        return redirect('admin_dashboard')
    return redirect('student_dashboard')


# ── Student views ─────────────────────────────────────────────────────────────

@login_required
def student_dashboard(request):
    profile = get_profile(request.user)
    if not profile:
        return redirect('login')

    allocation = Allocation.objects.filter(student=profile, is_active=True).select_related('room').first()
    application = Application.objects.filter(student=profile).order_by('-submitted_at').first()
    fee_record, _ = FeeRecord.objects.get_or_create(student=profile)
    

    return render(request, 'hostel/student_dashboard.html', {
        'profile': profile,
        'allocation': allocation,
        'application': application,
        'fee_record': fee_record,
    })


@login_required
def browse_rooms(request):
    profile = get_profile(request.user)
    rooms = Room.objects.filter(gender=profile.gender, is_active=True)
    return render(request, 'hostel/browse_rooms.html', {'rooms': rooms, 'profile': profile})


@login_required
def apply_view(request):
    profile = get_profile(request.user)
    fee_record, _ = FeeRecord.objects.get_or_create(student=profile)

    if Allocation.objects.filter(student=profile, is_active=True).exists():
        messages.info(request, 'You already have an active room allocation.')
        return redirect('student_dashboard')

    if Application.objects.filter(student=profile, status='pending').exists():
        messages.info(request, 'You already have a pending application.')
        return redirect('student_dashboard')

    if request.method == 'POST':
        form = ApplicationForm(profile.gender, request.POST)
        if form.is_valid():
            application = form.save(commit=False)
            application.student = profile
            application.save()
            messages.success(request, f'Application submitted. Reference: APP-{application.id:04d}')
            return redirect('student_dashboard')
    else:
        form = ApplicationForm(profile.gender)

    return render(request, 'hostel/apply.html', {
        'form': form,
        'profile': profile,
        'fee_record': fee_record,
    })


@login_required
def my_room_view(request):
    profile = get_profile(request.user)
    allocation = Allocation.objects.filter(
        student=profile, is_active=True
    ).select_related('room').first()
    roommates = allocation.roommates.select_related('student') if allocation else []
    return render(request, 'hostel/my_room.html', {
        'allocation': allocation,
        'roommates': roommates,
        'profile': profile,
    })


@login_required
def payment_view(request):
    """Student submits their deposit payment reference."""
    profile = get_profile(request.user)
    fee_record, _ = FeeRecord.objects.get_or_create(student=profile)

    if fee_record.deposit_status == 'verified':
        messages.info(request, 'Your deposit has already been verified.')
        return redirect('student_dashboard')

    if fee_record.deposit_status == 'submitted':
        messages.info(request, 'Your payment is awaiting verification. Please wait.')
        return redirect('student_dashboard')

    if request.method == 'POST':
        form = PaymentSubmissionForm(request.POST, instance=fee_record)
        if form.is_valid():
            record = form.save(commit=False)
            record.deposit_status = 'submitted'
            record.deposit_submitted_at = timezone.now()
            record.save()
            Notification.objects.create(
                student=profile,
                type='payment',
                title='Payment reference submitted',
                message=f'Your payment reference {record.deposit_reference} has been submitted and is awaiting verification by the hostel manager.'
            )
            messages.success(request, 'Payment reference submitted. You will be notified once verified.')
            return redirect('student_dashboard')
    else:
        form = PaymentSubmissionForm(instance=fee_record)

    return render(request, 'hostel/payment.html', {
        'form': form,
        'fee_record': fee_record,
        'profile': profile,
    })


@login_required
def notifications_view(request):
    """Student views all their notifications."""
    profile = get_profile(request.user)
    notifications = Notification.objects.filter(student=profile)
    notifications.filter(is_read=False).update(is_read=True)
    return render(request, 'hostel/notifications.html', {
        'notifications': notifications,
        'profile': profile,
    })


@login_required
def profile_update_view(request):
    profile = get_profile(request.user)
    if request.method == 'POST':
        form = ProfileUpdateForm(request.POST, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated successfully.')
            return redirect('student_dashboard')
    else:
        form = ProfileUpdateForm(instance=profile)
    return render(request, 'hostel/profile_update.html', {'form': form, 'profile': profile})


# ── Manager views ─────────────────────────────────────────────────────────────

@login_required
@user_passes_test(is_manager)
def admin_dashboard(request):
    rooms = Room.objects.filter(is_active=True)
    total_rooms = rooms.count()
    full_rooms = sum(1 for r in rooms if r.status == 'full')
    available_rooms = sum(1 for r in rooms if r.status == 'available')
    pending_apps = Application.objects.filter(status='pending').count()
    pending_payments = FeeRecord.objects.filter(deposit_status='submitted').count()
    recent_allocations = Allocation.objects.filter(is_active=True).order_by('-allocated_at')[:5]

    return render(request, 'hostel/admin_dashboard.html', {
        'total_rooms': total_rooms,
        'full_rooms': full_rooms,
        'available_rooms': available_rooms,
        'pending_apps': pending_apps,
        'pending_payments': pending_payments,
        'recent_allocations': recent_allocations,
        'rooms': rooms,
    })


@login_required
@user_passes_test(is_manager)
def manage_rooms(request):
    if request.method == 'POST':
        form = RoomForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Room added successfully.')
            return redirect('manage_rooms')
    else:
        form = RoomForm()
    rooms = Room.objects.filter(is_active=True).order_by('hostel', 'room_number')
    return render(request, 'hostel/manage_rooms.html', {'form': form, 'rooms': rooms})


@login_required
@user_passes_test(is_manager)
def edit_room(request, room_id):
    room = get_object_or_404(Room, id=room_id)
    if request.method == 'POST':
        form = RoomForm(request.POST, instance=room)
        if form.is_valid():
            form.save()
            messages.success(request, f'Room {room.room_number} updated.')
            return redirect('manage_rooms')
    else:
        form = RoomForm(instance=room)
    return render(request, 'hostel/edit_room.html', {'form': form, 'room': room})


@login_required
@user_passes_test(is_manager)
def delete_room(request, room_id):
    room = get_object_or_404(Room, id=room_id)
    room.is_active = False
    room.save()
    messages.success(request, f'Room {room.room_number} removed.')
    return redirect('manage_rooms')


@login_required
@user_passes_test(is_manager)
def manage_applications(request):
    applications = Application.objects.select_related(
        'student__user', 'preferred_room'
    ).order_by('-submitted_at')
    return render(request, 'hostel/manage_applications.html', {'applications': applications})


@login_required
@user_passes_test(is_manager)
def review_application(request, app_id, action):
    application = get_object_or_404(Application, id=app_id)
    if action == 'approve':
        application.status = 'approved'
        messages.success(request, f'Application by {application.student} approved.')
        Notification.objects.create(
            student=application.student,
            type='application',
            title='Application approved',
            message='Your hostel application has been approved. Please submit your deposit payment to proceed.'
        )
    elif action == 'reject':
        application.status = 'rejected'
        messages.warning(request, f'Application by {application.student} rejected.')
        Notification.objects.create(
            student=application.student,
            type='application',
            title='Application rejected',
            message='Your hostel application has been reviewed and was not approved this semester. Please contact the hostel office for more information.'
        )
    application.reviewed_at = timezone.now()
    application.reviewed_by = request.user
    application.save()
    return redirect('manage_applications')


@login_required
@user_passes_test(is_manager)
def manage_payments(request):
    """Manager reviews all student payment submissions."""
    payments = FeeRecord.objects.select_related(
        'student__user'
    ).order_by('-deposit_submitted_at')
    return render(request, 'hostel/manage_payments.html', {'payments': payments})


@login_required
@user_passes_test(is_manager)
def verify_payment(request, fee_id, action):
    """
    Manager verifies or rejects a payment.
    On verification, auto_allocate is triggered immediately.
    """
    fee_record = get_object_or_404(FeeRecord, id=fee_id)
    student = fee_record.student

    if action == 'verify':
        fee_record.deposit_status = 'verified'
        fee_record.deposit_paid = True
        fee_record.deposit_verified_at = timezone.now()
        fee_record.verified_by = request.user
        fee_record.save()

        # Get preferred room from student's latest approved application
        preferred_room = None
        latest_app = Application.objects.filter(
            student=student, status='approved'
        ).order_by('-submitted_at').first()
        if latest_app:
            preferred_room = latest_app.preferred_room

        # Trigger automatic allocation
        allocation, result = auto_allocate(student, preferred_room)

        if result == 'success':
            messages.success(
                request,
                f'Payment verified for {student}. Room {allocation.room.hostel} {allocation.room.room_number} allocated automatically.'
            )
        elif result == 'no_rooms':
            messages.warning(
                request,
                f'Payment verified for {student} but no rooms available. Student placed on waitlist.'
            )
        elif result == 'already_allocated':
            messages.info(request, f'Payment verified for {student}. Student already has an active allocation.')

    elif action == 'reject':
        fee_record.deposit_status = 'rejected'
        fee_record.save()
        Notification.objects.create(
            student=student,
            type='payment',
            title='Payment reference rejected',
            message=f'Your payment reference ({fee_record.deposit_reference}) could not be verified. Please visit the hostel office or resubmit with a correct reference.'
        )
        messages.warning(request, f'Payment reference rejected for {student}.')

    return redirect('manage_payments')


@login_required
@user_passes_test(is_manager)
def manage_allocations(request):
    allocations = Allocation.objects.filter(is_active=True).select_related(
        'student__user', 'room'
    ).order_by('-allocated_at')

    approved_unallocated = Application.objects.filter(
        status='approved'
    ).exclude(
        student__allocations__is_active=True
    ).select_related('student__user')

    available_rooms = [r for r in Room.objects.filter(is_active=True) if r.available_spaces > 0]

    return render(request, 'hostel/manage_allocations.html', {
        'allocations': allocations,
        'approved_students': approved_unallocated,
        'available_rooms': available_rooms,
    })


@login_required
@user_passes_test(is_manager)
def allocate_room(request):
    if request.method == 'POST':
        student_id = request.POST.get('student_id')
        room_id = request.POST.get('room_id')
        profile = get_object_or_404(StudentProfile, id=student_id)
        room = get_object_or_404(Room, id=room_id)

        if Allocation.objects.filter(student=profile, is_active=True).exists():
            messages.error(request, f'{profile} already has an active allocation.')
            return redirect('manage_allocations')
        if room.available_spaces <= 0:
            messages.error(request, f'Room {room.room_number} is already full.')
            return redirect('manage_allocations')
        if room.gender != profile.gender:
            messages.error(request, f'Gender mismatch: {profile} cannot be placed in a {room.gender} room.')
            return redirect('manage_allocations')

        Allocation.objects.create(student=profile, room=room, allocated_by=request.user)
        Notification.objects.create(
            student=profile,
            type='allocation',
            title='Room allocated',
            message=f'You have been allocated to {room.hostel} Hall, Room {room.room_number} ({room.get_room_type_display()}). Semester fee: Ksh {room.price:,}.'
        )
        messages.success(request, f'{profile} allocated to {room.hostel} Room {room.room_number}.')
    return redirect('manage_allocations')


@login_required
@user_passes_test(is_manager)
def remove_allocation(request, alloc_id):
    allocation = get_object_or_404(Allocation, id=alloc_id)
    allocation.is_active = False
    allocation.save()
    messages.success(request, f'Allocation for {allocation.student} removed.')
    return redirect('manage_allocations')


# ── Reports ───────────────────────────────────────────────────────────────────

@login_required
@user_passes_test(is_manager)
def reports_view(request):
    """
    Generates three reports for the manager:
    1. Occupancy report — per hostel and room type breakdown
    2. Allocation report — all active allocations
    3. Payment status report — deposit verification summary
    """
    # Occupancy per hostel
    hostel_stats = []
    for hostel_code, hostel_name in Room.HOSTEL_CHOICES:
        rooms = Room.objects.filter(hostel=hostel_code, is_active=True)
        total_rooms = rooms.count()
        if total_rooms == 0:
            continue
        total_capacity = sum(r.capacity for r in rooms)
        total_occupied = sum(r.current_occupancy for r in rooms)
        full = sum(1 for r in rooms if r.status == 'full')
        partial = sum(1 for r in rooms if r.status == 'partial')
        available = sum(1 for r in rooms if r.status == 'available')
        hostel_stats.append({
            'name': hostel_name,
            'total_rooms': total_rooms,
            'total_capacity': total_capacity,
            'total_occupied': total_occupied,
            'occupancy_pct': round((total_occupied / total_capacity * 100) if total_capacity else 0),
            'full': full,
            'partial': partial,
            'available': available,
        })

    # Payment summary
    payment_summary = {
        'unpaid': FeeRecord.objects.filter(deposit_status='unpaid').count(),
        'submitted': FeeRecord.objects.filter(deposit_status='submitted').count(),
        'verified': FeeRecord.objects.filter(deposit_status='verified').count(),
        'rejected': FeeRecord.objects.filter(deposit_status='rejected').count(),
    }

    # All active allocations
    allocations = Allocation.objects.filter(is_active=True).select_related(
        'student__user', 'room'
    ).order_by('room__hostel', 'room__room_number')

    # Application summary
    app_summary = {
        'pending': Application.objects.filter(status='pending').count(),
        'approved': Application.objects.filter(status='approved').count(),
        'rejected': Application.objects.filter(status='rejected').count(),
    }

    return render(request, 'hostel/reports.html', {
        'hostel_stats': hostel_stats,
        'payment_summary': payment_summary,
        'allocations': allocations,
        'app_summary': app_summary,
        'generated_at': timezone.now(),
    })
