from rest_framework.permissions import SAFE_METHODS, BasePermission

from workspaces.models import Workspace, WorkspaceMember


def workspace_memberships(user):
    if not user.is_authenticated:
        return WorkspaceMember.objects.none()
    return WorkspaceMember.objects.filter(user_id=user.pk)


def scope_to_workspaces(queryset, user, *, workspace_lookup="workspace_id", roles=None):
    memberships = workspace_memberships(user)
    if roles is not None:
        memberships = memberships.filter(role__in=roles)
    return queryset.filter(**{f"{workspace_lookup}__in": memberships.values_list("workspace_id", flat=True)})


class IsWorkspaceMember(BasePermission):
    read_roles = WorkspaceMember.Role.values
    write_roles = ()

    def has_permission(self, request, view):
        return request.user.is_authenticated and (
            request.method in SAFE_METHODS or bool(self.write_roles)
        )

    def has_object_permission(self, request, view, obj):
        workspace = obj if isinstance(obj, Workspace) else getattr(obj, "workspace", None)
        if workspace is None:
            return False

        if request.method in SAFE_METHODS:
            roles = self.read_roles
        elif workspace.is_active:
            roles = self.write_roles
        else:
            return False

        if not roles:
            return False
        return (
            workspace_memberships(request.user)
            .filter(workspace=workspace, role__in=roles)
            .exists()
        )


class CanEditWorkspace(IsWorkspaceMember):
    read_roles = write_roles = (WorkspaceMember.Role.ADMIN, WorkspaceMember.Role.EDITOR)


class IsWorkspaceAdmin(IsWorkspaceMember):
    read_roles = write_roles = (WorkspaceMember.Role.ADMIN,)
