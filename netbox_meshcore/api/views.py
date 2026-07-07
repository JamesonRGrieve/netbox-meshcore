# SPDX-License-Identifier: AGPL-3.0-or-later
from netbox.api.viewsets import NetBoxModelViewSet

from .. import filtersets
from ..models import MeshLink, MeshNetwork, MeshNode
from .serializers import MeshLinkSerializer, MeshNetworkSerializer, MeshNodeSerializer


class MeshNetworkViewSet(NetBoxModelViewSet):
    queryset = MeshNetwork.objects.prefetch_related("tags")
    serializer_class = MeshNetworkSerializer
    filterset_class = filtersets.MeshNetworkFilterSet


class MeshNodeViewSet(NetBoxModelViewSet):
    queryset = MeshNode.objects.prefetch_related("mesh_network", "host_device", "host_vm", "tags")
    serializer_class = MeshNodeSerializer
    filterset_class = filtersets.MeshNodeFilterSet


class MeshLinkViewSet(NetBoxModelViewSet):
    queryset = MeshLink.objects.prefetch_related("a", "b", "tags")
    serializer_class = MeshLinkSerializer
    filterset_class = filtersets.MeshLinkFilterSet
