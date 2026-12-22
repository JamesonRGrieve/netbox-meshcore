<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->
# netbox-meshcore

A NetBox 4.6 and 4.7 plugin: the **native source of truth for a MeshCore LoRa mesh**
([MeshCore](https://github.com/ripplebiz/MeshCore)) — its shared radio plan, its nodes (including
the reachable machine + serial device that hosts each companion gateway), the per-node admin/guest
credentials (as OpenBao path references), and optionally the observed mesh link graph.

It is what the `tofu-meshcore` provider reads to reach and drive remote node management.

## Scope

- **In scope:** the radio plan (region / frequency / bandwidth / spreading factor / coding rate),
  the nodes and their roles, the companion gateway's host + serial attachment, per-node credential
  references, and the observed link graph.
- **Out of scope:** secret values (OpenBao owns them), and message content / application data.

## Standalone

This plugin FKs only core NetBox (`dcim.Device` / `virtualization.VirtualMachine`). It declares no
`required_plugins` and its migration depends only on core initial migrations — drop it into any
NetBox 4.6 or 4.7 without another plugin present.

## Model

- **MeshNetwork** — the shared radio plan: `name`, `region` (EU_868 / US_915 / AU_915 / AS_923 /
  IN_865), `frequency` (MHz), `bandwidth` (kHz), `spreading_factor`, `coding_rate`, `description`.
- **MeshNode** (FK `mesh_network`) — `name`, `role` (companion / repeater / room_server / client),
  `public_key` (unique node identity), `tx_power` (dBm), `advert_interval` (s),
  `admin_password_ref` / `guest_password_ref` (**OpenBao paths**), `latitude` / `longitude`. A
  **companion** gateway additionally records `host_device` **or** `host_vm` (the reachable machine
  it is USB/serial-attached to) plus `serial_device` (e.g. `/dev/ttyUSB0`) and `baud`. `clean()`
  requires the serial + one host for a companion and forbids them for every other role.
- **MeshLink** (FK `a`, `b`) — the observed mesh graph: `snr` (dB), `rssi` (dBm), `hops`. Unique per
  `(a, b)`; a self-link (`a == b`) is rejected.

All models inherit `NetBoxModel` (custom fields, tags, change logging, GraphQL, REST API).

## Secret policy

An admin or guest password is **never** a field here. `MeshNode.admin_password_ref` /
`guest_password_ref` are **OpenBao path references** — a `clean()` validator rejects an inline
literal (a ref must contain `/`, and never `://` or `@`). NetBox holds the structure; OpenBao holds
the secret.

## Install

```bash
uv pip install --python /opt/netbox/venv/bin/python netbox-meshcore   # or: pip install -e .
# add "netbox_meshcore" to PLUGINS in configuration.py
python manage.py migrate netbox_meshcore
python manage.py collectstatic --no-input
systemctl restart netbox netbox-rq
```

## Develop / test

Tests run against a **real NetBox test database** (no mocks) via NetBox's Django test framework.

```bash
python /opt/netbox/app/netbox/manage.py test netbox_meshcore --keepdb -v2
```

## License

AGPL-3.0-or-later.
