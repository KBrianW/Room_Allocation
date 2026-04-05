from django.utils import timezone
from .models import Allocation, Room, Notification


def auto_allocate(student, preferred_room=None):
    if Allocation.objects.filter(student=student, is_active=True).exists():
        return None, 'already_allocated'

    room_to_assign = None

    if preferred_room:
        if (preferred_room.gender == student.gender and
                preferred_room.available_spaces > 0 and
                preferred_room.is_active):
            room_to_assign = preferred_room

    if not room_to_assign:
        for room in Room.objects.filter(gender=student.gender, is_active=True).order_by('hostel', 'room_number'):
            if room.available_spaces > 0:
                room_to_assign = room
                break

    if not room_to_assign:
        Notification.objects.create(
            student=student,
            type='allocation',
            title='No rooms available',
            message=(
                'Your deposit has been verified but there are currently no available rooms '
                'matching your gender. You have been placed on the waitlist. '
                'The hostel manager will allocate a room as soon as one becomes available.'
            )
        )
        return None, 'no_rooms'

    allocation = Allocation.objects.create(
        student=student,
        room=room_to_assign,
        allocated_by=None,
        auto_allocated=True,
    )

    Notification.objects.create(
        student=student,
        type='allocation',
        title='Room allocated successfully',
        message=(
            f'Your deposit has been verified and you have been allocated to '
            f'{room_to_assign.hostel} Hall, Room {room_to_assign.room_number} '
            f'({room_to_assign.get_room_type_display()}). '
            f'Semester fee: Ksh {room_to_assign.price:,}. '
            f'Please proceed to the hostel office to collect your key.'
        )
    )

    return allocation, 'success'