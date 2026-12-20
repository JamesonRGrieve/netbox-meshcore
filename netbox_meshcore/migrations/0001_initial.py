# SPDX-License-Identifier: AGPL-3.0-or-later
# Hand-authored initial migration (NetBox disables makemigrations in production). Verify with:
#   python manage.py makemigrations netbox_meshcore --check --dry-run   (on a dev/ephemeral NetBox)
#
# Migration-node names verified against the deployed NetBox: dcim / extras / virtualization each ship
# a squashed initial (dcim/0001_squashed, extras/0001_squashed, virtualization/0001_squashed_0022)
# whose `replaces` lists the classic names below, so Django's replacement graph remaps a dependency
# on the classic name to the squasher:
#   - ("dcim", "0001_initial")               <- replaced by dcim/0001_squashed
#   - ("extras", "0001_initial")             <- replaced by extras/0001_squashed
#   - ("virtualization", "0001_virtualization") <- replaced by virtualization/0001_squashed_0022
# (virtualization's initial is 0001_virtualization, NOT 0001_initial.)
# This plugin is standalone: it FKs only core NetBox and depends on no other plugin's migrations.
from __future__ import annotations

from typing import TYPE_CHECKING

import django.db.models.deletion
import taggit.managers
import utilities.json
from django.db import migrations, models

import netbox_meshcore.models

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
    initial: bool = True
    dependencies: list[tuple[str, str]] = [
        ("dcim", "0001_initial"),
        ("extras", "0001_initial"),
        ("virtualization", "0001_virtualization"),
    ]
    operations: list[Operation] = [
        migrations.CreateModel(
            name="MeshNetwork",
            fields=[
                *_BASE,
                ("name", models.CharField(max_length=100, unique=True)),
                ("region", models.CharField(max_length=16)),
                ("frequency", models.DecimalField(decimal_places=3, max_digits=9)),
                ("bandwidth", models.DecimalField(decimal_places=2, max_digits=8)),
                ("spreading_factor", models.PositiveSmallIntegerField()),
                ("coding_rate", models.PositiveSmallIntegerField()),
                ("description", models.CharField(blank=True, max_length=200)),
                _TAGS,
            ],
            options={"verbose_name": "Mesh Network", "ordering": ["name"]},
        ),
        migrations.CreateModel(
            name="MeshNode",
            fields=[
                *_BASE,
                ("name", models.CharField(max_length=100)),
                ("role", models.CharField(max_length=16)),
                ("public_key", models.CharField(max_length=128, unique=True)),
                ("tx_power", models.IntegerField()),
                ("advert_interval", models.PositiveIntegerField(blank=True, null=True)),
                ("admin_password_ref", models.CharField(blank=True, max_length=255, null=True, validators=[netbox_meshcore.models.validate_openbao_ref])),
                ("guest_password_ref", models.CharField(blank=True, max_length=255, null=True, validators=[netbox_meshcore.models.validate_openbao_ref])),
                ("latitude", models.DecimalField(blank=True, decimal_places=6, max_digits=8, null=True)),
                ("longitude", models.DecimalField(blank=True, decimal_places=6, max_digits=9, null=True)),
                ("serial_device", models.CharField(blank=True, max_length=255)),
                ("baud", models.PositiveIntegerField(blank=True, null=True)),
                ("mesh_network", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="nodes", to="netbox_meshcore.meshnetwork")),
                ("host_device", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="meshcore_nodes", to="dcim.device")),
                ("host_vm", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="meshcore_nodes", to="virtualization.virtualmachine")),
                _TAGS,
            ],
            options={"verbose_name": "Mesh Node", "ordering": ["mesh_network", "name"]},
        ),
        migrations.CreateModel(
            name="MeshLink",
            fields=[
                *_BASE,
                ("snr", models.DecimalField(blank=True, decimal_places=2, max_digits=5, null=True)),
                ("rssi", models.IntegerField(blank=True, null=True)),
                ("hops", models.PositiveSmallIntegerField(blank=True, null=True)),
                ("a", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="links_a", to="netbox_meshcore.meshnode")),
                ("b", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="links_b", to="netbox_meshcore.meshnode")),
                _TAGS,
            ],
            options={
                "verbose_name": "Mesh Link",
                "ordering": ["a", "b"],
                "constraints": [models.UniqueConstraint(fields=("a", "b"), name="netbox_meshcore_meshlink_unique_a_b")],
            },
        ),
    ]
