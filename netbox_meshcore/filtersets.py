# SPDX-License-Identifier: AGPL-3.0-or-later
from __future__ import annotations

from typing import TYPE_CHECKING

import django_filters
from django.db.models import Q
from netbox.filtersets import NetBoxModelFilterSet
from tenancy.filtersets import TenancyFilterSet

from .choices import (
    MeshACLPermChoices,
    MeshLoopDetectChoices,
    MeshNodeRoleChoices,
    MeshRegionChoices,
)
from .models import MeshLink, MeshNetwork, MeshNode, MeshNodeACLEntry

if TYPE_CHECKING:
    from django.db.models import QuerySet

# Explicit FK filters: django-filter does NOT derive `<fk>_id` from a bare FK in Meta.fields, so a
# `?mesh_network_id=` would be silently ignored. NetBox convention is `<fk>_id` (by PK) + `<fk>`
# (by name).


class MeshNetworkFilterSet(NetBoxModelFilterSet):
    region: django_filters.MultipleChoiceFilter = django_filters.MultipleChoiceFilter(choices=MeshRegionChoices)

    class Meta:
        model: type[MeshNetwork] = MeshNetwork
        fields: tuple[str, ...] = ("id", "name", "frequency", "bandwidth", "spreading_factor", "coding_rate")

    def search(self, queryset: QuerySet[MeshNetwork], name: str, value: str) -> QuerySet[MeshNetwork]:
        return queryset.filter(Q(name__icontains=value) | Q(description__icontains=value))


class MeshNodeFilterSet(TenancyFilterSet, NetBoxModelFilterSet):
    role: django_filters.MultipleChoiceFilter = django_filters.MultipleChoiceFilter(choices=MeshNodeRoleChoices)
    mesh_network_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="mesh_network", queryset=MeshNetwork.objects.all(), label="Mesh network (ID)"
    )
    mesh_network: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="mesh_network__name",
        to_field_name="name",
        queryset=MeshNetwork.objects.all(),
        label="Mesh network (name)",
    )
    region: django_filters.MultipleChoiceFilter = django_filters.MultipleChoiceFilter(
        field_name="mesh_network__region", choices=MeshRegionChoices, label="Region"
    )
    loop_detect: django_filters.MultipleChoiceFilter = django_filters.MultipleChoiceFilter(
        choices=MeshLoopDetectChoices
    )

    class Meta:
        model: type[MeshNode] = MeshNode
        fields: tuple[str, ...] = (
            "id",
            "name",
            "public_key",
            "tx_power",
            "advert_interval",
            "serial_device",
            "baud",
            "repeat",
            "allow_read_only",
            "rx_boosted_gain",
            "path_hash_mode",
            "duty_cycle",
            "power_saving",
            "gps_enabled",
            "home_region",
        )

    def search(self, queryset: QuerySet[MeshNode], name: str, value: str) -> QuerySet[MeshNode]:
        return queryset.filter(
            Q(name__icontains=value)
            | Q(public_key__icontains=value)
            | Q(serial_device__icontains=value)
            | Q(mesh_network__name__icontains=value)
        )


class MeshNodeACLEntryFilterSet(NetBoxModelFilterSet):
    node_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="node", queryset=MeshNode.objects.all(), label="Node (ID)"
    )
    permission: django_filters.MultipleChoiceFilter = django_filters.MultipleChoiceFilter(choices=MeshACLPermChoices)

    class Meta:
        model: type[MeshNodeACLEntry] = MeshNodeACLEntry
        fields: tuple[str, ...] = ("id", "subject_public_key")

    def search(self, queryset: QuerySet[MeshNodeACLEntry], name: str, value: str) -> QuerySet[MeshNodeACLEntry]:
        return queryset.filter(Q(subject_public_key__icontains=value) | Q(node__name__icontains=value))


class MeshLinkFilterSet(NetBoxModelFilterSet):
    a_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="a", queryset=MeshNode.objects.all(), label="Node A (ID)"
    )
    b_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="b", queryset=MeshNode.objects.all(), label="Node B (ID)"
    )

    class Meta:
        model: type[MeshLink] = MeshLink
        fields: tuple[str, ...] = ("id", "snr", "rssi", "hops")

    def search(self, queryset: QuerySet[MeshLink], name: str, value: str) -> QuerySet[MeshLink]:
        return queryset.filter(Q(a__name__icontains=value) | Q(b__name__icontains=value))
