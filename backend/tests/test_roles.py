
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.core.dependencies import require_role


def test_admin_role_is_allowed():
    admin = SimpleNamespace(role="admin")

    checker = require_role("admin")

    result = checker(admin)

    assert result == admin


def test_staff_is_rejected_from_admin_permission():
    staff = SimpleNamespace(role="staff")

    checker = require_role("admin")

    with pytest.raises(HTTPException) as error:
        checker(staff)

    assert error.value.status_code == 403


def test_staff_is_allowed_when_role_is_permitted():
    staff = SimpleNamespace(role="staff")

    checker = require_role("admin", "staff")

    result = checker(staff)

    assert result == staff
