# SPDX-License-Identifier: AGPL-3.0-or-later
"""UI view tests (list, add, detail, edit, delete) against real DB rows (no mocks)."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from django.test import TestCase
from django.urls import reverse
from netbox_services.orm import manager
from users.models import User

from netbox_meshcore.models import MeshLink, MeshNetwork, MeshNode, MeshNodeACLEntry


class MeshCoreViewsTest(TestCase):
    user: User
    objects: dict[str, Any]

    @classmethod
    def setUpTestData(cls) -> None:
        cls.user = User.objects.create_superuser("mc-viewer", "mc@example.com", "pass")
        net = manager(MeshNetwork).create(
            name="mc-view",
            region="us_ca",
            frequency=Decimal("910.525"),
            bandwidth=Decimal("62.5"),
            spreading_factor=7,
            coding_rate=5,
        )
        n1 = manager(MeshNode).create(
            name="mc-v1", role="repeater", public_key="11" * 32, mesh_network=net, tx_power=20
        )
        n2 = manager(MeshNode).create(
            name="mc-v2", role="repeater", public_key="22" * 32, mesh_network=net, tx_power=20
        )
        acl = manager(MeshNodeACLEntry).create(node=n1, subject_public_key="33" * 32, permission="admin")
        link = manager(MeshLink).create(a=n1, b=n2)
        cls.objects = {"meshnetwork": net, "meshnode": n1, "meshnodeaclentry": acl, "meshlink": link}

    def setUp(self) -> None:
        self.client.force_login(self.user)

    def test_all_crud_views_render(self) -> None:
        for name, obj in self.objects.items():
            for route, kwargs in (
                (f"plugins:netbox_meshcore:{name}_list", {}),
                (f"plugins:netbox_meshcore:{name}_add", {}),
                (f"plugins:netbox_meshcore:{name}", {"pk": obj.pk}),
                (f"plugins:netbox_meshcore:{name}_edit", {"pk": obj.pk}),
                (f"plugins:netbox_meshcore:{name}_delete", {"pk": obj.pk}),
            ):
                with self.subTest(route=route):
                    resp = self.client.get(reverse(route, kwargs=kwargs))
                    expected = (200, 302) if route.endswith("_delete") else (200,)
                    self.assertIn(resp.status_code, expected)
