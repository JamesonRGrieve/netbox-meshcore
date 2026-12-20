# SPDX-License-Identifier: AGPL-3.0-or-later
"""Choice sets for the MeshCore models. Region values match the MeshCore/LoRaWAN regional band
tokens; node-role values match the MeshCore firmware role names verbatim."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar

from utilities.choices import ChoiceSet

if TYPE_CHECKING:
    from collections.abc import Sequence


class MeshRegionChoices(ChoiceSet):
    """LoRa regional band a :class:`MeshNetwork` operates in. The token pairs the ISM region with
    its nominal centre band (the exact frequency is a per-network field)."""

    EU_868 = "EU_868"
    US_915 = "US_915"
    AU_915 = "AU_915"
    AS_923 = "AS_923"
    IN_865 = "IN_865"
    CHOICES: ClassVar[Sequence[tuple[Any, ...]]] = (
        (EU_868, "EU 868 MHz", "blue"),
        (US_915, "US 915 MHz", "green"),
        (AU_915, "AU 915 MHz", "teal"),
        (AS_923, "AS 923 MHz", "orange"),
        (IN_865, "IN 865 MHz", "purple"),
    )


class MeshNodeRoleChoices(ChoiceSet):
    """Role a :class:`MeshNode` plays on the mesh. ``companion`` is a USB/BLE/TCP-attached gateway
    node (the only role that records a host + serial device); ``repeater`` is a remotely
    administrable range extender; ``room_server`` hosts a shared message room; ``client`` is a plain
    endpoint radio."""

    COMPANION = "companion"
    REPEATER = "repeater"
    ROOM_SERVER = "room_server"
    CLIENT = "client"
    CHOICES: ClassVar[Sequence[tuple[Any, ...]]] = (
        (COMPANION, "Companion", "green"),
        (REPEATER, "Repeater", "blue"),
        (ROOM_SERVER, "Room Server", "purple"),
        (CLIENT, "Client", "gray"),
    )


class MeshLoopDetectChoices(ChoiceSet):
    """Routing loop-detection aggressiveness on a repeater / room-server.
    CLI: ``set loop.detect <off|minimal|moderate|strict>``."""

    OFF = "off"
    MINIMAL = "minimal"
    MODERATE = "moderate"
    STRICT = "strict"
    CHOICES: ClassVar[Sequence[tuple[Any, ...]]] = (
        (OFF, "Off", "gray"),
        (MINIMAL, "Minimal", "blue"),
        (MODERATE, "Moderate", "orange"),
        (STRICT, "Strict", "red"),
    )


class MeshGpsAdvertChoices(ChoiceSet):
    """GPS location advertisement policy on a node. CLI: ``gps advert <none|share|prefs>`` —
    ``none`` never advertises position, ``share`` always shares it, ``prefs`` follows node prefs."""

    NONE = "none"
    SHARE = "share"
    PREFS = "prefs"
    CHOICES: ClassVar[Sequence[tuple[Any, ...]]] = (
        (NONE, "None", "gray"),
        (SHARE, "Share", "green"),
        (PREFS, "Prefs", "blue"),
    )


class MeshACLPermChoices(ChoiceSet):
    """Permission level a subject public key holds on a target node's ACL. We store the STRING token;
    the repeater CLI ``setperm <pubkey> <0-3>`` uses the numeric equivalent — Guest=0, Read-only=1,
    Read-write=2, Admin=3 — which ``tofu-meshcore`` maps the token to at apply time."""

    GUEST = "guest"
    READ_ONLY = "read_only"
    READ_WRITE = "read_write"
    ADMIN = "admin"
    CHOICES: ClassVar[Sequence[tuple[Any, ...]]] = (
        (GUEST, "Guest", "gray"),
        (READ_ONLY, "Read-only", "blue"),
        (READ_WRITE, "Read-write", "green"),
        (ADMIN, "Admin", "red"),
    )
