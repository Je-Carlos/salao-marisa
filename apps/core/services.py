import hashlib
import json
from decimal import Decimal
from uuid import UUID

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from .models import OperationRequest


def canonical_hash(payload):
    def encode(value):
        if isinstance(value, (Decimal, UUID)):
            return str(value)
        raise TypeError(f"Unsupported payload type: {type(value).__name__}")

    return hashlib.sha256(
        json.dumps(
            payload, sort_keys=True, separators=(",", ":"), default=encode, allow_nan=False
        ).encode()
    ).hexdigest()


@transaction.atomic
def execute_operation(*, actor, key, operation_type, payload, callback):
    key = UUID(str(key))
    digest = canonical_hash(payload)
    OperationRequest.objects.get_or_create(
        id=key, defaults={"user": actor, "operation_type": operation_type, "request_hash": digest}
    )
    operation = OperationRequest.objects.select_for_update().get(id=key)
    if (operation.user_id, operation.operation_type, operation.request_hash) != (
        actor.pk,
        operation_type,
        digest,
    ):
        raise ValidationError("Identificador de operação reutilizado com conteúdo diferente.")
    if operation.completed_at:
        return {
            "entity_type": operation.result_entity_type,
            "entity_id": operation.result_entity_id,
        }
    result = callback()
    operation.result_entity_type = result["entity_type"]
    operation.result_entity_id = result["entity_id"]
    operation.completed_at = timezone.now()
    operation.save(update_fields=["result_entity_type", "result_entity_id", "completed_at"])
    return result


def execute_once(*, key, actor, operation_type, payload, action):
    def callback():
        entity_type, entity_id = action()
        return {"entity_type": entity_type, "entity_id": entity_id}

    execute_operation(
        actor=actor, key=key, operation_type=operation_type, payload=payload, callback=callback
    )
    return OperationRequest.objects.get(pk=key)
