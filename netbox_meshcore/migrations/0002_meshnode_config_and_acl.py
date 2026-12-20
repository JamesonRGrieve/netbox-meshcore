# SPDX-License-Identifier: AGPL-3.0-or-later
# Hand-authored migration (NetBox disables makemigrations in production). Verify with:
#   python manage.py makemigrations netbox_meshcore --check --dry-run   (on a dev/ephemeral NetBox)
#
# Adds the repeater / room-server declarative config surface to MeshNode (all nullable/blank =
# unmanaged → inherit firmware default) and the new MeshNodeACLEntry child model (one `setperm`
# grant per subject public key on a node). Depends only on this plugin's own 0001_initial.
from __future__ import annotations

from typing import TYPE_CHECKING

import django.core.validators
import django.db.models.deletion
import taggit.managers
import utilities.json
from django.db import migrations, models

if TYPE_CHECKING:
    from django.db.migrations.operations.base import Operation

_BASE = [
    ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False)),
    ("created", models.DateTimeField(auto_now_add=True, blank=True, null=True)),
    ("last_updated", models.DateTimeField(auto_now=True, blank=True, null=True)),
    ("custom_field_data", models.JSONField(blank=True, default=dict, encoder=utilities.json.CustomFieldJSONEncoder)),
]
_TAGS = ("tags", taggit.managers.TaggableManager(through="extras.TaggedItem", to="extras.Tag"))


class Migration(migrations.Migration):
    dependencies: list[tuple[str, str]] = [
        ("netbox_meshcore", "0001_initial"),
    ]
    operations: list[Operation] = [
        migrations.AddField(
            model_name="meshnode", name="owner_info",
            field=models.CharField(blank=True, max_length=255),
        ),
        migrations.AddField(
            model_name="meshnode", name="repeat",
            field=models.BooleanField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="meshnode", name="flood_advert_interval",
            field=models.PositiveSmallIntegerField(
                blank=True, null=True,
                validators=[django.core.validators.MinValueValidator(3), django.core.validators.MaxValueValidator(168)],
            ),
        ),
        migrations.AddField(
            model_name="meshnode", name="allow_read_only",
            field=models.BooleanField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="meshnode", name="rx_boosted_gain",
            field=models.BooleanField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="meshnode", name="path_hash_mode",
            field=models.PositiveSmallIntegerField(
                blank=True, null=True, validators=[django.core.validators.MaxValueValidator(2)],
            ),
        ),
        migrations.AddField(
            model_name="meshnode", name="loop_detect",
            field=models.CharField(blank=True, max_length=16, null=True),
        ),
        migrations.AddField(
            model_name="meshnode", name="tx_delay",
            field=models.DecimalField(blank=True, decimal_places=2, max_digits=6, null=True),
        ),
        migrations.AddField(
            model_name="meshnode", name="direct_tx_delay",
            field=models.DecimalField(blank=True, decimal_places=2, max_digits=6, null=True),
        ),
        migrations.AddField(
            model_name="meshnode", name="rx_delay",
            field=models.DecimalField(blank=True, decimal_places=2, max_digits=6, null=True),
        ),
        migrations.AddField(
            model_name="meshnode", name="duty_cycle",
            field=models.PositiveSmallIntegerField(
                blank=True, null=True,
                validators=[django.core.validators.MinValueValidator(1), django.core.validators.MaxValueValidator(100)],
            ),
        ),
        migrations.AddField(
            model_name="meshnode", name="airtime_factor",
            field=models.PositiveSmallIntegerField(
                blank=True, null=True, validators=[django.core.validators.MaxValueValidator(9)],
            ),
        ),
        migrations.AddField(
            model_name="meshnode", name="interference_threshold",
            field=models.IntegerField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="meshnode", name="agc_reset_interval",
            field=models.IntegerField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="meshnode", name="multi_acks",
            field=models.BooleanField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="meshnode", name="flood_max",
            field=models.PositiveSmallIntegerField(
                blank=True, null=True, validators=[django.core.validators.MaxValueValidator(64)],
            ),
        ),
        migrations.AddField(
            model_name="meshnode", name="flood_max_unscoped",
            field=models.PositiveSmallIntegerField(
                blank=True, null=True, validators=[django.core.validators.MaxValueValidator(64)],
            ),
        ),
        migrations.AddField(
            model_name="meshnode", name="flood_max_advert",
            field=models.PositiveSmallIntegerField(
                blank=True, null=True, validators=[django.core.validators.MaxValueValidator(64)],
            ),
        ),
        migrations.AddField(
            model_name="meshnode", name="adc_multiplier",
            field=models.DecimalField(blank=True, decimal_places=4, max_digits=8, null=True),
        ),
        migrations.AddField(
            model_name="meshnode", name="power_saving",
            field=models.BooleanField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="meshnode", name="gps_enabled",
            field=models.BooleanField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="meshnode", name="gps_advert_policy",
            field=models.CharField(blank=True, max_length=16, null=True),
        ),
        migrations.AddField(
            model_name="meshnode", name="home_region",
            field=models.CharField(blank=True, max_length=64),
        ),
        migrations.AddField(
            model_name="meshnode", name="default_region",
            field=models.CharField(blank=True, max_length=64),
        ),
        migrations.CreateModel(
            name="MeshNodeACLEntry",
            fields=[
                *_BASE,
                ("subject_public_key", models.CharField(max_length=128)),
                ("permission", models.CharField(max_length=16)),
                ("node", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="acl_entries", to="netbox_meshcore.meshnode")),
                _TAGS,
            ],
            options={
                "verbose_name": "Mesh Node ACL Entry",
                "verbose_name_plural": "Mesh Node ACL Entries",
                "ordering": ["node", "subject_public_key"],
                "constraints": [models.UniqueConstraint(fields=("node", "subject_public_key"), name="netbox_meshcore_meshnodeaclentry_unique_node_subject")],
            },
        ),
    ]
