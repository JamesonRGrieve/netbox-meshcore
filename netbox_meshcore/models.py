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
from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse
from netbox.models import NetBoxModel

from .choices import MeshNodeRoleChoices, MeshRegionChoices

# A MeshNode credential field holds an OpenBao KV PATH, never a value or URL. These tokens flag an
# inline literal (a URL scheme, or a user@host / value@ token) that must never be stored here.
_REF_URL_TOKEN = "://"
_REF_VALUE_TOKEN = "@"
_REF_PATH_SEP = "/"


def validate_openbao_ref(value):
    """Reject anything that is not an OpenBao KV path. A path must contain ``/`` and must not look
    like a URL (``://``) or an inline literal / user@host (``@``). Blank is allowed (unset)."""
    if not value:
        return
    if _REF_URL_TOKEN in value or _REF_VALUE_TOKEN in value:
        raise ValidationError(
            "Must be an OpenBao KV path (e.g. meshcore/node/admin), not a URL or literal value."
        )
    if _REF_PATH_SEP not in value:
        raise ValidationError("Must be an OpenBao KV path — it has to contain '/'.")


class MeshNetwork(NetBoxModel):
    """The shared radio plan for a MeshCore mesh. Every :class:`MeshNode` on it agrees on this
    region / frequency / bandwidth / spreading-factor / coding-rate set. ``frequency`` is the centre
    frequency in MHz; ``bandwidth`` is the channel bandwidth in kHz."""

    name = models.CharField(max_length=100, unique=True)
    region = models.CharField(max_length=16, choices=MeshRegionChoices)
    frequency = models.DecimalField(
        max_digits=9, decimal_places=3, help_text="Centre frequency in MHz (e.g. 869.525)."
    )
    bandwidth = models.DecimalField(
        max_digits=8, decimal_places=2, help_text="Channel bandwidth in kHz (e.g. 250, 62.5)."
    )
    spreading_factor = models.PositiveSmallIntegerField(help_text="LoRa spreading factor (SF7-SF12).")
    coding_rate = models.PositiveSmallIntegerField(
        help_text="LoRa coding-rate denominator (5-8 for 4/5..4/8)."
    )
    description = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "Mesh Network"

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("plugins:netbox_meshcore:meshnetwork", args=[self.pk])

    def get_region_color(self):
        return MeshRegionChoices.colors.get(self.region)


class MeshNode(NetBoxModel):
    """A single radio in the mesh. ``public_key`` is the node identity (unique). A **companion**
    gateway records the reachable host it is serial-attached to (``host_device`` XOR ``host_vm``)
    plus ``serial_device`` and ``baud``; every other role forbids those host/serial fields
    (enforced by :meth:`clean`). ``admin_password_ref`` / ``guest_password_ref`` are OpenBao PATHs,
    never values."""

    name = models.CharField(max_length=100)
    role = models.CharField(max_length=16, choices=MeshNodeRoleChoices)
    public_key = models.CharField(
        max_length=128, unique=True, help_text="Node identity public key (unique across the mesh)."
    )
    mesh_network = models.ForeignKey(
        MeshNetwork, on_delete=models.CASCADE, related_name="nodes"
    )
    tx_power = models.IntegerField(help_text="Transmit power in dBm.")
    advert_interval = models.PositiveIntegerField(
        null=True, blank=True, help_text="Advertisement broadcast interval in seconds (blank = off/default)."
    )
    admin_password_ref = models.CharField(
        max_length=255, null=True, blank=True,
        validators=[validate_openbao_ref],
        help_text="OpenBao path for the node admin password — NEVER the secret value.",
    )
    guest_password_ref = models.CharField(
        max_length=255, null=True, blank=True,
        validators=[validate_openbao_ref],
        help_text="OpenBao path for the node guest password — NEVER the secret value.",
    )
    latitude = models.DecimalField(
        max_digits=8, decimal_places=6, null=True, blank=True, help_text="GPS latitude."
    )
    longitude = models.DecimalField(
        max_digits=9, decimal_places=6, null=True, blank=True, help_text="GPS longitude."
    )
    host_device = models.ForeignKey(
        "dcim.Device", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="meshcore_nodes",
        help_text="Companion only: the reachable device the gateway is USB/serial-attached to.",
    )
    host_vm = models.ForeignKey(
        "virtualization.VirtualMachine", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="meshcore_nodes",
        help_text="Companion only: the reachable VM the gateway is USB/serial-attached to.",
    )
    serial_device = models.CharField(
        max_length=255, blank=True, help_text="Companion only: serial device path (e.g. /dev/ttyUSB0)."
    )
    baud = models.PositiveIntegerField(
        null=True, blank=True, help_text="Companion only: serial baud rate (e.g. 115200)."
    )

    class Meta:
        ordering = ["mesh_network", "name"]
        verbose_name = "Mesh Node"

    def __str__(self):
        return f"{self.name} ({self.role})"

    def get_absolute_url(self):
        return reverse("plugins:netbox_meshcore:meshnode", args=[self.pk])

    def get_role_color(self):
        return MeshNodeRoleChoices.colors.get(self.role)

    @property
    def host(self):
        """The reachable machine hosting a companion gateway — the device or the VM, if set."""
        return self.host_device or self.host_vm

    def clean(self):
        super().clean()
        has_host = bool(self.host_device_id) or bool(self.host_vm_id)
        both_hosts = bool(self.host_device_id) and bool(self.host_vm_id)
        if self.role == MeshNodeRoleChoices.COMPANION:
            if both_hosts:
                raise ValidationError(
                    "A companion gateway must reference exactly one host (host_device XOR host_vm)."
                )
            if not has_host:
                raise ValidationError(
                    "A companion gateway requires a host_device or host_vm (the reachable machine)."
                )
            if not self.serial_device:
                raise ValidationError({"serial_device": "A companion gateway requires a serial device."})
        else:
            if has_host or self.serial_device or self.baud is not None:
                raise ValidationError(
                    "Only a companion gateway may set host_device / host_vm / serial_device / baud."
                )


class MeshLink(NetBoxModel):
    """An observed edge in the mesh graph between two nodes. ``snr`` (dB) / ``rssi`` (dBm) / ``hops``
    are the last observed link metrics. A link cannot connect a node to itself (:meth:`clean`), and
    the ``(a, b)`` pair is unique."""

    a = models.ForeignKey(
        MeshNode, on_delete=models.CASCADE, related_name="links_a"
    )
    b = models.ForeignKey(
        MeshNode, on_delete=models.CASCADE, related_name="links_b"
    )
    snr = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True, help_text="Signal-to-noise ratio in dB."
    )
    rssi = models.IntegerField(null=True, blank=True, help_text="Received signal strength in dBm.")
    hops = models.PositiveSmallIntegerField(null=True, blank=True, help_text="Hop count on this edge.")

    class Meta:
        ordering = ["a", "b"]
        verbose_name = "Mesh Link"
        constraints = [
            models.UniqueConstraint(fields=["a", "b"], name="netbox_meshcore_meshlink_unique_a_b"),
        ]

    def __str__(self):
        return f"{self.a.name} <-> {self.b.name}"

    def get_absolute_url(self):
        return reverse("plugins:netbox_meshcore:meshlink", args=[self.pk])

    def clean(self):
        super().clean()
        if self.a_id and self.b_id and self.a_id == self.b_id:
            raise ValidationError("A mesh link cannot connect a node to itself.")
