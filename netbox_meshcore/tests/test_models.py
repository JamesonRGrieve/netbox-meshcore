# SPDX-License-Identifier: AGPL-3.0-or-later
"""Model tests against a real DB (no mocks): creation, str, clean() rules, constraints, cascades.

Covers MeshNetwork (str/unique), MeshNode (role, unique public_key, companion host/serial gating,
non-companion forbidding host/serial, OpenBao-ref validation), and MeshLink (unique (a,b),
self-link rejection, cascade on node delete)."""

from typing import Any

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models.deletion import ProtectedError
from django.db.utils import IntegrityError
from django.test import TestCase
from tenancy.models import Tenant
from utilities.testing import create_test_device, create_test_virtualmachine

from netbox_meshcore.choices import (
    MeshACLPermChoices,
    MeshGpsAdvertChoices,
    MeshLoopDetectChoices,
    MeshNodeRoleChoices,
    MeshRegionChoices,
)
from netbox_meshcore.models import MeshLink, MeshNetwork, MeshNode, MeshNodeACLEntry


def make_network(name: str = "mesh", region: str = MeshRegionChoices.EU_868) -> MeshNetwork:
    return MeshNetwork.objects.create(
        name=name,
        region=region,
        frequency="869.525",
        bandwidth="250",
        spreading_factor=11,
        coding_rate=5,
    )


def make_node(
    net: MeshNetwork, name: str, role: str = MeshNodeRoleChoices.CLIENT, public_key: str | None = None, **kwargs: Any
) -> MeshNode:
    return MeshNode.objects.create(
        name=name, role=role, public_key=public_key or f"pk-{name}", mesh_network=net, tx_power=17, **kwargs
    )


def _related(obj: Any, name: str) -> Any:
    """A reverse-relation manager, fetched by name (reverse accessors are invisible to the type checker)."""
    return getattr(obj, name)


class MeshNetworkModelTest(TestCase):
    def test_create_str_url_and_region_color(self) -> None:
        n = make_network("alpha")
        self.assertEqual(str(n), "alpha")
        self.assertIn("/plugins/meshcore/mesh-networks/", n.get_absolute_url())
        self.assertEqual(n.get_region_color(), "blue")

    def test_name_unique(self) -> None:
        make_network("dup")
        with self.assertRaises(IntegrityError), transaction.atomic():
            make_network("dup", region=MeshRegionChoices.US_915)


class MeshNodeModelTest(TestCase):
    net: MeshNetwork

    @classmethod
    def setUpTestData(cls) -> None:
        cls.net = make_network("nodes-net")

    def test_create_str_url_and_role_color(self) -> None:
        node = make_node(self.net, "cli", role=MeshNodeRoleChoices.CLIENT)
        self.assertEqual(str(node), "cli (client)")
        self.assertIn("/plugins/meshcore/mesh-nodes/", node.get_absolute_url())
        self.assertEqual(node.get_role_color(), "gray")

    def test_public_key_unique(self) -> None:
        make_node(self.net, "a", public_key="shared-key")
        with self.assertRaises(IntegrityError), transaction.atomic():
            make_node(self.net, "b", public_key="shared-key")

    def test_companion_requires_serial_and_one_host(self) -> None:
        # no host, no serial -> invalid
        node = MeshNode(
            name="gw", role=MeshNodeRoleChoices.COMPANION, public_key="gw-1", mesh_network=self.net, tx_power=20
        )
        with self.assertRaises(ValidationError):
            node.clean()

        # host but no serial -> invalid
        node.host_device = create_test_device("gw-host")
        with self.assertRaises(ValidationError):
            node.clean()

        # host + serial -> valid, host property resolves
        node.serial_device = "/dev/ttyUSB0"
        node.baud = 115200
        node.clean()  # no raise
        node.save()
        self.assertEqual(node.host, node.host_device)

    def test_companion_rejects_both_hosts(self) -> None:
        node = MeshNode(
            name="gw2",
            role=MeshNodeRoleChoices.COMPANION,
            public_key="gw-2",
            mesh_network=self.net,
            tx_power=20,
            serial_device="/dev/ttyUSB0",
            host_device=create_test_device("gw2-host"),
            host_vm=create_test_virtualmachine("gw2-vm"),
        )
        with self.assertRaises(ValidationError):
            node.clean()

    def test_companion_accepts_vm_host(self) -> None:
        node = MeshNode(
            name="gw3",
            role=MeshNodeRoleChoices.COMPANION,
            public_key="gw-3",
            mesh_network=self.net,
            tx_power=20,
            serial_device="/dev/ttyUSB1",
            host_vm=create_test_virtualmachine("gw3-vm"),
        )
        node.clean()  # no raise
        node.save()
        self.assertEqual(node.host, node.host_vm)

    def test_non_companion_forbids_host_and_serial(self) -> None:
        node = MeshNode(
            name="rep",
            role=MeshNodeRoleChoices.REPEATER,
            public_key="rep-1",
            mesh_network=self.net,
            tx_power=20,
            serial_device="/dev/ttyUSB0",
        )
        with self.assertRaises(ValidationError):
            node.clean()

        node2 = MeshNode(
            name="rep2",
            role=MeshNodeRoleChoices.REPEATER,
            public_key="rep-2",
            mesh_network=self.net,
            tx_power=20,
            host_device=create_test_device("rep-host"),
        )
        with self.assertRaises(ValidationError):
            node2.clean()

    def test_non_companion_clean_passes_without_host(self) -> None:
        node = make_node(self.net, "room", role=MeshNodeRoleChoices.ROOM_SERVER)
        node.clean()  # no raise

    def test_admin_password_ref_rejects_inline_literal(self) -> None:
        # a bare value (no '/')
        node = make_node(self.net, "cred1")
        node.admin_password_ref = "supersecret"
        with self.assertRaises(ValidationError):
            node.full_clean()

    def test_password_ref_rejects_url_and_at(self) -> None:
        node = make_node(self.net, "cred2")
        node.admin_password_ref = "https://vault/secret"
        with self.assertRaises(ValidationError):
            node.full_clean()
        node.admin_password_ref = "user@host/path"
        with self.assertRaises(ValidationError):
            node.full_clean()

    def test_password_ref_accepts_openbao_path(self) -> None:
        node = make_node(self.net, "cred3")
        node.admin_password_ref = "meshcore/node/cred3/admin"
        node.guest_password_ref = "meshcore/node/cred3/guest"
        node.full_clean()  # no raise
        node.save()
        self.assertEqual(node.admin_password_ref, "meshcore/node/cred3/admin")

    def test_config_fields_default_unmanaged(self) -> None:
        node = make_node(self.net, "cfg-defaults")
        for attr in (
            "repeat",
            "flood_advert_interval",
            "allow_read_only",
            "rx_boosted_gain",
            "path_hash_mode",
            "loop_detect",
            "tx_delay",
            "direct_tx_delay",
            "rx_delay",
            "duty_cycle",
            "airtime_factor",
            "interference_threshold",
            "agc_reset_interval",
            "multi_acks",
            "flood_max",
            "flood_max_unscoped",
            "flood_max_advert",
            "adc_multiplier",
            "power_saving",
            "gps_enabled",
            "gps_advert_policy",
        ):
            self.assertIsNone(getattr(node, attr), attr)
        self.assertEqual(node.owner_info, "")
        self.assertEqual(node.home_region, "")
        self.assertEqual(node.default_region, "")

    def test_config_fields_round_trip(self) -> None:
        node = make_node(
            self.net,
            "cfg-set",
            role=MeshNodeRoleChoices.REPEATER,
            owner_info="J. Grieve",
            repeat=True,
            flood_advert_interval=24,
            allow_read_only=False,
            rx_boosted_gain=True,
            path_hash_mode=2,
            loop_detect=MeshLoopDetectChoices.STRICT,
            tx_delay="12.50",
            direct_tx_delay="3.00",
            rx_delay="1.25",
            duty_cycle=10,
            airtime_factor=5,
            interference_threshold=-95,
            agc_reset_interval=640,
            multi_acks=True,
            flood_max=32,
            flood_max_unscoped=16,
            flood_max_advert=8,
            adc_multiplier="6.1234",
            power_saving=False,
            gps_enabled=True,
            gps_advert_policy=MeshGpsAdvertChoices.PREFS,
            home_region="home",
            default_region="default",
        )
        node.full_clean()
        fetched = MeshNode.objects.get(pk=node.pk)
        self.assertTrue(fetched.repeat)
        self.assertEqual(fetched.flood_advert_interval, 24)
        self.assertEqual(fetched.loop_detect, MeshLoopDetectChoices.STRICT)
        self.assertEqual(str(fetched.tx_delay), "12.50")
        self.assertEqual(str(fetched.adc_multiplier), "6.1234")
        self.assertEqual(fetched.gps_advert_policy, MeshGpsAdvertChoices.PREFS)
        self.assertEqual(fetched.home_region, "home")

    def test_config_fields_not_forbidden_on_client(self) -> None:
        # Repeater config is harmless on other roles: clean() must NOT reject it.
        node = make_node(
            self.net,
            "cfg-client",
            role=MeshNodeRoleChoices.CLIENT,
            repeat=True,
            loop_detect=MeshLoopDetectChoices.MINIMAL,
            duty_cycle=50,
        )
        node.clean()  # no raise

    def test_tenant_ownership_round_trip(self) -> None:
        tenant = Tenant.objects.create(name="Michael Clapham", slug="michael-clapham")
        node = make_node(self.net, "owned", tenant=tenant)
        node.full_clean()
        fetched = MeshNode.objects.get(pk=node.pk)
        self.assertEqual(fetched.tenant, tenant)
        self.assertIn(node, _related(tenant, "meshcore_nodes").all())

    def test_tenant_defaults_null(self) -> None:
        node = make_node(self.net, "unowned")
        self.assertIsNone(node.tenant)

    def test_tenant_protected_on_delete(self) -> None:
        tenant = Tenant.objects.create(name="Operator", slug="operator")
        make_node(self.net, "protects", tenant=tenant)
        with self.assertRaises(ProtectedError), transaction.atomic():
            tenant.delete()


class MeshNodeACLEntryModelTest(TestCase):
    net: MeshNetwork
    node: MeshNode

    @classmethod
    def setUpTestData(cls) -> None:
        cls.net = make_network("acl-net")
        cls.node = make_node(cls.net, "acl-node", role=MeshNodeRoleChoices.REPEATER, public_key="node-own-key")

    def test_create_str_url_and_permission_color(self) -> None:
        entry = MeshNodeACLEntry.objects.create(
            node=self.node, subject_public_key="subj-1", permission=MeshACLPermChoices.ADMIN
        )
        self.assertEqual(str(entry), "acl-node: subj-1 (admin)")
        self.assertIn("/plugins/meshcore/mesh-node-acl-entries/", entry.get_absolute_url())
        self.assertEqual(entry.get_permission_color(), "red")

    def test_permission_choices(self) -> None:
        for perm in (
            MeshACLPermChoices.GUEST,
            MeshACLPermChoices.READ_ONLY,
            MeshACLPermChoices.READ_WRITE,
            MeshACLPermChoices.ADMIN,
        ):
            entry = MeshNodeACLEntry.objects.create(node=self.node, subject_public_key=f"subj-{perm}", permission=perm)
            entry.full_clean()
            self.assertEqual(entry.permission, perm)

    def test_unique_node_subject(self) -> None:
        MeshNodeACLEntry.objects.create(
            node=self.node, subject_public_key="dup-subj", permission=MeshACLPermChoices.READ_ONLY
        )
        with self.assertRaises(IntegrityError), transaction.atomic():
            MeshNodeACLEntry.objects.create(
                node=self.node, subject_public_key="dup-subj", permission=MeshACLPermChoices.ADMIN
            )

    def test_self_reference_rejected(self) -> None:
        entry = MeshNodeACLEntry(
            node=self.node,
            subject_public_key=self.node.public_key,
            permission=MeshACLPermChoices.ADMIN,
        )
        with self.assertRaises(ValidationError):
            entry.clean()

    def test_cascade_on_node_delete(self) -> None:
        MeshNodeACLEntry.objects.create(
            node=self.node, subject_public_key="subj-x", permission=MeshACLPermChoices.GUEST
        )
        self.node.delete()
        self.assertEqual(MeshNodeACLEntry.objects.count(), 0)


class MeshLinkModelTest(TestCase):
    net: MeshNetwork
    a: MeshNode
    b: MeshNode

    @classmethod
    def setUpTestData(cls) -> None:
        cls.net = make_network("link-net")
        cls.a = make_node(cls.net, "la")
        cls.b = make_node(cls.net, "lb")

    def test_create_str_url(self) -> None:
        link = MeshLink.objects.create(a=self.a, b=self.b, snr="7.50", rssi=-90, hops=1)
        self.assertEqual(str(link), "la <-> lb")
        self.assertIn("/plugins/meshcore/mesh-links/", link.get_absolute_url())

    def test_unique_a_b(self) -> None:
        MeshLink.objects.create(a=self.a, b=self.b)
        with self.assertRaises(IntegrityError), transaction.atomic():
            MeshLink.objects.create(a=self.a, b=self.b)

    def test_self_link_rejected(self) -> None:
        link = MeshLink(a=self.a, b=self.a)
        with self.assertRaises(ValidationError):
            link.clean()

    def test_cascade_on_node_delete(self) -> None:
        MeshLink.objects.create(a=self.a, b=self.b)
        self.a.delete()
        self.assertEqual(MeshLink.objects.count(), 0)
