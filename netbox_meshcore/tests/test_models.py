# SPDX-License-Identifier: AGPL-3.0-or-later
"""Model tests against a real DB (no mocks): creation, str, clean() rules, constraints, cascades.

Covers MeshNetwork (str/unique), MeshNode (role, unique public_key, companion host/serial gating,
non-companion forbidding host/serial, OpenBao-ref validation), and MeshLink (unique (a,b),
self-link rejection, cascade on node delete)."""
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.utils import IntegrityError
from django.test import TestCase
from utilities.testing import create_test_device, create_test_virtualmachine

from netbox_meshcore.choices import MeshNodeRoleChoices, MeshRegionChoices
from netbox_meshcore.models import MeshLink, MeshNetwork, MeshNode


def make_network(name="mesh", region=MeshRegionChoices.EU_868):
    return MeshNetwork.objects.create(
        name=name, region=region, frequency="869.525", bandwidth="250",
        spreading_factor=11, coding_rate=5,
    )


def make_node(net, name, role=MeshNodeRoleChoices.CLIENT, public_key=None, **kwargs):
    return MeshNode.objects.create(
        name=name, role=role, public_key=public_key or f"pk-{name}",
        mesh_network=net, tx_power=17, **kwargs
    )


class MeshNetworkModelTest(TestCase):
    def test_create_str_url_and_region_color(self):
        n = make_network("alpha")
        self.assertEqual(str(n), "alpha")
        self.assertIn("/plugins/meshcore/mesh-networks/", n.get_absolute_url())
        self.assertEqual(n.get_region_color(), "blue")

    def test_name_unique(self):
        make_network("dup")
        with self.assertRaises(IntegrityError), transaction.atomic():
            make_network("dup", region=MeshRegionChoices.US_915)


class MeshNodeModelTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.net = make_network("nodes-net")

    def test_create_str_url_and_role_color(self):
        node = make_node(self.net, "cli", role=MeshNodeRoleChoices.CLIENT)
        self.assertEqual(str(node), "cli (client)")
        self.assertIn("/plugins/meshcore/mesh-nodes/", node.get_absolute_url())
        self.assertEqual(node.get_role_color(), "gray")

    def test_public_key_unique(self):
        make_node(self.net, "a", public_key="shared-key")
        with self.assertRaises(IntegrityError), transaction.atomic():
            make_node(self.net, "b", public_key="shared-key")

    def test_companion_requires_serial_and_one_host(self):
        # no host, no serial -> invalid
        node = MeshNode(name="gw", role=MeshNodeRoleChoices.COMPANION, public_key="gw-1",
                        mesh_network=self.net, tx_power=20)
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

    def test_companion_rejects_both_hosts(self):
        node = MeshNode(name="gw2", role=MeshNodeRoleChoices.COMPANION, public_key="gw-2",
                        mesh_network=self.net, tx_power=20, serial_device="/dev/ttyUSB0",
                        host_device=create_test_device("gw2-host"),
                        host_vm=create_test_virtualmachine("gw2-vm"))
        with self.assertRaises(ValidationError):
            node.clean()

    def test_companion_accepts_vm_host(self):
        node = MeshNode(name="gw3", role=MeshNodeRoleChoices.COMPANION, public_key="gw-3",
                        mesh_network=self.net, tx_power=20, serial_device="/dev/ttyUSB1",
                        host_vm=create_test_virtualmachine("gw3-vm"))
        node.clean()  # no raise
        node.save()
        self.assertEqual(node.host, node.host_vm)

    def test_non_companion_forbids_host_and_serial(self):
        node = MeshNode(name="rep", role=MeshNodeRoleChoices.REPEATER, public_key="rep-1",
                        mesh_network=self.net, tx_power=20, serial_device="/dev/ttyUSB0")
        with self.assertRaises(ValidationError):
            node.clean()

        node2 = MeshNode(name="rep2", role=MeshNodeRoleChoices.REPEATER, public_key="rep-2",
                         mesh_network=self.net, tx_power=20,
                         host_device=create_test_device("rep-host"))
        with self.assertRaises(ValidationError):
            node2.clean()

    def test_non_companion_clean_passes_without_host(self):
        node = make_node(self.net, "room", role=MeshNodeRoleChoices.ROOM_SERVER)
        node.clean()  # no raise

    def test_admin_password_ref_rejects_inline_literal(self):
        # a bare value (no '/')
        node = make_node(self.net, "cred1")
        node.admin_password_ref = "supersecret"
        with self.assertRaises(ValidationError):
            node.full_clean()

    def test_password_ref_rejects_url_and_at(self):
        node = make_node(self.net, "cred2")
        node.admin_password_ref = "https://vault/secret"
        with self.assertRaises(ValidationError):
            node.full_clean()
        node.admin_password_ref = "user@host/path"
        with self.assertRaises(ValidationError):
            node.full_clean()

    def test_password_ref_accepts_openbao_path(self):
        node = make_node(self.net, "cred3")
        node.admin_password_ref = "meshcore/node/cred3/admin"
        node.guest_password_ref = "meshcore/node/cred3/guest"
        node.full_clean()  # no raise
        node.save()
        self.assertEqual(node.admin_password_ref, "meshcore/node/cred3/admin")


class MeshLinkModelTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.net = make_network("link-net")
        cls.a = make_node(cls.net, "la")
        cls.b = make_node(cls.net, "lb")

    def test_create_str_url(self):
        link = MeshLink.objects.create(a=self.a, b=self.b, snr="7.50", rssi=-90, hops=1)
        self.assertEqual(str(link), "la <-> lb")
        self.assertIn("/plugins/meshcore/mesh-links/", link.get_absolute_url())

    def test_unique_a_b(self):
        MeshLink.objects.create(a=self.a, b=self.b)
        with self.assertRaises(IntegrityError), transaction.atomic():
            MeshLink.objects.create(a=self.a, b=self.b)

    def test_self_link_rejected(self):
        link = MeshLink(a=self.a, b=self.a)
        with self.assertRaises(ValidationError):
            link.clean()

    def test_cascade_on_node_delete(self):
        MeshLink.objects.create(a=self.a, b=self.b)
        self.a.delete()
        self.assertEqual(MeshLink.objects.count(), 0)
