from django.db import transaction

from .models import Document


@transaction.atomic
def create_document(*, actor, workspace, title, content, status=Document.Status.DRAFT):
    document = Document.objects.create(
        workspace=workspace,
        created_by=actor,
        title=title,
        content=content,
        status=status,
    )
    document.versions.create(content=document.content, version_number=1, saved_by=actor)
    return document


@transaction.atomic
def update_document(*, actor, document_id, title, content, status=None):
    document = Document.objects.select_for_update().get(pk=document_id)
    document.title = title
    document.content = content
    if status is not None:
        document.status = status
    document.save()

    document.versions.create(
        content=document.content,
        version_number=document.versions.count() + 1,
        saved_by=actor,
    )
    return document
