"""Общие фикстуры тестов."""

import pytest
from rest_framework.test import APIClient

from apps.tasks.models import Task
from apps.users.models import User

PASSWORD = "pass12345!"


@pytest.fixture
def user(db):
    return User.objects.create_user(username="player", password=PASSWORD)


@pytest.fixture
def staff(db):
    return User.objects.create_user(username="boss", password=PASSWORD, is_staff=True)


@pytest.fixture
def gift_admin(db):
    return User.objects.create_user(username="giver", password=PASSWORD, role=User.Role.GIFT_ADMIN)


def _client(user):
    client = APIClient()
    client.force_authenticate(user)
    return client


@pytest.fixture
def api(user):
    return _client(user)


@pytest.fixture
def staff_api(staff):
    return _client(staff)


@pytest.fixture
def gift_admin_api(gift_admin):
    return _client(gift_admin)


@pytest.fixture
def task(db):
    return Task.objects.create(title="Task", description="desc", reward=50)
