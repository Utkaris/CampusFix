from django.contrib import admin
from .models import  Ticket, TicketActivity,TicketSequence

@admin.register(TicketSequence)
class TicketSequenceAdmin(admin.ModelAdmin):
    list_display = ("year", "last_number")
    readonly_fields = ("year", "last_number")