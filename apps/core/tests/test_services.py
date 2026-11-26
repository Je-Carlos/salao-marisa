import uuid
from unittest.mock import Mock

import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError

from apps.core.models import OperationRequest
from apps.core.services import canonical_hash, execute_operation


@pytest.mark.gate
def test_hash_key_order_and_changed_payload():
    assert canonical_hash({"a": 1, "b": 2}) == canonical_hash({"b": 2, "a": 1})
    assert canonical_hash({"a": 1}) != canonical_hash({"a": 2})


@pytest.mark.django_db
def test_operation_replay_divergence_and_rollback():
    user = get_user_model().objects.create_user(username="op")
    key = uuid.uuid4()
    callback = Mock(return_value={"entity_type": "sample", "entity_id": 1})
    kwargs = dict(actor=user, key=key, operation_type="sample", payload={"x": 1}, callback=callback)
    assert execute_operation(**kwargs) == execute_operation(**kwargs)
    callback.assert_called_once()
    with pytest.raises(ValidationError):
        execute_operation(**{**kwargs, "payload": {"x": 2}})
    failing = uuid.uuid4()
    with pytest.raises(RuntimeError):
        execute_operation(**{**kwargs, "key": failing, "callback": Mock(side_effect=RuntimeError)})
    assert not OperationRequest.objects.filter(pk=failing).exists()
