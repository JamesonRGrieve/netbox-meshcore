# SPDX-License-Identifier: AGPL-3.0-or-later
from __future__ import annotations

from typing import TYPE_CHECKING

import django_tables2 as tables
from netbox.tables import NetBoxTable, columns
from tenancy.tables import TenantColumn

from .models import MeshLink, MeshNetwork, MeshNode, MeshNodeACLEntry

if TYPE_CHECKING:
    from collections.abc import Sequence

    from django.db.models import Model


class MeshNetworkTable(NetBoxTable):
    name: tables.Column = tables.Column(linkify=True)
    region: columns.ChoiceFieldColumn = columns.ChoiceFieldColumn()
    tags: columns.TagColumn = columns.TagColumn(url_name="plugins:netbox_meshcore:meshnetwork_list")

    class Meta(NetBoxTable.Meta):
        model: type[Model] = MeshNetwork
        fields: Sequence[str] = (
            "pk",
            "id",
            "name",
            "region",
            "frequency",
            "bandwidth",
            "spreading_factor",
            "coding_rate",
            "description",
            "tags",
            "created",
            "last_updated",
        )
        default_columns: Sequence[str] = (
            "name",
            "region",
            "frequency",
            "bandwidth",
            "spreading_factor",
            "coding_rate",
        )


class MeshNodeTable(NetBoxTable):
    name: tables.Column = tables.Column(linkify=True)
    role: columns.ChoiceFieldColumn = columns.ChoiceFieldColumn()
    mesh_network: tables.Column = tables.Column(linkify=True)
    tenant: TenantColumn = TenantColumn()
    host_device: tables.Column = tables.Column(linkify=True)
    host_vm: tables.Column = tables.Column(linkify=True)
    tags: columns.TagColumn = columns.TagColumn(url_name="plugins:netbox_meshcore:meshnode_list")

    class Meta(NetBoxTable.Meta):
        model: type[Model] = MeshNode
        fields: Sequence[str] = (
            "pk",
            "id",
            "name",
            "role",
            "public_key",
            "mesh_network",
            "tenant",
            "tx_power",
            "advert_interval",
            "latitude",
            "longitude",
            "host_device",
            "host_vm",
            "serial_device",
            "baud",
            "tags",
            "created",
            "last_updated",
        )
        default_columns: Sequence[str] = (
            "name",
            "role",
            "mesh_network",
            "tenant",
            "public_key",
            "host_device",
            "host_vm",
        )


class MeshNodeACLEntryTable(NetBoxTable):
    node: tables.Column = tables.Column(linkify=True)
    subject_public_key: tables.Column = tables.Column(linkify=True)
    permission: columns.ChoiceFieldColumn = columns.ChoiceFieldColumn()
    tags: columns.TagColumn = columns.TagColumn(url_name="plugins:netbox_meshcore:meshnodeaclentry_list")

    class Meta(NetBoxTable.Meta):
        model: type[Model] = MeshNodeACLEntry
        fields: Sequence[str] = (
            "pk",
            "id",
            "node",
            "subject_public_key",
            "permission",
            "tags",
            "created",
            "last_updated",
        )
        default_columns: Sequence[str] = ("node", "subject_public_key", "permission")


class MeshLinkTable(NetBoxTable):
    a: tables.Column = tables.Column(linkify=True)
    b: tables.Column = tables.Column(linkify=True)
    tags: columns.TagColumn = columns.TagColumn(url_name="plugins:netbox_meshcore:meshlink_list")

    class Meta(NetBoxTable.Meta):
        model: type[Model] = MeshLink
        fields: Sequence[str] = ("pk", "id", "a", "b", "snr", "rssi", "hops", "tags", "created", "last_updated")
        default_columns: Sequence[str] = ("id", "a", "b", "snr", "rssi", "hops")
