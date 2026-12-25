"""Абстрактные базовые модели: UUID-ключ и временные метки."""

import uuid

from django.db import models


class BaseModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class BaseActiveModel(BaseModel):
    is_active = models.BooleanField(default=True)

    class Meta:
        abstract = True
