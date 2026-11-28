from django.contrib import admin
from apps.notification.models import Activity, Notification


admin.site.register(Notification)
admin.site.register(Activity)