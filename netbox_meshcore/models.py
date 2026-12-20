# SPDX-License-Identifier: AGPL-3.0-or-later
"""Native MeshCore source-of-truth models.

``MeshNetwork`` is the shared radio plan every node agrees on. ``MeshNode`` is one radio in the
mesh; a **companion** gateway additionally records the reachable machine it is serial-attached to
(a ``dcim.Device`` **or** a ``virtualization.VirtualMachine``, exactly one) plus its serial device
and baud, so the ``tofu-meshcore`` provider can reach it. ``MeshLink`` records an observed edge
(SNR / RSSI / hops) between two nodes.

FKs to core models use STRING labels ("dcim.Device", "virtualization.VirtualMachine") — those apps
are never imported into this module.

SECRET POLICY: an admin/guest password is NEVER a field here. ``MeshNode.admin_password_ref`` /
``guest_password_ref`` are OpenBao PATH references; :meth:`MeshNode.clean` rejects an inline literal
(a ref must contain ``/`` and never ``://`` or ``@``). The secret value stays in OpenBao.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse
from netbox.models import NetBoxModel
from netbox_services.validators import validate_openbao_ref  # N8: services owns the rule; re-exported for migrations

from .choices import (
    MeshACLPermChoices,
    MeshGpsAdvertChoices,
    MeshLoopDetectChoices,
    MeshNodeRoleChoices,
    MeshRegionChoices,
)

if TYPE_CHECKING:
    from decimal import Decimal

    from dcim.models import Device
    from tenancy.models import Tenant
    from virtualization.models import VirtualMachine


class MeshNetwork(NetBoxModel):
    """The shared radio plan for a MeshCore mesh. Every :class:`MeshNode` on it agrees on this
    region / frequency / bandwidth / spreading-factor / coding-rate set. ``frequency`` is the centre
    frequency in MHz; ``bandwidth`` is the channel bandwidth in kHz."""

    name: models.CharField[str] = models.CharField(max_length=100, unique=True)
    region: models.CharField[str] = models.CharField(max_length=16, choices=MeshRegionChoices)
    frequency: models.DecimalField[Decimal] = models.DecimalField(
        max_digits=9, decimal_places=3, help_text="Centre frequency in MHz (e.g. 869.525)."
    )
    bandwidth: models.DecimalField[Decimal] = models.DecimalField(
        max_digits=8, decimal_places=2, help_text="Channel bandwidth in kHz (e.g. 250, 62.5)."
    )
    spreading_factor: models.PositiveSmallIntegerField[int] = models.PositiveSmallIntegerField(
        help_text="LoRa spreading factor (SF7-SF12)."
    )
    coding_rate: models.PositiveSmallIntegerField[int] = models.PositiveSmallIntegerField(
        help_text="LoRa coding-rate denominator (5-8 for 4/5..4/8)."
    )
    description: models.CharField[str] = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering: ClassVar[list[str]] = ["name"]
        verbose_name = "Mesh Network"

    def __str__(self) -> str:
        return self.name

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_meshcore:meshnetwork", args=[self.pk])

    def get_region_color(self) -> str | None:
        return MeshRegionChoices.colors.get(self.region)


class MeshNode(NetBoxModel):
    """A single radio in the mesh. ``public_key`` is the node identity (unique). A **companion**
    gateway records the reachable host it is serial-attached to (``host_device`` XOR ``host_vm``)
    plus ``serial_device`` and ``baud``; every other role forbids those host/serial fields
    (enforced by :meth:`clean`). ``admin_password_ref`` / ``guest_password_ref`` are OpenBao PATHs,
    never values."""

    host_device_id: int | None
    host_vm_id: int | None

    name: models.CharField[str] = models.CharField(max_length=100)
    role: models.CharField[str] = models.CharField(max_length=16, choices=MeshNodeRoleChoices)
    public_key: models.CharField[str] = models.CharField(
        max_length=128, unique=True, help_text="Node identity public key (unique across the mesh)."
    )
    mesh_network: models.ForeignKey[MeshNetwork] = models.ForeignKey(
        MeshNetwork, on_delete=models.CASCADE, related_name="nodes"
    )
    mesh_network_id: int
    tenant: models.ForeignKey[Tenant | None] = models.ForeignKey(
        to="tenancy.Tenant",
        on_delete=models.PROTECT,
        related_name="meshcore_nodes",
        blank=True,
        null=True,
        help_text="Owning tenant — the operator or customer this node belongs to.",
    )
    tx_power: models.IntegerField[int] = models.IntegerField(help_text="Transmit power in dBm.")
    advert_interval: models.PositiveIntegerField[int | None] = models.PositiveIntegerField(
        null=True, blank=True, help_text="Advertisement broadcast interval in seconds (blank = off/default)."
    )
    admin_password_ref: models.CharField[str | None] = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        validators=[validate_openbao_ref],
        help_text="OpenBao path for the node admin password — NEVER the secret value.",
    )
    guest_password_ref: models.CharField[str | None] = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        validators=[validate_openbao_ref],
        help_text="OpenBao path for the node guest password — NEVER the secret value.",
    )
    latitude: models.DecimalField[Decimal | None] = models.DecimalField(
        max_digits=8, decimal_places=6, null=True, blank=True, help_text="GPS latitude."
    )
    longitude: models.DecimalField[Decimal | None] = models.DecimalField(
        max_digits=9, decimal_places=6, null=True, blank=True, help_text="GPS longitude."
    )
    host_device: models.ForeignKey[Device | None] = models.ForeignKey(
        "dcim.Device",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="meshcore_nodes",
        help_text="Companion only: the reachable device the gateway is USB/serial-attached to.",
    )
    host_vm: models.ForeignKey[VirtualMachine | None] = models.ForeignKey(
        "virtualization.VirtualMachine",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="meshcore_nodes",
        help_text="Companion only: the reachable VM the gateway is USB/serial-attached to.",
    )
    serial_device: models.CharField[str] = models.CharField(
        max_length=255, blank=True, help_text="Companion only: serial device path (e.g. /dev/ttyUSB0)."
    )
    baud: models.PositiveIntegerField[int | None] = models.PositiveIntegerField(
        null=True, blank=True, help_text="Companion only: serial baud rate (e.g. 115200)."
    )
    # --- Repeater / room-server config. Every field is nullable/blank; NULL/"" = UNMANAGED (inherit
    # the firmware default). Meaningful for role in {repeater, room_server} (a companion can carry
    # some too); clean() does NOT hard-forbid them on other roles. Each maps to a MeshCore CLI verb
    # the tofu-meshcore provider realizes from the diff.
    owner_info: models.CharField[str] = models.CharField(
        max_length=255, blank=True, help_text="Free-text owner/contact info — CLI: set owner.info <text>."
    )
    repeat: models.BooleanField[bool | None] = models.BooleanField(
        null=True, blank=True, help_text="Retransmit flood packets (act as a repeater) — CLI: set repeat <on|off>."
    )
    flood_advert_interval: models.PositiveSmallIntegerField[int | None] = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(3), MaxValueValidator(168)],
        help_text="Flood advertisement interval in hours (3-168) — CLI: set flood.advert.interval <h>.",
    )
    allow_read_only: models.BooleanField[bool | None] = models.BooleanField(
        null=True, blank=True, help_text="Allow read-only (guest) access — CLI: set allow.read.only <on|off>."
    )
    rx_boosted_gain: models.BooleanField[bool | None] = models.BooleanField(
        null=True, blank=True, help_text="Enable receiver boosted gain (LNA) — CLI: set radio.rxgain <on|off>."
    )
    path_hash_mode: models.PositiveSmallIntegerField[int | None] = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MaxValueValidator(2)],
        help_text="Path hashing mode (0-2) — CLI: set path.hash.mode <0-2>.",
    )
    loop_detect: models.CharField[str | None] = models.CharField(
        max_length=16,
        choices=MeshLoopDetectChoices,
        null=True,
        blank=True,
        help_text="Routing loop-detection aggressiveness — CLI: set loop.detect <off|minimal|moderate|strict>.",
    )
    tx_delay: models.DecimalField[Decimal | None] = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Transmit delay in ms — CLI: set txdelay <v>.",
    )
    direct_tx_delay: models.DecimalField[Decimal | None] = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Direct (unicast) transmit delay in ms — CLI: set direct.txdelay <v>.",
    )
    rx_delay: models.DecimalField[Decimal | None] = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Receive delay in ms — CLI: set rxdelay <v>.",
    )
    duty_cycle: models.PositiveSmallIntegerField[int | None] = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(100)],
        help_text="Airtime duty-cycle cap in percent (1-100) — CLI: set dutycycle <1-100>.",
    )
    airtime_factor: models.PositiveSmallIntegerField[int | None] = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MaxValueValidator(9)],
        help_text="Airtime budget factor (0-9) — CLI: set af <0-9>.",
    )
    interference_threshold: models.IntegerField[int | None] = models.IntegerField(
        null=True, blank=True, help_text="Interference (CAD/RSSI) threshold — CLI: set int.thresh <v>."
    )
    agc_reset_interval: models.IntegerField[int | None] = models.IntegerField(
        null=True, blank=True, help_text="AGC reset interval — CLI: set agc.reset.interval <v>."
    )
    multi_acks: models.BooleanField[bool | None] = models.BooleanField(
        null=True, blank=True, help_text="Emit multiple acknowledgements — CLI: set multi.acks <0|1>."
    )
    flood_max: models.PositiveSmallIntegerField[int | None] = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MaxValueValidator(64)],
        help_text="Max flood hop count (0-64) — CLI: set flood.max <0-64>.",
    )
    flood_max_unscoped: models.PositiveSmallIntegerField[int | None] = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MaxValueValidator(64)],
        help_text="Max unscoped flood hop count (0-64) — CLI: set flood.max.unscoped <0-64>.",
    )
    flood_max_advert: models.PositiveSmallIntegerField[int | None] = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MaxValueValidator(64)],
        help_text="Max advert flood hop count (0-64) — CLI: set flood.max.advert <0-64>.",
    )
    adc_multiplier: models.DecimalField[Decimal | None] = models.DecimalField(
        max_digits=8,
        decimal_places=4,
        null=True,
        blank=True,
        help_text="Battery ADC voltage multiplier — CLI: set adc.multiplier <v>.",
    )
    power_saving: models.BooleanField[bool | None] = models.BooleanField(
        null=True, blank=True, help_text="Enable power-saving mode — CLI: powersaving <on|off>."
    )
    gps_enabled: models.BooleanField[bool | None] = models.BooleanField(
        null=True, blank=True, help_text="Enable the GPS module — CLI: gps <on|off>."
    )
    gps_advert_policy: models.CharField[str | None] = models.CharField(
        max_length=16,
        choices=MeshGpsAdvertChoices,
        null=True,
        blank=True,
        help_text="GPS location advertisement policy — CLI: gps advert <none|share|prefs>.",
    )
    home_region: models.CharField[str] = models.CharField(
        max_length=64, blank=True, help_text="Home region name — CLI: region home <name>."
    )
    default_region: models.CharField[str] = models.CharField(
        max_length=64,
        blank=True,
        help_text="Default region name (blank = null) — CLI: region default <name|null>.",
    )

    class Meta:
        ordering: ClassVar[list[str]] = ["mesh_network", "name"]
        verbose_name = "Mesh Node"

    def __str__(self) -> str:
        return f"{self.name} ({self.role})"

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_meshcore:meshnode", args=[self.pk])

    def get_role_color(self) -> str | None:
        return MeshNodeRoleChoices.colors.get(self.role)

    @property
    def host(self) -> Any:
        """The reachable machine hosting a companion gateway — the device or the VM, if set."""
        return self.host_device or self.host_vm

    def clean(self) -> None:
        super().clean()
        has_host = bool(self.host_device_id) or bool(self.host_vm_id)
        both_hosts = bool(self.host_device_id) and bool(self.host_vm_id)
        if self.role == MeshNodeRoleChoices.COMPANION:
            if both_hosts:
                raise ValidationError("A companion gateway must reference exactly one host (host_device XOR host_vm).")
            if not has_host:
                raise ValidationError("A companion gateway requires a host_device or host_vm (the reachable machine).")
            if not self.serial_device:
                raise ValidationError({"serial_device": "A companion gateway requires a serial device."})
        else:
            if has_host or self.serial_device or self.baud is not None:
                raise ValidationError("Only a companion gateway may set host_device / host_vm / serial_device / baud.")


class MeshLink(NetBoxModel):
    """An observed edge in the mesh graph between two nodes. ``snr`` (dB) / ``rssi`` (dBm) / ``hops``
    are the last observed link metrics. A link cannot connect a node to itself (:meth:`clean`), and
    the ``(a, b)`` pair is unique."""

    a_id: int
    b_id: int

    a: models.ForeignKey[MeshNode] = models.ForeignKey(MeshNode, on_delete=models.CASCADE, related_name="links_a")
    b: models.ForeignKey[MeshNode] = models.ForeignKey(MeshNode, on_delete=models.CASCADE, related_name="links_b")
    snr: models.DecimalField[Decimal | None] = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True, help_text="Signal-to-noise ratio in dB."
    )
    rssi: models.IntegerField[int | None] = models.IntegerField(
        null=True, blank=True, help_text="Received signal strength in dBm."
    )
    hops: models.PositiveSmallIntegerField[int | None] = models.PositiveSmallIntegerField(
        null=True, blank=True, help_text="Hop count on this edge."
    )

    class Meta:
        ordering: ClassVar[list[str]] = ["a", "b"]
        verbose_name = "Mesh Link"
        constraints: tuple[models.UniqueConstraint, ...] = (
            models.UniqueConstraint(fields=["a", "b"], name="netbox_meshcore_meshlink_unique_a_b"),
        )

    def __str__(self) -> str:
        return f"{self.a.name} <-> {self.b.name}"

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_meshcore:meshlink", args=[self.pk])

    def clean(self) -> None:
        super().clean()
        if self.a_id and self.b_id and self.a_id == self.b_id:
            raise ValidationError("A mesh link cannot connect a node to itself.")


class MeshNodeACLEntry(NetBoxModel):
    """One access-control entry on a node's ACL: a subject public key granted a permission level.
    Realized by the repeater CLI ``setperm <subject_public_key> <0-3>``. The ``(node, subject)`` pair
    is unique, and :meth:`clean` rejects granting a permission to the node's own ``public_key``."""

    node_id: int

    node: models.ForeignKey[MeshNode] = models.ForeignKey(
        MeshNode, on_delete=models.CASCADE, related_name="acl_entries"
    )
    subject_public_key: models.CharField[str] = models.CharField(
        max_length=128, help_text="Public key of the subject this permission is granted to."
    )
    permission: models.CharField[str] = models.CharField(
        max_length=16,
        choices=MeshACLPermChoices,
        help_text="Permission level — CLI: setperm <pubkey> <0-3> (guest/read_only/read_write/admin).",
    )

    class Meta:
        ordering: ClassVar[list[str]] = ["node", "subject_public_key"]
        verbose_name = "Mesh Node ACL Entry"
        verbose_name_plural = "Mesh Node ACL Entries"
        constraints: tuple[models.UniqueConstraint, ...] = (
            models.UniqueConstraint(
                fields=["node", "subject_public_key"],
                name="netbox_meshcore_meshnodeaclentry_unique_node_subject",
            ),
        )

    def __str__(self) -> str:
        return f"{self.node.name}: {self.subject_public_key} ({self.permission})"

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_meshcore:meshnodeaclentry", args=[self.pk])

    def get_permission_color(self) -> str | None:
        return MeshACLPermChoices.colors.get(self.permission)

    def clean(self) -> None:
        super().clean()
        if self.node_id and self.subject_public_key and self.subject_public_key == self.node.public_key:
            raise ValidationError(
                {"subject_public_key": "An ACL entry cannot grant a permission to the node's own public key."}
            )
