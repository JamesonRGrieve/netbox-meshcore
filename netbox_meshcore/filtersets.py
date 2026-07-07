# SPDX-License-Identifier: AGPL-3.0-or-later
import django_filters
from django.db.models import Q
from netbox.filtersets import NetBoxModelFilterSet

from .choices import MeshNodeRoleChoices, MeshRegionChoices
from .models import MeshLink, MeshNetwork, MeshNode

# Explicit FK filters: django-filter does NOT derive `<fk>_id` from a bare FK in Meta.fields, so a
# `?mesh_network_id=` would be silently ignored. NetBox convention is `<fk>_id` (by PK) + `<fk>`
# (by name).


class MeshNetworkFilterSet(NetBoxModelFilterSet):
    region = django_filters.MultipleChoiceFilter(choices=MeshRegionChoices)

    class Meta:
        model = MeshNetwork
        fields = ["id", "name", "frequency", "bandwidth", "spreading_factor", "coding_rate"]

    def search(self, queryset, name, value):
        return queryset.filter(Q(name__icontains=value) | Q(description__icontains=value))


class MeshNodeFilterSet(NetBoxModelFilterSet):
    role = django_filters.MultipleChoiceFilter(choices=MeshNodeRoleChoices)
    mesh_network_id = django_filters.ModelMultipleChoiceFilter(
        field_name="mesh_network", queryset=MeshNetwork.objects.all(), label="Mesh network (ID)"
    )
    mesh_network = django_filters.ModelMultipleChoiceFilter(
        field_name="mesh_network__name", to_field_name="name",
        queryset=MeshNetwork.objects.all(), label="Mesh network (name)",
    )
    region = django_filters.MultipleChoiceFilter(
        field_name="mesh_network__region", choices=MeshRegionChoices, label="Region"
    )

    class Meta:
        model = MeshNode
        fields = ["id", "name", "public_key", "tx_power", "advert_interval", "serial_device", "baud"]

    def search(self, queryset, name, value):
        return queryset.filter(
            Q(name__icontains=value) | Q(public_key__icontains=value)
            | Q(serial_device__icontains=value) | Q(mesh_network__name__icontains=value)
        )


class MeshLinkFilterSet(NetBoxModelFilterSet):
    a_id = django_filters.ModelMultipleChoiceFilter(
        field_name="a", queryset=MeshNode.objects.all(), label="Node A (ID)"
    )
    b_id = django_filters.ModelMultipleChoiceFilter(
        field_name="b", queryset=MeshNode.objects.all(), label="Node B (ID)"
    )

    class Meta:
        model = MeshLink
        fields = ["id", "snr", "rssi", "hops"]

    def search(self, queryset, name, value):
        return queryset.filter(Q(a__name__icontains=value) | Q(b__name__icontains=value))
