# SPDX-License-Identifier: AGPL-3.0-or-later
# Hand-authored migration (NetBox disables makemigrations in production). Verify with:
#   python manage.py makemigrations netbox_meshcore --check --dry-run   (on a dev/ephemeral NetBox)
#
# Adds native NetBox tenancy to MeshNode: an optional owning Tenant (operator vs customer), FK with
# on_delete=PROTECT so a Tenant that still owns nodes cannot be deleted out from under them.
#
# Depends on this plugin's 0002 AND the tenancy initial migration. Tenancy ships a squashed initial
# (tenancy/0001_squashed_0012) whose `replaces` lists ("tenancy", "0001_initial"), so Django's
# replacement graph remaps the classic-name dependency below onto the squasher.
from __future__ import annotations

from typing import TYPE_CHECKING

import django.db.models.deletion
from django.db import migrations, models

if TYPE_CHECKING:
    from django.db.migrations.operations.base import Operation


class Migration(migrations.Migration):
    dependencies: list[tuple[str, str]] = [
        ("netbox_meshcore", "0002_meshnode_config_and_acl"),
        ("tenancy", "0001_initial"),
    ]
    operations: list[Operation] = [
        migrations.AddField(
            model_name="meshnode",
            name="tenant",
            field=models.ForeignKey(
                blank=True, null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="meshcore_nodes",
                to="tenancy.tenant",
            ),
        ),
    ]
