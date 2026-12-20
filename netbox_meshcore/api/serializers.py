# SPDX-License-Identifier: AGPL-3.0-or-later
from __future__ import annotations

from typing import Any

from dcim.api.serializers import DeviceSerializer
from netbox.api.serializers import NetBoxModelSerializer
from rest_framework import serializers
from tenancy.api.serializers import TenantSerializer
from virtualization.api.serializers import VirtualMachineSerializer

from ..models import MeshLink, MeshNetwork, MeshNode, MeshNodeACLEntry


class MeshNetworkSerializer(NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(view_name="plugins-api:netbox_meshcore-api:meshnetwork-detail")

    class Meta:
        model: type[MeshNetwork] = MeshNetwork
        fields: tuple[str, ...] = (
            "id",
            "url",
            "display",
            "name",
            "region",
            "frequency",
            "bandwidth",
            "spreading_factor",
            "coding_rate",
            "description",
            "tags",
            "custom_fields",
            "created",
            "last_updated",
        )
        brief_fields: tuple[str, ...] = ("id", "url", "display", "name", "region")


class MeshNodeSerializer(NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(view_name="plugins-api:netbox_meshcore-api:meshnode-detail")
    mesh_network: MeshNetworkSerializer = MeshNetworkSerializer(nested=True)
    tenant: TenantSerializer = TenantSerializer(nested=True, required=False, allow_null=True)
    host_device: DeviceSerializer = DeviceSerializer(nested=True, required=False, allow_null=True)
    host_vm: VirtualMachineSerializer = VirtualMachineSerializer(nested=True, required=False, allow_null=True)

    class Meta:
        model: type[MeshNode] = MeshNode
        fields: tuple[str, ...] = (
            "id",
            "url",
            "display",
            "name",
            "role",
            "public_key",
            "mesh_network",
            "tenant",
            "tx_power",
            "advert_interval",
            "admin_password_ref",
            "guest_password_ref",
            "latitude",
            "longitude",
            "host_device",
            "host_vm",
            "serial_device",
            "baud",
            "owner_info",
            "repeat",
            "flood_advert_interval",
            "allow_read_only",
            "rx_boosted_gain",
            "path_hash_mode",
            "loop_detect",
            "tx_delay",
            "direct_tx_delay",
            "rx_delay",
            "duty_cycle",
            "airtime_factor",
            "interference_threshold",
            "agc_reset_interval",
            "multi_acks",
            "flood_max",
            "flood_max_unscoped",
            "flood_max_advert",
            "adc_multiplier",
            "power_saving",
            "gps_enabled",
            "gps_advert_policy",
            "home_region",
            "default_region",
            "tags",
            "custom_fields",
            "created",
            "last_updated",
        )
        brief_fields: tuple[str, ...] = ("id", "url", "display", "name", "role", "public_key")


class MeshNodeACLEntrySerializer(NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(view_name="plugins-api:netbox_meshcore-api:meshnodeaclentry-detail")
    node: MeshNodeSerializer = MeshNodeSerializer(nested=True)

    class Meta:
        model: type[MeshNodeACLEntry] = MeshNodeACLEntry
        fields: tuple[str, ...] = (
            "id",
            "url",
            "display",
            "node",
            "subject_public_key",
            "permission",
            "tags",
            "custom_fields",
            "created",
            "last_updated",
        )
        brief_fields: tuple[str, ...] = ("id", "url", "display", "node", "subject_public_key", "permission")


class MeshLinkSerializer(NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(view_name="plugins-api:netbox_meshcore-api:meshlink-detail")
    a: MeshNodeSerializer = MeshNodeSerializer(nested=True)
    b: MeshNodeSerializer = MeshNodeSerializer(nested=True)

    class Meta:
        model: type[MeshLink] = MeshLink
        fields: tuple[str, ...] = (
            "id",
            "url",
            "display",
            "a",
            "b",
            "snr",
            "rssi",
            "hops",
            "tags",
            "custom_fields",
            "created",
            "last_updated",
        )
        brief_fields: tuple[str, ...] = ("id", "url", "display", "a", "b")
