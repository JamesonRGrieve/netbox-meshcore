# SPDX-License-Identifier: AGPL-3.0-or-later
from dcim.models import Device
from django import forms
from netbox.forms import NetBoxModelFilterSetForm, NetBoxModelForm
from utilities.forms.fields import DynamicModelChoiceField, DynamicModelMultipleChoiceField, TagFilterField
from utilities.forms.rendering import FieldSet
from virtualization.models import VirtualMachine

from .choices import MeshNodeRoleChoices, MeshRegionChoices
from .models import MeshLink, MeshNetwork, MeshNode


class MeshNetworkForm(NetBoxModelForm):
    fieldsets = (
        FieldSet("name", "region", "description", name="Network"),
        FieldSet("frequency", "bandwidth", "spreading_factor", "coding_rate", name="Radio plan"),
    )

    class Meta:
        model = MeshNetwork
        fields = ["name", "region", "frequency", "bandwidth", "spreading_factor", "coding_rate",
                  "description", "tags"]


class MeshNodeForm(NetBoxModelForm):
    mesh_network = DynamicModelChoiceField(queryset=MeshNetwork.objects.all())
    host_device = DynamicModelChoiceField(queryset=Device.objects.all(), required=False)
    host_vm = DynamicModelChoiceField(queryset=VirtualMachine.objects.all(), required=False)

    fieldsets = (
        FieldSet("name", "role", "public_key", "mesh_network", name="Node"),
        FieldSet("tx_power", "advert_interval", "latitude", "longitude", name="Radio / position"),
        FieldSet("host_device", "host_vm", "serial_device", "baud", name="Companion gateway host"),
        FieldSet("admin_password_ref", "guest_password_ref", name="Credentials (OpenBao refs)"),
    )

    class Meta:
        model = MeshNode
        fields = ["name", "role", "public_key", "mesh_network", "tx_power", "advert_interval",
                  "admin_password_ref", "guest_password_ref", "latitude", "longitude",
                  "host_device", "host_vm", "serial_device", "baud", "tags"]


class MeshLinkForm(NetBoxModelForm):
    a = DynamicModelChoiceField(queryset=MeshNode.objects.all())
    b = DynamicModelChoiceField(queryset=MeshNode.objects.all())

    fieldsets = (FieldSet("a", "b", "snr", "rssi", "hops", name="Observed link"),)

    class Meta:
        model = MeshLink
        fields = ["a", "b", "snr", "rssi", "hops", "tags"]


class MeshNetworkFilterForm(NetBoxModelFilterSetForm):
    model = MeshNetwork
    region = forms.MultipleChoiceField(choices=MeshRegionChoices, required=False)
    tag = TagFilterField(MeshNetwork)


class MeshNodeFilterForm(NetBoxModelFilterSetForm):
    model = MeshNode
    role = forms.MultipleChoiceField(choices=MeshNodeRoleChoices, required=False)
    region = forms.MultipleChoiceField(choices=MeshRegionChoices, required=False)
    mesh_network_id = DynamicModelMultipleChoiceField(
        queryset=MeshNetwork.objects.all(), required=False, label="Mesh network"
    )
    tag = TagFilterField(MeshNode)


class MeshLinkFilterForm(NetBoxModelFilterSetForm):
    model = MeshLink
    a_id = DynamicModelMultipleChoiceField(queryset=MeshNode.objects.all(), required=False, label="Node A")
    b_id = DynamicModelMultipleChoiceField(queryset=MeshNode.objects.all(), required=False, label="Node B")
    tag = TagFilterField(MeshLink)
