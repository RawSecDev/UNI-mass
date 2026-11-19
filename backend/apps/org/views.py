from rest_framework import viewsets

from .models import AuthorityAssignment, Campus, Faculty, OrgUnit, Post
from .serializers import (
    AuthorityAssignmentSerializer, CampusSerializer, FacultySerializer,
    OrgUnitSerializer, PostSerializer,
)


class CampusViewSet(viewsets.ModelViewSet):
    queryset = Campus.objects.all()
    serializer_class = CampusSerializer
    search_fields = ("name", "code")


class FacultyViewSet(viewsets.ModelViewSet):
    queryset = Faculty.objects.select_related("campus")
    serializer_class = FacultySerializer
    search_fields = ("name", "code")


class OrgUnitViewSet(viewsets.ModelViewSet):
    queryset = OrgUnit.objects.select_related("faculty", "parent")
    serializer_class = OrgUnitSerializer
    search_fields = ("name", "code")
    filterset_fields = ("kind", "faculty", "is_constituent")


class PostViewSet(viewsets.ModelViewSet):
    queryset = Post.objects.select_related("org_unit")
    serializer_class = PostSerializer
    filterset_fields = ("kind", "org_unit")


class AuthorityAssignmentViewSet(viewsets.ModelViewSet):
    queryset = AuthorityAssignment.objects.select_related("user", "post", "post__org_unit")
    serializer_class = AuthorityAssignmentSerializer
    filterset_fields = ("post", "user")
