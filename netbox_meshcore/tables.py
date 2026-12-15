# SPDX-License-Identifier: AGPL-3.0-or-later
import django_tables2 as tables
from netbox.tables import NetBoxTable, columns
from tenancy.tables import TenantColumn

from .models import MeshLink, MeshNetwork, MeshNode, MeshNodeACLEntry


class MeshNetworkTable(NetBoxTable):
    name = tables.Column(linkify=True)
    region = columns.ChoiceFieldColumn()
    tags = columns.TagColumn(url_name="plugins:netbox_meshcore:meshnetwork_list")

    class Meta(NetBoxTable.Meta):
        model = MeshNetwork
        fields = (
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
        default_columns = ("name", "region", "frequency", "bandwidth", "spreading_factor", "coding_rate")


class MeshNodeTable(NetBoxTable):
    name = tables.Column(linkify=True)
    role = columns.ChoiceFieldColumn()
    mesh_network = tables.Column(linkify=True)
    tenant = TenantColumn()
    host_device = tables.Column(linkify=True)
    host_vm = tables.Column(linkify=True)
    tags = columns.TagColumn(url_name="plugins:netbox_meshcore:meshnode_list")

    class Meta(NetBoxTable.Meta):
        model = MeshNode
        fields = (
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
        default_columns = ("name", "role", "mesh_network", "tenant", "public_key", "host_device", "host_vm")


class MeshNodeACLEntryTable(NetBoxTable):
    node = tables.Column(linkify=True)
    subject_public_key = tables.Column(linkify=True)
    permission = columns.ChoiceFieldColumn()
    tags = columns.TagColumn(url_name="plugins:netbox_meshcore:meshnodeaclentry_list")

    class Meta(NetBoxTable.Meta):
        model = MeshNodeACLEntry
        fields = ("pk", "id", "node", "subject_public_key", "permission", "tags", "created", "last_updated")
        default_columns = ("node", "subject_public_key", "permission")


class MeshLinkTable(NetBoxTable):
    a = tables.Column(linkify=True)
    b = tables.Column(linkify=True)
    tags = columns.TagColumn(url_name="plugins:netbox_meshcore:meshlink_list")

    class Meta(NetBoxTable.Meta):
        model = MeshLink
        fields = ("pk", "id", "a", "b", "snr", "rssi", "hops", "tags", "created", "last_updated")
        default_columns = ("a", "b", "snr", "rssi", "hops")
