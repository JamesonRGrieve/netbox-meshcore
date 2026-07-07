# SPDX-License-Identifier: AGPL-3.0-or-later
"""REST API CRUD tests against a real DB + real API client (no mocks).

Composes the explicit CRUD mixins (no GraphQL type shipped yet). MeshNode create rows use
non-companion roles so the companion host/serial gate does not require a device; MeshLink needs a
distinct (a, b) pair per row (the pair is unique)."""
from utilities.testing import APIViewTestCases

from netbox_meshcore.choices import MeshNodeRoleChoices, MeshRegionChoices
from netbox_meshcore.models import MeshLink, MeshNetwork, MeshNode


class _CRUD(
    APIViewTestCases.GetObjectViewTestCase,
    APIViewTestCases.ListObjectsViewTestCase,
    APIViewTestCases.CreateObjectViewTestCase,
    APIViewTestCases.UpdateObjectViewTestCase,
    APIViewTestCases.DeleteObjectViewTestCase,
):
    pass


def _network(name, region=MeshRegionChoices.EU_868):
    return MeshNetwork.objects.create(
        name=name, region=region, frequency="869.525", bandwidth="250",
        spreading_factor=11, coding_rate=5,
    )


def _node(net, name, role=MeshNodeRoleChoices.CLIENT):
    return MeshNode.objects.create(
        name=name, role=role, public_key=f"pk-{name}", mesh_network=net, tx_power=17
    )


class MeshNetworkAPITest(_CRUD):
    model = MeshNetwork
    brief_fields = ["display", "id", "name", "region", "url"]
    bulk_update_data = {"description": "updated"}

    @classmethod
    def setUpTestData(cls):
        for i in range(3):
            _network(f"exist-{i}")
        cls.create_data = [
            {"name": "eu", "region": "EU_868", "frequency": "869.525", "bandwidth": "250", "spreading_factor": 11, "coding_rate": 5},
            {"name": "us", "region": "US_915", "frequency": "906.875", "bandwidth": "500", "spreading_factor": 10, "coding_rate": 6},
            {"name": "au", "region": "AU_915", "frequency": "915.000", "bandwidth": "125", "spreading_factor": 12, "coding_rate": 8},
        ]


class MeshNodeAPITest(_CRUD):
    model = MeshNode
    brief_fields = ["display", "id", "name", "public_key", "role", "url"]
    bulk_update_data = {"tx_power": 20}

    @classmethod
    def setUpTestData(cls):
        net = _network("node-net")
        for i in range(3):
            _node(net, f"exist-{i}")
        cls.create_data = [
            {"name": "k1", "role": "client", "public_key": "pk-k1", "mesh_network": net.pk, "tx_power": 17},
            {"name": "k2", "role": "repeater", "public_key": "pk-k2", "mesh_network": net.pk, "tx_power": 20},
            {"name": "k3", "role": "room_server", "public_key": "pk-k3", "mesh_network": net.pk, "tx_power": 14,
             "admin_password_ref": "meshcore/node/k3/admin"},
        ]


class MeshLinkAPITest(_CRUD):
    model = MeshLink
    brief_fields = ["a", "b", "display", "id", "url"]
    bulk_update_data = {"hops": 2}

    @classmethod
    def setUpTestData(cls):
        net = _network("link-net")
        # nodes: e0..e5 back existing links, n0..n5 back the create rows
        existing = [_node(net, f"e{i}") for i in range(6)]
        MeshLink.objects.bulk_create([
            MeshLink(a=existing[0], b=existing[1], snr="7.50", rssi=-90, hops=1),
            MeshLink(a=existing[2], b=existing[3], snr="3.00"),
            MeshLink(a=existing[4], b=existing[5], hops=3),
        ])
        news = [_node(net, f"n{i}") for i in range(6)]
        cls.create_data = [
            {"a": news[0].pk, "b": news[1].pk, "snr": "5.25", "rssi": -100, "hops": 2},
            {"a": news[2].pk, "b": news[3].pk, "hops": 1},
            {"a": news[4].pk, "b": news[5].pk, "snr": "1.00"},
        ]
