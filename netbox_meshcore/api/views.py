# SPDX-License-Identifier: AGPL-3.0-or-later
from netbox.api.viewsets import NetBoxModelViewSet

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
    serializer_class = MeshNetworkSerializer
    filterset_class = filtersets.MeshNetworkFilterSet


class MeshNodeViewSet(NetBoxModelViewSet):
    queryset = MeshNode.objects.prefetch_related("mesh_network", "host_device", "host_vm", "tags")
    serializer_class = MeshNodeSerializer
    filterset_class = filtersets.MeshNodeFilterSet


class MeshNodeACLEntryViewSet(NetBoxModelViewSet):
    queryset = MeshNodeACLEntry.objects.prefetch_related("node", "tags")
    serializer_class = MeshNodeACLEntrySerializer
    filterset_class = filtersets.MeshNodeACLEntryFilterSet


class MeshLinkViewSet(NetBoxModelViewSet):
    queryset = MeshLink.objects.prefetch_related("a", "b", "tags")
    serializer_class = MeshLinkSerializer
    filterset_class = filtersets.MeshLinkFilterSet
