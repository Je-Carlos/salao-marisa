from django.conf import settings
from django.db import models


class OperationRequest(models.Model):
    id = models.UUIDField(primary_key=True, editable=False)
    operation_type = models.CharField(max_length=50)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    request_hash = models.CharField(max_length=64)
    result_entity_type = models.CharField(max_length=50, null=True)
    result_entity_id = models.BigIntegerField(null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True)

    class Meta:
        db_table = "operation_requests"
