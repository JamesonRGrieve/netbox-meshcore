# SPDX-License-Identifier: AGPL-3.0-or-later
from netbox.plugins import PluginMenu, PluginMenuButton, PluginMenuItem

from .menuperms import guarded


def _item(model: str, label: str) -> PluginMenuItem:
    return PluginMenuItem(
        link=f"plugins:netbox_meshcore:{model}_list",
        link_text=label,
        buttons=[PluginMenuButton(f"plugins:netbox_meshcore:{model}_add", "Add", "mdi mdi-plus-thick")],
    )


menu: PluginMenu = PluginMenu(
    label="MeshCore",
    groups=(
        ("Mesh", (_item("meshnetwork", "Mesh Networks"), _item("meshnode", "Mesh Nodes"))),
        ("Access control", (_item("meshnodeaclentry", "Node ACL Entries"),)),
        ("Topology", (_item("meshlink", "Mesh Links"),)),
    ),
    icon_class="mdi mdi-access-point-network",
)
menu = guarded(menu)
