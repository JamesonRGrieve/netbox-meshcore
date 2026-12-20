# SPDX-License-Identifier: AGPL-3.0-or-later
"""FilterSet tests against a real DB (no mocks): choice filters, FK-id scoping, region-through-node,
and search()."""

from __future__ import annotations

from typing import TYPE_CHECKING

from django.test import TestCase
from tenancy.models import Tenant

from netbox_meshcore.choices import (
    MeshACLPermChoices,
    MeshLoopDetectChoices,
    MeshNodeRoleChoices,
    MeshRegionChoices,
)
from netbox_meshcore.filtersets import (
    MeshLinkFilterSet,
    MeshNetworkFilterSet,
    MeshNodeACLEntryFilterSet,
    MeshNodeFilterSet,
)
from netbox_meshcore.models import MeshLink, MeshNetwork, MeshNode, MeshNodeACLEntry

if TYPE_CHECKING:
    from utilities.querysets import RestrictedQuerySet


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


class MeshNetworkFilterSetTest(TestCase):
    eu: MeshNetwork
    us: MeshNetwork

    queryset: RestrictedQuerySet[MeshNetwork, MeshNetwork] = MeshNetwork.objects.all()

    @classmethod
    def setUpTestData(cls) -> None:
        cls.eu = _network("eu-net", MeshRegionChoices.EU_868)
        cls.us = _network("us-net", MeshRegionChoices.US_915)

    def test_region(self) -> None:
        self.assertEqual(MeshNetworkFilterSet({"region": [MeshRegionChoices.US_915]}, self.queryset).qs.count(), 1)

    def test_search(self) -> None:
        self.assertEqual(MeshNetworkFilterSet({"q": "eu-net"}, self.queryset).qs.count(), 1)


class MeshNodeFilterSetTest(TestCase):
    eu: MeshNetwork
    us: MeshNetwork
    operator: Tenant
    customer: Tenant
    c1: MeshNode
    c2: MeshNode
    c3: MeshNode

    @classmethod
    def setUpTestData(cls) -> None:
        cls.eu = _network("n-eu", MeshRegionChoices.EU_868)
        cls.us = _network("n-us", MeshRegionChoices.US_915)
        cls.operator = Tenant.objects.create(name="Operator", slug="operator")
        cls.customer = Tenant.objects.create(name="Michael Clapham", slug="michael-clapham")
        cls.c1 = _node(cls.eu, "companion-ish", role=MeshNodeRoleChoices.REPEATER)
        cls.c2 = _node(cls.eu, "client-a", role=MeshNodeRoleChoices.CLIENT)
        cls.c3 = _node(cls.us, "client-b", role=MeshNodeRoleChoices.CLIENT)
        MeshNode.objects.filter(pk=cls.c1.pk).update(tenant=cls.operator)
        MeshNode.objects.filter(pk__in=[cls.c2.pk, cls.c3.pk]).update(tenant=cls.customer)

    def test_role(self) -> None:
        qs = MeshNode.objects.all()
        self.assertEqual(MeshNodeFilterSet({"role": [MeshNodeRoleChoices.CLIENT]}, qs).qs.count(), 2)

    def test_mesh_network_id_scope(self) -> None:
        qs = MeshNode.objects.all()
        self.assertEqual(MeshNodeFilterSet({"mesh_network_id": [self.eu.pk]}, qs).qs.count(), 2)

    def test_region_through_network(self) -> None:
        qs = MeshNode.objects.all()
        self.assertEqual(MeshNodeFilterSet({"region": [MeshRegionChoices.US_915]}, qs).qs.count(), 1)

    def test_public_key_search(self) -> None:
        qs = MeshNode.objects.all()
        self.assertEqual(MeshNodeFilterSet({"q": "pk-client-b"}, qs).qs.count(), 1)

    def test_loop_detect_filter(self) -> None:
        MeshNode.objects.filter(pk=self.c1.pk).update(loop_detect=MeshLoopDetectChoices.STRICT)
        qs = MeshNode.objects.all()
        self.assertEqual(MeshNodeFilterSet({"loop_detect": [MeshLoopDetectChoices.STRICT]}, qs).qs.count(), 1)

    def test_tenant_id_scope(self) -> None:
        qs = MeshNode.objects.all()
        self.assertEqual(MeshNodeFilterSet({"tenant_id": [self.customer.pk]}, qs).qs.count(), 2)

    def test_tenant_slug_filter(self) -> None:
        qs = MeshNode.objects.all()
        self.assertEqual(MeshNodeFilterSet({"tenant": [self.operator.slug]}, qs).qs.count(), 1)


class MeshNodeACLEntryFilterSetTest(TestCase):
    net: MeshNetwork
    n1: MeshNode
    n2: MeshNode

    @classmethod
    def setUpTestData(cls) -> None:
        cls.net = _network("acl-net")
        cls.n1 = _node(cls.net, "acl-n1", role=MeshNodeRoleChoices.REPEATER)
        cls.n2 = _node(cls.net, "acl-n2", role=MeshNodeRoleChoices.REPEATER)
        MeshNodeACLEntry.objects.create(
            node=cls.n1, subject_public_key="alpha-key", permission=MeshACLPermChoices.ADMIN
        )
        MeshNodeACLEntry.objects.create(
            node=cls.n1, subject_public_key="beta-key", permission=MeshACLPermChoices.READ_ONLY
        )
        MeshNodeACLEntry.objects.create(
            node=cls.n2, subject_public_key="gamma-key", permission=MeshACLPermChoices.READ_ONLY
        )

    def test_node_id_scope(self) -> None:
        qs = MeshNodeACLEntry.objects.all()
        self.assertEqual(MeshNodeACLEntryFilterSet({"node_id": [self.n1.pk]}, qs).qs.count(), 2)

    def test_permission_filter(self) -> None:
        qs = MeshNodeACLEntry.objects.all()
        self.assertEqual(MeshNodeACLEntryFilterSet({"permission": [MeshACLPermChoices.READ_ONLY]}, qs).qs.count(), 2)

    def test_subject_public_key_filter(self) -> None:
        qs = MeshNodeACLEntry.objects.all()
        self.assertEqual(MeshNodeACLEntryFilterSet({"subject_public_key": ["alpha-key"]}, qs).qs.count(), 1)

    def test_search(self) -> None:
        qs = MeshNodeACLEntry.objects.all()
        self.assertEqual(MeshNodeACLEntryFilterSet({"q": "gamma"}, qs).qs.count(), 1)


class MeshLinkFilterSetTest(TestCase):
    net: MeshNetwork
    a: MeshNode
    b: MeshNode
    c: MeshNode

    @classmethod
    def setUpTestData(cls) -> None:
        cls.net = _network("l-net")
        cls.a = _node(cls.net, "la")
        cls.b = _node(cls.net, "lb")
        cls.c = _node(cls.net, "lc")
        MeshLink.objects.create(a=cls.a, b=cls.b, snr="7.50")
        MeshLink.objects.create(a=cls.a, b=cls.c, snr="3.00")

    def test_a_id_scope(self) -> None:
        qs = MeshLink.objects.all()
        self.assertEqual(MeshLinkFilterSet({"a_id": [self.a.pk]}, qs).qs.count(), 2)

    def test_b_id_scope(self) -> None:
        qs = MeshLink.objects.all()
        self.assertEqual(MeshLinkFilterSet({"b_id": [self.c.pk]}, qs).qs.count(), 1)

    def test_search(self) -> None:
        qs = MeshLink.objects.all()
        self.assertEqual(MeshLinkFilterSet({"q": "lc"}, qs).qs.count(), 1)
