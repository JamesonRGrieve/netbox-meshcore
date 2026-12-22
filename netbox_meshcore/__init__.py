# SPDX-License-Identifier: AGPL-3.0-or-later
"""netbox-meshcore: NetBox as the native source of truth for a **MeshCore LoRa mesh**
(github.com/ripplebiz/MeshCore) — its radio plan, its nodes, the reachable machine + serial device
that hosts each companion gateway, the per-node admin/guest credentials (as OpenBao path
references, never inline values), and optionally the observed mesh link graph.

A :class:`netbox_meshcore.models.MeshNetwork` is the shared radio plan (region / frequency /
bandwidth / spreading factor / coding rate) every node on the mesh agrees on. A
:class:`netbox_meshcore.models.MeshNode` is one radio in the mesh with a role
(companion / repeater / room_server / client); a **companion** gateway additionally records the
``dcim.Device`` **or** ``virtualization.VirtualMachine`` it is USB/serial-attached to plus its
serial device and baud, so the ``tofu-meshcore`` provider can reach it to drive remote node
management. A :class:`netbox_meshcore.models.MeshLink` records an observed edge (SNR / RSSI / hops)
between two nodes.

**Core FKs only; one plugin dependency.** This plugin FKs only core NetBox (``dcim.Device`` /
``virtualization.VirtualMachine``) and its migrations depend only on core initial migrations. Its
OpenBao-reference validator is netbox-services' (N8, card 593), so ``required_plugins`` names
``netbox_services``.

**Secret policy (load-bearing):** an admin or guest password is **never** a field here.
``MeshNode.admin_password_ref`` / ``guest_password_ref`` are OpenBao **path references** — a
``clean()`` validator rejects an inline literal (a ref must look like a KV path: contain ``/``, and
never ``://`` or ``@``). The secret value stays in OpenBao.
"""

from netbox.plugins import PluginConfig

__version__ = "0.0.1"


class NetBoxMeshCoreConfig(PluginConfig):
    name = "netbox_meshcore"
    verbose_name = "NetBox MeshCore"
    description = (
        "Native SoT for a MeshCore LoRa mesh — radio plan, nodes, companion gateway hosts, and the observed link graph"
    )
    version = __version__
    author = "Jameson"
    base_url = "meshcore"
    min_version = "4.6.0"
    max_version = "4.7.99"
    required_plugins: tuple[str, ...] = ("netbox_services",)


config = NetBoxMeshCoreConfig
