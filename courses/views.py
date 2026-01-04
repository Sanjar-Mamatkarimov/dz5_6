from django.db.models import Count
from django.utils.dateparse import parse_datetime

from rest_framework import viewsets, permissions
from rest_framework.permissions import BasePermission, SAFE_METHODS
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.filters import SearchFilter, OrderingFilter

from drf_yasg.utils import swagger_auto_schema

from .models import Course, Enrollment
from .serializers import (
    CourseSerializer,
    CourseSummarySerializer,
    EnrollmentSerializer
)

class IsOwnerOrStaff(BasePermission):
    def has_object_permission(self, request, view, obj):
        return (
            request.method in SAFE_METHODS or
            obj.owner == request.user or
            request.user.is_staff
        )

class IsEnrollmentOwner(BasePermission):
    def has_object_permission(self, request, view, obj):
        return (
            request.method in SAFE_METHODS or
            obj.student == request.user
        )

class CourseViewSet(viewsets.ModelViewSet):
    serializer_class = CourseSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ('title', 'description')
    ordering_fields = ('created_at',)
    ordering = ('-created_at',)

    def get_queryset(self):
        qs = (
            Course.objects
            .select_related('owner')
            .annotate(enrollments_count=Count('enrollments'))
        )

        level = self.request.query_params.get('level')
        if level:
            qs = qs.filter(level=level)

        created_after = self.request.query_params.get('created_after')
        if created_after:
            qs = qs.filter(created_at__gte=parse_datetime(created_after))

        created_before = self.request.query_params.get('created_before')
        if created_before:
            qs = qs.filter(created_at__lte=parse_datetime(created_before))

        return qs

    def get_permissions(self):
        if self.action in ('update', 'partial_update', 'destroy'):
            return [permissions.IsAuthenticated(), IsOwnerOrStaff()]
        if self.action == 'create':
            return [permissions.IsAuthenticated()]
        return [permissions.AllowAny()]

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    @swagger_auto_schema(
        operation_description="Top 5 popular courses"
    )
    @action(detail=False, methods=['get'])
    def popular(self, request):
        qs = self.get_queryset().order_by('-enrollments_count')[:5]
        serializer = CourseSerializer(qs, many=True)
        return Response(serializer.data)

    @swagger_auto_schema(
        responses={200: CourseSummarySerializer}
    )
    @action(detail=True, methods=['get'])
    def summary(self, request, pk=None):
        course = self.get_queryset().get(pk=pk)
        serializer = CourseSummarySerializer(course)
        return Response(serializer.data)


class EnrollmentViewSet(viewsets.ModelViewSet):
    serializer_class = EnrollmentSerializer

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return Enrollment.objects.none()
        return Enrollment.objects.filter(course_id=self.kwargs['course_pk'])

    def get_permissions(self):
        if self.action in ('update', 'partial_update', 'destroy'):
            return [IsEnrollmentOwner()]
        return [permissions.IsAuthenticated()]

    def perform_create(self, serializer):
        serializer.save(
            student=self.request.user,
            course_id=self.kwargs['course_pk']
        )