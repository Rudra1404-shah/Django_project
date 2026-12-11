from django.contrib import admin

# Register your models here.
from .models import Court , Booking , SocialSession
admin.site.register(Court)
admin.site.register(Booking)
admin.site.register(SocialSession)

