# SPDX-License-Identifier: AGPL-3.0-or-later
from dcim.api.serializers import DeviceSerializer
from netbox.api.serializers import NetBoxModelSerializer
from rest_framework import serializers
from virtualization.api.serializers import VirtualMachineSerializer

from ..models import MeshLink, MeshNetwork, MeshNode


class MeshNetworkSerializer(NetBoxModelSerializer):
    url = serializers.HyperlinkedIdentityField(view_name="plugins-api:netbox_meshcore-api:meshnetwork-detail")

    class Meta:
        model = MeshNetwork
        fields = [
            "id", "url", "display", "name", "region", "frequency", "bandwidth", "spreading_factor",
            "coding_rate", "description", "tags", "custom_fields", "created", "last_updated",
        ]
        brief_fields = ["id", "url", "display", "name", "region"]


class MeshNodeSerializer(NetBoxModelSerializer):
    url = serializers.HyperlinkedIdentityField(view_name="plugins-api:netbox_meshcore-api:meshnode-detail")
    mesh_network = MeshNetworkSerializer(nested=True)
    host_device = DeviceSerializer(nested=True, required=False, allow_null=True)
    host_vm = VirtualMachineSerializer(nested=True, required=False, allow_null=True)

    class Meta:
        model = MeshNode
        fields = [
            "id", "url", "display", "name", "role", "public_key", "mesh_network", "tx_power",
            "advert_interval", "admin_password_ref", "guest_password_ref", "latitude", "longitude",
            "host_device", "host_vm", "serial_device", "baud",
            "tags", "custom_fields", "created", "last_updated",
        ]
        brief_fields = ["id", "url", "display", "name", "role", "public_key"]


class MeshLinkSerializer(NetBoxModelSerializer):
    url = serializers.HyperlinkedIdentityField(view_name="plugins-api:netbox_meshcore-api:meshlink-detail")
    a = MeshNodeSerializer(nested=True)
    b = MeshNodeSerializer(nested=True)

    class Meta:
        model = MeshLink
        fields = [
            "id", "url", "display", "a", "b", "snr", "rssi", "hops",
            "tags", "custom_fields", "created", "last_updated",
        ]
        brief_fields = ["id", "url", "display", "a", "b"]
