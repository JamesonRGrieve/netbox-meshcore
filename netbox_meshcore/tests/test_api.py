# SPDX-License-Identifier: AGPL-3.0-or-later
"""REST API CRUD tests against a real DB + real API client (no mocks).

Composes the explicit CRUD mixins (no GraphQL type shipped yet). MeshNode create rows use
non-companion roles so the companion host/serial gate does not require a device; MeshLink needs a
distinct (a, b) pair per row (the pair is unique)."""

from __future__ import annotations

import unittest
from decimal import Decimal
from typing import Any, ClassVar

from django.db.models import Model
from tenancy.models import Tenant
from utilities.testing import APIViewTestCases

from netbox_meshcore.choices import MeshACLPermChoices, MeshNodeRoleChoices, MeshRegionChoices
from netbox_meshcore.models import MeshLink, MeshNetwork, MeshNode, MeshNodeACLEntry


class _CRUD(
    APIViewTestCases.GetObjectViewTestCase,
    APIViewTestCases.ListObjectsViewTestCase,
    APIViewTestCases.CreateObjectViewTestCase,
    APIViewTestCases.UpdateObjectViewTestCase,
    APIViewTestCases.DeleteObjectViewTestCase,
):
    # Plugin API views register under the `plugins-api:<app_label>-api` namespace; without this
    # override the test base reverses `<app_label>-api:…` (no `plugins-api` prefix) and every test
    # fails with NoReverseMatch. See utilities/testing/api.py.
    view_namespace: ClassVar[str] = "plugins-api:netbox_meshcore"

    @classmethod
    def setUpClass(cls) -> None:
        if cls is _CRUD:
            raise unittest.SkipTest("abstract API test base")
        super().setUpClass()


def _network(name: str, region: str = MeshRegionChoices.EU_868) -> MeshNetwork:
    return MeshNetwork.objects.create(
        name=name,
        region=region,
        frequency="869.525",
        bandwidth="250",
        spreading_factor=11,
        coding_rate=5,
    )


def _node(net: MeshNetwork, name: str, role: str = MeshNodeRoleChoices.CLIENT) -> MeshNode:
    return MeshNode.objects.create(name=name, role=role, public_key=f"pk-{name}", mesh_network=net, tx_power=17)


class MeshNetworkAPITest(_CRUD):
    create_data: ClassVar[list[dict[str, Any]]]

    model: type[Model] = MeshNetwork
    brief_fields: ClassVar[Any] = ["display", "id", "name", "region", "url"]
    bulk_update_data: ClassVar[Any] = {"description": "updated"}

    @classmethod
    def setUpTestData(cls) -> None:
        for i in range(3):
            _network(f"exist-{i}")
        cls.create_data = [
            {
                "name": "eu",
                "region": "EU_868",
                "frequency": Decimal("869.525"),
                "bandwidth": Decimal(250),
                "spreading_factor": 11,
                "coding_rate": 5,
            },
            {
                "name": "us",
                "region": "US_915",
                "frequency": Decimal("906.875"),
                "bandwidth": Decimal(500),
                "spreading_factor": 10,
                "coding_rate": 6,
            },
            {
                "name": "au",
                "region": "AU_915",
                "frequency": Decimal("915.000"),
                "bandwidth": Decimal(125),
                "spreading_factor": 12,
                "coding_rate": 8,
            },
        ]


class MeshNodeAPITest(_CRUD):
    tenant: Tenant
    create_data: ClassVar[list[dict[str, Any]]]

    model: type[Model] = MeshNode
    brief_fields: ClassVar[Any] = ["display", "id", "name", "public_key", "role", "url"]
    bulk_update_data: ClassVar[Any] = {"tx_power": 20}

    @classmethod
    def setUpTestData(cls) -> None:
        net = _network("node-net")
        cls.tenant = Tenant.objects.create(name="Michael Clapham", slug="michael-clapham")
        for i in range(3):
            _node(net, f"exist-{i}")
        cls.create_data = [
            {
                "name": "k1",
                "role": "client",
                "public_key": "pk-k1",
                "mesh_network": net.pk,
                "tx_power": 17,
                "tenant": cls.tenant.pk,
            },
            {
                "name": "k2",
                "role": "repeater",
                "public_key": "pk-k2",
                "mesh_network": net.pk,
                "tx_power": 20,
                "repeat": True,
                "loop_detect": "strict",
                "duty_cycle": 10,
                "flood_max": 32,
                "tx_delay": Decimal("12.50"),
                "owner_info": "operator",
                "gps_enabled": True,
                "home_region": "home",
            },
            {
                "name": "k3",
                "role": "room_server",
                "public_key": "pk-k3",
                "mesh_network": net.pk,
                "tx_power": 14,
                "admin_password_ref": "meshcore/node/k3/admin",
                "path_hash_mode": 2,
                "multi_acks": True,
                "adc_multiplier": Decimal("6.1234"),
                "gps_advert_policy": "prefs",
            },
        ]

    def test_tenant_create_patch_and_nested_response(self) -> None:
        net = MeshNetwork.objects.get(name="node-net")
        node = _node(net, "tenant-me", role=MeshNodeRoleChoices.CLIENT)
        self.add_permissions("netbox_meshcore.view_meshnode", "netbox_meshcore.change_meshnode")
        url = self._get_detail_url(node)
        response = self.client.patch(url, {"tenant": self.tenant.pk}, format="json", **self.header)
        self.assertHttpStatus(response, 200)
        node.refresh_from_db()
        self.assertEqual(node.tenant, self.tenant)
        # tenant is a nested brief serializer in the response body
        self.assertEqual(response.data["tenant"]["id"], self.tenant.pk)
        self.assertEqual(response.data["tenant"]["slug"], self.tenant.slug)

    def test_patch_new_config_fields(self) -> None:
        node = _node(MeshNetwork.objects.get(name="node-net"), "patch-me", role=MeshNodeRoleChoices.REPEATER)
        self.add_permissions("netbox_meshcore.change_meshnode")
        url = self._get_detail_url(node)
        payload = {
            "repeat": True,
            "loop_detect": "moderate",
            "flood_advert_interval": 24,
            "allow_read_only": False,
            "rx_boosted_gain": True,
            "duty_cycle": 25,
        }
        response = self.client.patch(url, payload, format="json", **self.header)
        self.assertHttpStatus(response, 200)
        node.refresh_from_db()
        self.assertTrue(node.repeat)
        self.assertEqual(node.loop_detect, "moderate")
        self.assertEqual(node.flood_advert_interval, 24)
        self.assertFalse(node.allow_read_only)
        self.assertTrue(node.rx_boosted_gain)
        self.assertEqual(node.duty_cycle, 25)


class MeshNodeACLEntryAPITest(_CRUD):
    create_data: ClassVar[list[dict[str, Any]]]

    model: type[Model] = MeshNodeACLEntry
    brief_fields: ClassVar[Any] = ["display", "id", "node", "permission", "subject_public_key", "url"]
    bulk_update_data: ClassVar[Any] = {"permission": MeshACLPermChoices.ADMIN}

    @classmethod
    def setUpTestData(cls) -> None:
        net = _network("acl-net")
        node = _node(net, "acl-node", role=MeshNodeRoleChoices.REPEATER)
        for i in range(3):
            MeshNodeACLEntry.objects.create(
                node=node, subject_public_key=f"exist-{i}", permission=MeshACLPermChoices.READ_ONLY
            )
        cls.create_data = [
            {"node": node.pk, "subject_public_key": "new-0", "permission": "guest"},
            {"node": node.pk, "subject_public_key": "new-1", "permission": "read_write"},
            {"node": node.pk, "subject_public_key": "new-2", "permission": "admin"},
        ]


class MeshLinkAPITest(_CRUD):
    create_data: ClassVar[list[dict[str, Any]]]

    model: type[Model] = MeshLink
    brief_fields: ClassVar[Any] = ["a", "b", "display", "id", "url"]
    bulk_update_data: ClassVar[Any] = {"hops": 2}

    @classmethod
    def setUpTestData(cls) -> None:
        net = _network("link-net")
        # nodes: e0..e5 back existing links, n0..n5 back the create rows
        existing = [_node(net, f"e{i}") for i in range(6)]
        MeshLink.objects.bulk_create(
            [
                MeshLink(a=existing[0], b=existing[1], snr="7.50", rssi=-90, hops=1),
                MeshLink(a=existing[2], b=existing[3], snr="3.00"),
                MeshLink(a=existing[4], b=existing[5], hops=3),
            ]
        )
        news = [_node(net, f"n{i}") for i in range(6)]
        cls.create_data = [
            {"a": news[0].pk, "b": news[1].pk, "snr": Decimal("5.25"), "rssi": -100, "hops": 2},
            {"a": news[2].pk, "b": news[3].pk, "hops": 1},
            {"a": news[4].pk, "b": news[5].pk, "snr": Decimal("1.00")},
        ]
