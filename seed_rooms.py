import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'anu_hostel.settings')
django.setup()

from hostel.models import Room

Room.objects.all().delete()
print("Cleared existing rooms...")

rooms = []

# ── Zanner Hall (Male) ─────────────────────────────────────────
# 20 rooms total: room 7 and 12 are ensuite_type1, rest are regular
for i in range(1, 21):
    room_type = 'ensuite_type1' if i in [7, 12] else 'regular'
    rooms.append(Room(room_number=i, hostel='Zanner', room_type=room_type, gender='Male', capacity=2))

# ── Johnson Hall (Male) ────────────────────────────────────────
# 20 rooms, all regular
for i in range(1, 21):
    rooms.append(Room(room_number=i, hostel='Johnson', room_type='regular', gender='Male', capacity=2))

# ── Cashman Hall (Male) ────────────────────────────────────────
# 20 rooms: room 6 is ensuite, rest are regular
for i in range(1, 21):
    room_type = 'ensuite' if i == 6 else 'regular'
    rooms.append(Room(room_number=i, hostel='Cashman', room_type=room_type, gender='Male', capacity=2))

# ── Crawford Hall (Female) ─────────────────────────────────────
# 63 rooms:
# ensuite_type1: rooms 17 and 32
# ensuite: rooms 3, 23, 41, 52, 10, 35, 61
# rest are regular
ensuite_type1_rooms = [17, 32]
ensuite_rooms = [3, 10, 23, 35, 41, 52, 61]

for i in range(1, 64):
    if i in ensuite_type1_rooms:
        room_type = 'ensuite_type1'
    elif i in ensuite_rooms:
        room_type = 'ensuite'
    else:
        room_type = 'regular'
    rooms.append(Room(room_number=i, hostel='Crawford', room_type=room_type, gender='Female', capacity=2))

Room.objects.bulk_create(rooms)
print(f"Done! {len(rooms)} rooms created.")
print(f"  Zanner:   20 rooms (2 ensuite type 1, 18 regular)")
print(f"  Johnson:  20 rooms (all regular)")
print(f"  Cashman:  20 rooms (1 ensuite, 19 regular)")
print(f"  Crawford: 63 rooms (2 ensuite type 1, 7 ensuite, 54 regular)")