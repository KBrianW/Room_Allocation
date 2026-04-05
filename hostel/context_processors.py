from .models import Notification, StudentProfile


def notifications_count(request):
    if request.user.is_authenticated and not request.user.is_staff:
        try:
            profile = request.user.profile
            count = Notification.objects.filter(
                student=profile, is_read=False
            ).count()
            return {'unread_count': count}
        except StudentProfile.DoesNotExist:
            return {'unread_count': 0}
    return {'unread_count': 0}