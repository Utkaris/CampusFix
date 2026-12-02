
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from .models import Ticket, TicketAttachment
from .serializers import (
    TicketCreateSerializer,
    TicketListSerializer,
    TicketDetailSerializer,
)
from .permissions import CanCreateTicket, CanAccessTicket, CanViewTicketQueue
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.generics import GenericAPIView

from .workflow_serializers import (
    TicketAssignmentSerializer,
    TicketStatusSerializer,
)
from .serializers import TicketDetailSerializer
from .models import Ticket
from django.db.models import Q
from rest_framework.permissions import IsAuthenticated

from .pagination import TicketPagination

from .duplicate_serializers import DuplicateCheckSerializer
from .duplicate_detection import check_duplicate_tickets
from rest_framework.views import APIView

from django.http import FileResponse
from django.shortcuts import get_object_or_404
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.exceptions import PermissionDenied

from .attachment_serializers import (
    TicketAttachmentUploadSerializer,
    TicketAttachmentSerializer,
)
from .storage import private_storage

class TicketCreateView(generics.CreateAPIView):
    serializer_class = TicketCreateSerializer
    permission_classes = [IsAuthenticated, CanCreateTicket]


class MyTicketListView(generics.ListAPIView):
    serializer_class = TicketListSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return (
            Ticket.objects
            .filter(reporter=self.request.user)
            .select_related(
                "category",
                "location",
                "department",
            )
            .order_by("-created_at")
        )


class TicketDetailView(generics.RetrieveAPIView):
    serializer_class = TicketDetailSerializer
    permission_classes = [
        IsAuthenticated,
        CanAccessTicket,
    ]

    lookup_field = "id"

    def get_queryset(self):
        user = self.request.user

        queryset = Ticket.objects.select_related(
            "category",
            "location",
            "department",
            "reporter",
            "assignee",
        ).prefetch_related(
            "activities__actor"
        )

        if user.is_superuser or user.user_type == "CAMPUS_ADMIN":
            return queryset

        if user.user_type in ["STUDENT", "FACULTY"]:
            return queryset.filter(reporter=user)

        if user.user_type in ["STAFF", "TECHNICIAN"]:
            return queryset.filter(assignee=user)

        if user.user_type == "DEPARTMENT_COORDINATOR":
            return queryset.filter(
                department__coordinators=user,
                department__is_active=True,
            )

        return queryset.none()

class TicketAssignmentView(GenericAPIView):
    serializer_class = TicketAssignmentSerializer
    permission_classes = [IsAuthenticated]

    def post(self, request, id):
        serializer = self.get_serializer(
            data=request.data,
            context={
                "request": request,
                "ticket_id": id,
            },
        )
        serializer.is_valid(raise_exception=True)
        ticket = serializer.save()

        return Response(
            TicketDetailSerializer(
                ticket,
                context={"request": request},
            ).data,
            status=status.HTTP_200_OK,
        )


class TicketStatusUpdateView(GenericAPIView):
    serializer_class = TicketStatusSerializer
    permission_classes = [IsAuthenticated]

    def patch(self, request, id):
        serializer = self.get_serializer(
            data=request.data,
            context={
                "request": request,
                "ticket_id": id,
            },
        )
        serializer.is_valid(raise_exception=True)
        ticket = serializer.save()

        return Response(
            TicketDetailSerializer(
                ticket,
                context={"request": request},
            ).data,
            status=status.HTTP_200_OK,
        )

class TicketQueueListView(generics.ListAPIView):
    serializer_class = TicketListSerializer
    permission_classes = [IsAuthenticated, CanViewTicketQueue]
    pagination_class = TicketPagination

    def get_queryset(self):
        user = self.request.user

        queryset = Ticket.objects.select_related(
            "category",
            "location",
            "department",
            "reporter",
            "assignee",
        )

        # Apply role-based access scope
        if user.is_superuser or user.user_type == "CAMPUS_ADMIN":
            pass

        elif user.user_type == "DEPARTMENT_COORDINATOR":
            queryset = queryset.filter(
                department__coordinators=user,
                department__is_active=True,
            )

        elif user.user_type in ["STAFF", "TECHNICIAN"]:
            queryset = queryset.filter(assignee=user)

        else:
            return Ticket.objects.none()

        # Optional filters
        status = self.request.query_params.get("status")
        priority = self.request.query_params.get("priority")
        department = self.request.query_params.get("department")
        category = self.request.query_params.get("category")
        location = self.request.query_params.get("location")
        search = self.request.query_params.get("search")

        if status:
            queryset = queryset.filter(status=status.upper())

        if priority:
            queryset = queryset.filter(priority=priority.upper())

        if department:
            queryset = queryset.filter(department_id=department)

        if category:
            queryset = queryset.filter(category_id=category)

        if location:
            queryset = queryset.filter(location_id=location)

        if search:
            queryset = queryset.filter(
                Q(ticket_code__icontains=search)
                | Q(title__icontains=search)
                | Q(description__icontains=search)
            )

        return queryset.order_by("-created_at")


class DuplicateTicketCheckView(APIView):
    permission_classes = [IsAuthenticated, CanCreateTicket]

    def post(self, request):
        serializer = DuplicateCheckSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        result = check_duplicate_tickets(
            title=serializer.validated_data["title"],
            category=serializer.validated_data["category"],
            location=serializer.validated_data["location"],
        )

        return Response(result, status=status.HTTP_200_OK)



class TicketAttachmentUploadView(generics.GenericAPIView):
    serializer_class = TicketAttachmentUploadSerializer
    permission_classes = [IsAuthenticated, CanAccessTicket]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, id):
        ticket = get_object_or_404(Ticket, pk=id)

        self.check_object_permissions(request, ticket)

        if ticket.attachments.count() >= 5:
            return Response(
                {"detail": "A ticket can have a maximum of 5 attachments."},
                status=400,
            )

        serializer = self.get_serializer(
            data=request.data,
            context={"request": request, "ticket": ticket},
        )
        serializer.is_valid(raise_exception=True)
        attachment = serializer.save()

        return Response(
            TicketAttachmentSerializer(attachment).data,
            status=201,
        )


class TicketAttachmentDownloadView(generics.GenericAPIView):
    permission_classes = [IsAuthenticated, CanAccessTicket]

    def get(self, request, attachment_id):
        attachment = get_object_or_404(
            TicketAttachment.objects.select_related(
                "ticket",
                "uploaded_by",
            ),
            pk=attachment_id,
        )

        self.check_object_permissions(request, attachment.ticket)

        if (
            attachment.visibility == TicketAttachment.Visibility.INTERNAL
            and request.user.user_type in ["STUDENT", "FACULTY"]
            and not request.user.is_superuser
        ):
            raise PermissionDenied("You cannot access this attachment.")

        if not private_storage.exists(attachment.storage_key):
            return Response(
                {"detail": "Attachment file not found."},
                status=404,
            )

        file_handle = private_storage.open(attachment.storage_key, "rb")

        response = FileResponse(
            file_handle,
            content_type=attachment.file_type,
        )
        response["Content-Disposition"] = (
            f'attachment; filename="{attachment.id}"'
        )
        response["X-Content-Type-Options"] = "nosniff"

        return response

