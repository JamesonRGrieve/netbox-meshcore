# SPDX-License-Identifier: AGPL-3.0-or-later
from __future__ import annotations

from dcim.models import Device
from django import forms
from netbox.forms import NetBoxModelFilterSetForm, NetBoxModelForm
from tenancy.forms import TenancyFilterForm, TenancyForm
from utilities.forms.fields import DynamicModelChoiceField, DynamicModelMultipleChoiceField, TagFilterField
from utilities.forms.rendering import FieldSet
from virtualization.models import VirtualMachine

from .choices import MeshACLPermChoices, MeshNodeRoleChoices, MeshRegionChoices
from .models import MeshLink, MeshNetwork, MeshNode, MeshNodeACLEntry

# The repeater / room-server declarative config fields (all nullable/blank = unmanaged → inherit).
_MESHNODE_CONFIG_FIELDS = [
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
]


class MeshNetworkForm(NetBoxModelForm):
    fieldsets: tuple[FieldSet, ...] = (
        FieldSet("name", "region", "description", name="Network"),
        FieldSet("frequency", "bandwidth", "spreading_factor", "coding_rate", name="Radio plan"),
    )

    class Meta:
        model: type[MeshNetwork] = MeshNetwork
        fields: tuple[str, ...] = (
            "name",
            "region",
            "frequency",
            "bandwidth",
            "spreading_factor",
            "coding_rate",
            "description",
            "tags",
        )


class MeshNodeForm(TenancyForm, NetBoxModelForm):
    mesh_network: DynamicModelChoiceField = DynamicModelChoiceField(queryset=MeshNetwork.objects.all())
    host_device: DynamicModelChoiceField = DynamicModelChoiceField(queryset=Device.objects.all(), required=False)
    host_vm: DynamicModelChoiceField = DynamicModelChoiceField(queryset=VirtualMachine.objects.all(), required=False)

    fieldsets: tuple[FieldSet, ...] = (
        FieldSet("name", "role", "public_key", "mesh_network", name="Node"),
        FieldSet("tenant_group", "tenant", name="Tenancy"),
        FieldSet("tx_power", "advert_interval", "latitude", "longitude", name="Radio / position"),
        FieldSet("host_device", "host_vm", "serial_device", "baud", name="Companion gateway host"),
        FieldSet("admin_password_ref", "guest_password_ref", name="Credentials (OpenBao refs)"),
        FieldSet(*_MESHNODE_CONFIG_FIELDS, name="Repeater / room-server config"),
    )

    class Meta:
        model: type[MeshNode] = MeshNode
        fields: tuple[str, ...] = (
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
            *_MESHNODE_CONFIG_FIELDS,
            "tags",
        )


class MeshNodeACLEntryForm(NetBoxModelForm):
    node: DynamicModelChoiceField = DynamicModelChoiceField(queryset=MeshNode.objects.all())

    fieldsets: tuple[FieldSet, ...] = (FieldSet("node", "subject_public_key", "permission", name="ACL entry"),)

    class Meta:
        model: type[MeshNodeACLEntry] = MeshNodeACLEntry
        fields: tuple[str, ...] = ("node", "subject_public_key", "permission", "tags")


class MeshLinkForm(NetBoxModelForm):
    a: DynamicModelChoiceField = DynamicModelChoiceField(queryset=MeshNode.objects.all())
    b: DynamicModelChoiceField = DynamicModelChoiceField(queryset=MeshNode.objects.all())

    fieldsets: tuple[FieldSet, ...] = (FieldSet("a", "b", "snr", "rssi", "hops", name="Observed link"),)

    class Meta:
        model: type[MeshLink] = MeshLink
        fields: tuple[str, ...] = ("a", "b", "snr", "rssi", "hops", "tags")


class MeshNetworkFilterForm(NetBoxModelFilterSetForm):
    model = MeshNetwork
    region: forms.MultipleChoiceField = forms.MultipleChoiceField(choices=MeshRegionChoices, required=False)
    tag: TagFilterField = TagFilterField(MeshNetwork)


class MeshNodeFilterForm(TenancyFilterForm, NetBoxModelFilterSetForm):
    model = MeshNode
    role: forms.MultipleChoiceField = forms.MultipleChoiceField(choices=MeshNodeRoleChoices, required=False)
    region: forms.MultipleChoiceField = forms.MultipleChoiceField(choices=MeshRegionChoices, required=False)
    mesh_network_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=MeshNetwork.objects.all(), required=False, label="Mesh network"
    )
    tag: TagFilterField = TagFilterField(MeshNode)


class MeshNodeACLEntryFilterForm(NetBoxModelFilterSetForm):
    model = MeshNodeACLEntry
    node_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=MeshNode.objects.all(), required=False, label="Node"
    )
    permission: forms.MultipleChoiceField = forms.MultipleChoiceField(choices=MeshACLPermChoices, required=False)
    tag: TagFilterField = TagFilterField(MeshNodeACLEntry)


class MeshLinkFilterForm(NetBoxModelFilterSetForm):
    model = MeshLink
    a_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=MeshNode.objects.all(), required=False, label="Node A"
    )
    b_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=MeshNode.objects.all(), required=False, label="Node B"
    )
    tag: TagFilterField = TagFilterField(MeshLink)
