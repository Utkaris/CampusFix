
from django.urls import path

from .views import (
    TicketCreateView,
    MyTicketListView,
    TicketDetailView,
    TicketAssignmentView,
    TicketStatusUpdateView,
    TicketQueueListView,
    DuplicateTicketCheckView,
    TicketAttachmentUploadView,
    TicketAttachmentDownloadView,

)

urlpatterns = [
    path("", TicketCreateView.as_view(), name="ticket-create"),
    path("my/", MyTicketListView.as_view(), name="my-tickets"),
    path("<uuid:id>/", TicketDetailView.as_view(), name="ticket-detail"),
    path("<uuid:id>/assign/",TicketAssignmentView.as_view(),name="ticket-assign",),
    path("<uuid:id>/status/",TicketStatusUpdateView.as_view(),name="ticket-status-update",),
    path("queue/", TicketQueueListView.as_view(), name="ticket-queue"),
    path("check-duplicates/",DuplicateTicketCheckView.as_view(),name="ticket-check-duplicates",),
    path("<uuid:id>/attachments/",TicketAttachmentUploadView.as_view(),name="ticket-attachment-upload",),
    path("attachments/<uuid:attachment_id>/download/",TicketAttachmentDownloadView.as_view(),name="ticket-attachment-download",),
]
