from django.db import transaction

from .models import Document


@transaction.atomic
def create_document(*, actor, workspace, title, content, status=Document.Status.DRAFT):
    return Document.objects.create(
        workspace=workspace,
        created_by=actor,
        title=title,
        content=content,
        status=status,
    )


@transaction.atomic
def update_document(*, actor, document_id, title, content, status=None):
    document = Document.objects.select_for_update().get(pk=document_id)
    document.title = title
    document.content = content
    if status is not None:
        document.status = status
    document.save(saved_by=actor)
    return document
