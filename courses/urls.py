from rest_framework_nested import routers
from .views import CourseViewSet, EnrollmentViewSet

router = routers.SimpleRouter()
router.register('courses', CourseViewSet, basename='courses')

courses_router = routers.NestedSimpleRouter(router, 'courses', lookup='course')
courses_router.register('enrollments', EnrollmentViewSet, basename='course-enrollments')

urlpatterns = router.urls + courses_router.urls
