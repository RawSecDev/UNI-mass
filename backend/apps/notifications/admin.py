from django.contrib import admin

from .models import EmailTemplate, Notification, NotificationPreference

admin.site.register([Notification, NotificationPreference, EmailTemplate])
