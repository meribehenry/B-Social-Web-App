from django.contrib import admin
from . import models as m


admin.site.register(m.PostAnalytics)
admin.site.register(m.CommentAnalytics)
admin.site.register(m.DailySiteAnalytics)
admin.site.register(m.RawEventFallback)