<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->
# netbox-meshcore — Design

## 0. Purpose

NetBox is the native source of truth for a **MeshCore LoRa mesh** (github.com/ripplebiz/MeshCore) —
the data the `tofu-meshcore` provider reads to reach and reconcile the remotely administrable nodes.
It owns the mesh's shared radio plan, its nodes (including the reachable machine + serial device
that hosts each companion gateway), the per-node admin/guest credentials (as OpenBao path
references), and optionally the observed mesh link graph.

Everything is a real typed column or a child row — no `config_context`, no CustomField data-blob
(the workspace's retired anti-pattern). This plugin is **standalone**: it FKs only core NetBox
(`dcim.Device` / `virtualization.VirtualMachine`), declares no `required_plugins`, and its migration
depends only on core initial migrations.

## 1. Model diagram

```
                              dcim.Device   virtualization.VirtualMachine
                                 ▲ (companion host: device XOR vm, SET_NULL)
                                 │              │
   ┌──────────────┐  FK nodes  ┌─┴──────────────┴───────────────────────────────┐
   │ MeshNetwork  │◄───────────┤                 MeshNode                        │
   │ name·region· │            │ name·role·public_key(uniq)·tx_power·            │
   │ frequency·   │            │ advert_interval·latitude·longitude·             │
   │ bandwidth·   │            │ admin_password_ref·guest_password_ref (OpenBao) │
   │ spreading_   │            │ [companion only] serial_device·baud·host_*      │
   │ factor·      │            └───┬───────────────────────────────┬────────────┘
   │ coding_rate  │           a FK │                          b FK │
   └──────────────┘                ▼                               ▼
                                 ┌────────────────────────────────────┐
                                 │              MeshLink               │
                                 │  a·b (uniq pair, self-link banned)  │
                                 │  snr·rssi·hops                      │
                                 └────────────────────────────────────┘
```

- **MeshNetwork** is the shared radio plan: `region` (band), `frequency` (MHz), `bandwidth` (kHz),
  `spreading_factor`, `coding_rate`. Every node on the mesh agrees on it. `MeshNode.mesh_network`
  FKs it `CASCADE` (`related_name="nodes"`) — deleting a network removes its nodes.
- **MeshNode** is one radio. `public_key` is the node identity (unique across the mesh). `role` is
  one of companion / repeater / room_server / client. `tenant` is the optional owning
  `tenancy.Tenant` (native NetBox tenancy) — the operator or customer a node belongs to (e.g. a
  customer like "Michael Clapham"); FK is `PROTECT` (a tenant that still owns nodes cannot be
  deleted) and nullable/blank (unowned). A **companion** gateway is the only role that
  records where it physically attaches: `host_device` (`dcim.Device`) **XOR** `host_vm`
  (`virtualization.VirtualMachine`) — the reachable machine — plus `serial_device` (e.g.
  `/dev/ttyUSB0`) and `baud`. `clean()` requires `serial_device` + exactly one host when
  `role=companion`, and forbids all of `host_device`/`host_vm`/`serial_device`/`baud` otherwise.
  Both host FKs are `SET_NULL` so retiring the host machine's NetBox record does not cascade away
  the node SoT. `host` is a convenience property returning the device or the VM.
  - **Repeater / room-server declarative config** (24 columns). Each maps 1:1 to a MeshCore repeater
    CLI verb (`set owner.info`, `set repeat`, `set flood.advert.interval`, `set allow.read.only`,
    `set radio.rxgain`, `set path.hash.mode`, `set loop.detect`, `set txdelay`/`direct.txdelay`/
    `rxdelay`, `set dutycycle`, `set af`, `set int.thresh`, `set agc.reset.interval`, `set multi.acks`,
    `set flood.max`/`.unscoped`/`.advert`, `set adc.multiplier`, `powersaving`, `gps`, `gps advert`,
    `region home`/`region default`). **Every field is nullable/blank; NULL/"" = UNMANAGED** (inherit
    the firmware default). These are meaningful for `role ∈ {repeater, room_server}` (a companion may
    carry some too); `clean()` does **not** hard-forbid them on other roles — only the companion
    host/serial gate is enforced. `tofu-meshcore` diffs each `get <x>` reply against the column and
    emits the `set` only when managed and drifted.
- **MeshNodeACLEntry** is one access-control grant on a node's ACL: `subject_public_key` +
  `permission` (`MeshACLPermChoices`: guest / read_only / read_write / admin — the stored **string
  token**; the CLI `setperm <pubkey> <0-3>` uses the numeric 0-3 that tofu-meshcore maps the token
  to). FK `node` `CASCADE` (`related_name="acl_entries"`). `UniqueConstraint(node,
  subject_public_key)` keeps one grant per subject, and `clean()` rejects granting a permission to
  the node's own `public_key`.
- **MeshLink** is an observed edge in the mesh graph: `a`/`b` FK `MeshNode` (both `CASCADE`),
  `snr` (dB), `rssi` (dBm), `hops`. `UniqueConstraint(a, b)` keeps one row per ordered pair, and
  `clean()` rejects a self-link (`a == b`).

## 2. Secret-ref policy

An admin or guest password is **never** a model field. `MeshNode.admin_password_ref` and
`guest_password_ref` are **OpenBao path references** — a `validate_openbao_ref` validator (wired
both as a field validator and exercised through `clean()`/`full_clean()`) rejects an inline literal:
a ref must contain `/` (it is a KV path) and must never contain `://` (a URL) or `@` (a value or
`user@host` literal). NetBox holds the structure (which node exists on which network with which
serial host); OpenBao holds the secret value, resolved at apply time by the provider. State and
change logs therefore never carry a plaintext credential.

## 3. Consumer note (how the provider reads this)

`tofu-meshcore` reads `MeshNetwork` + `MeshNode` as the SoT for the mesh. For each **companion**
gateway it uses `host_device`/`host_vm` + `serial_device` + `baud` to reach the attached radio, then
drives the remotely administrable nodes (repeaters, room servers) that share the network's radio
plan, authenticating with the password resolved from `admin_password_ref` at apply time — never from
NetBox. `MeshLink` rows are the observed topology the provider (or a poller) can write back; they
are informational, not a desired-state input.

## 4. Verification owed (cannot run offline — no NetBox env in the build host)

The full NetBox Django test run and `makemigrations netbox_meshcore --check --dry-run` require a live
NetBox and are **owed**, not yet run here. `python -m py_compile` passes on every module. Migration
node names were verified against the deployed NetBox tree: `dcim/0001_squashed`,
`extras/0001_squashed`, and `virtualization/0001_squashed_0022` each `replaces` the classic name the
migration depends on (`dcim 0001_initial`, `extras 0001_initial`, `virtualization
0001_virtualization` — note virtualization's initial is **not** `0001_initial`), so Django's
replacement graph remaps the dependency to the squasher.

Re-confirm against the pinned NetBox 4.6:

- the `MeshNode` FK targets serialize (`dcim.device`, `virtualization.virtualmachine`) and the
  migration `dependencies` resolve;
- run `python /opt/netbox/app/netbox/manage.py test netbox_meshcore --keepdb -v2` green.

Open deep-work items are tracked in `todo.json` (live migration verification + full test run, wheel
deploy + grant, seeder, and the `tofu-meshcore` read path).
