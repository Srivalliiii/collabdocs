from django.db.models.signals import post_save
from django.dispatch import receiver

from documents.models import Document

from .models import AuditLog


@receiver(post_save, sender=Document)
def record_document_save(sender, instance, created, raw, using, **kwargs):
    if raw:
        return

    AuditLog.objects.using(using).create(
        actor_id=instance.created_by_id,
        action=AuditLog.Action.CREATED if created else AuditLog.Action.UPDATED,
        model_name="Document",
        object_id=str(instance.pk),
    )