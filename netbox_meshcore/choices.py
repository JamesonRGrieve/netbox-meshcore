# SPDX-License-Identifier: AGPL-3.0-or-later
"""Choice sets for the MeshCore models. Region values match the MeshCore/LoRaWAN regional band
tokens; node-role values match the MeshCore firmware role names verbatim."""
from utilities.choices import ChoiceSet


class MeshRegionChoices(ChoiceSet):
    """LoRa regional band a :class:`MeshNetwork` operates in. The token pairs the ISM region with
    its nominal centre band (the exact frequency is a per-network field)."""

    EU_868 = "EU_868"
    US_915 = "US_915"
    AU_915 = "AU_915"
    AS_923 = "AS_923"
    IN_865 = "IN_865"
    CHOICES = [
        (EU_868, "EU 868 MHz", "blue"),
        (US_915, "US 915 MHz", "green"),
        (AU_915, "AU 915 MHz", "teal"),
        (AS_923, "AS 923 MHz", "orange"),
        (IN_865, "IN 865 MHz", "purple"),
    ]


class MeshNodeRoleChoices(ChoiceSet):
    """Role a :class:`MeshNode` plays on the mesh. ``companion`` is a USB/BLE/TCP-attached gateway
    node (the only role that records a host + serial device); ``repeater`` is a remotely
    administrable range extender; ``room_server`` hosts a shared message room; ``client`` is a plain
    endpoint radio."""

    COMPANION = "companion"
    REPEATER = "repeater"
    ROOM_SERVER = "room_server"
    CLIENT = "client"
    CHOICES = [
        (COMPANION, "Companion", "green"),
        (REPEATER, "Repeater", "blue"),
        (ROOM_SERVER, "Room Server", "purple"),
        (CLIENT, "Client", "gray"),
    ]
