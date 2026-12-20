# SPDX-License-Identifier: AGPL-3.0-or-later
from __future__ import annotations

from netbox.api.viewsets import NetBoxModelViewSet
from rest_framework.serializers import BaseSerializer

from .. import filtersets
from ..models import MeshLink, MeshNetwork, MeshNode, MeshNodeACLEntry
from .serializers import (
    MeshLinkSerializer,
    MeshNetworkSerializer,
    MeshNodeACLEntrySerializer,
    MeshNodeSerializer,
)


class MeshNetworkViewSet(NetBoxModelViewSet):
    queryset = MeshNetwork.objects.prefetch_related("tags")
    serializer_class: type[BaseSerializer] | None = MeshNetworkSerializer
    filterset_class: type[filtersets.MeshNetworkFilterSet] = filtersets.MeshNetworkFilterSet


class MeshNodeViewSet(NetBoxModelViewSet):
    queryset = MeshNode.objects.prefetch_related("mesh_network", "host_device", "host_vm", "tags")
    serializer_class: type[BaseSerializer] | None = MeshNodeSerializer
    filterset_class: type[filtersets.MeshNodeFilterSet] = filtersets.MeshNodeFilterSet


class MeshNodeACLEntryViewSet(NetBoxModelViewSet):
    queryset = MeshNodeACLEntry.objects.prefetch_related("node", "tags")
    serializer_class: type[BaseSerializer] | None = MeshNodeACLEntrySerializer
    filterset_class: type[filtersets.MeshNodeACLEntryFilterSet] = filtersets.MeshNodeACLEntryFilterSet


class MeshLinkViewSet(NetBoxModelViewSet):
    queryset = MeshLink.objects.prefetch_related("a", "b", "tags")
    serializer_class: type[BaseSerializer] | None = MeshLinkSerializer
    filterset_class: type[filtersets.MeshLinkFilterSet] = filtersets.MeshLinkFilterSet
