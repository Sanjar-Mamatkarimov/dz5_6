from rest_framework import serializers
from .models import Course, Enrollment

class CourseSerializer(serializers.ModelSerializer):
    enrollments_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Course
        fields = '__all__'
        read_only_fields = ('owner', 'created_at')

    def validate(self, data):
        if not data.get('title'):
            raise serializers.ValidationError("Title is required")
        if not data.get('level'):
            raise serializers.ValidationError("Level is required")
        return data


class CourseSummarySerializer(serializers.ModelSerializer):
    enrollments_count = serializers.IntegerField()

    class Meta:
        model = Course
        fields = ('id', 'title', 'level', 'enrollments_count')


class EnrollmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Enrollment
        fields = '__all__'
        read_only_fields = ('student', 'course', 'created_at')

    def validate(self, data):
        request = self.context['request']
        view = self.context['view']

        course_id = view.kwargs.get('course_pk')
        if Enrollment.objects.filter(course_id=course_id, student=request.user).exists():
            raise serializers.ValidationError("You are already enrolled in this course")
        return data

    def validate_status(self, value):
        if value not in dict(Enrollment.STATUS_CHOICES):
            raise serializers.ValidationError("Invalid status")
        return value
