def notification_counts(request):
    """Expose the signed-in customer's unread notification count to templates."""
    if request.user.is_authenticated:
        return {
            'unread_notification_count': request.user.notifications.filter(
                is_read=False
            ).count()
        }
    return {'unread_notification_count': 0}
