# SPDX-License-Identifier: AGPL-3.0-or-later
"""Global search: NetBox's search box finds these records by name first, then by their other text."""

from __future__ import annotations

from netbox.search import SearchIndex

from .models import MeshNetwork, MeshNode, MeshNodeACLEntry


class MeshNetworkIndex(SearchIndex):
    model = MeshNetwork
    fields: tuple[tuple[str, int], ...] = (("name", 100), ("region", 300), ("description", 500))
    display_attrs: tuple[str, ...] = ("description",)


class MeshNodeIndex(SearchIndex):
    model = MeshNode
    fields: tuple[tuple[str, int], ...] = (("name", 100), ("public_key", 150))
    display_attrs: tuple[str, ...] = ()


class MeshNodeACLEntryIndex(SearchIndex):
    model = MeshNodeACLEntry
    fields: tuple[tuple[str, int], ...] = (("subject_public_key", 150),)
    display_attrs: tuple[str, ...] = ()


indexes: tuple[type[SearchIndex], ...] = (
    MeshNetworkIndex,
    MeshNodeIndex,
    MeshNodeACLEntryIndex,
)
