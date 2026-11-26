import pytest
from django.contrib.auth import get_user_model
from django.db import DatabaseError, transaction

from apps.audit.services import record_event, sanitize


@pytest.mark.gate
def test_sanitize_nested_secrets():
    assert sanitize({"safe": [{"token": "hidden", "name": "ok"}], "password": "hidden"}) == {
        "safe": [{"name": "ok"}]
    }


@pytest.mark.django_db
def test_audit_is_append_only():
    user = get_user_model().objects.create_user(username="audit")
    event = record_event(
        actor=user, action="sample", entity_type="sample", metadata={"token": "hidden"}
    )
    assert event.metadata == {}
    with pytest.raises(DatabaseError), transaction.atomic():
        type(event).objects.filter(pk=event.pk).update(action="changed")
    with pytest.raises(DatabaseError), transaction.atomic():
        event.delete()
