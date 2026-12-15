# netbox-meshcore — Agent Operating Guide

Adapted from the sibling `../netbox-database` / `../netbox-federation` plugins (same engineering +
test discipline), re-targeted to a **MeshCore LoRa mesh**.

`netbox-meshcore` is an **AGPL-3.0** NetBox 4.6 plugin: the **native source of truth for a MeshCore
mesh** — its shared radio plan (`MeshNetwork`), its nodes (`MeshNode`: companion / repeater /
room_server / client, plus the reachable host + serial device for a companion gateway), the per-node
admin/guest credentials (as OpenBao path refs), and the observed link graph (`MeshLink`). It is what
the `tofu-meshcore` provider reads to reach and drive remote node management. See **DESIGN.md** for
the full data model and verification owed.

**Core FKs only; one plugin dependency.** This plugin FKs only core NetBox (`dcim.Device` /
`virtualization.VirtualMachine` / `tenancy.Tenant`), and its migrations depend only on core initial
migrations. `validate_openbao_ref` is netbox-services' (N8, card 593: one owner per concept), imported
into `models.py` (where the migrations find it), so `required_plugins = ["netbox_services"]`.

**Secret policy (load-bearing):** an admin/guest password is **never** a field here.
`MeshNode.admin_password_ref` / `guest_password_ref` are **OpenBao path references** — a `clean()`
validator rejects an inline literal (a ref must contain `/`, never `://` or `@`). NetBox holds the
structure; OpenBao holds the secret.

---

## Key Directives / Rules

### DO, ALWAYS:
- If functionality won't work without a parameter, make it a **required positional** parameter.
- Any time you modify a source file, ensure its accompanying test under `netbox_meshcore/tests/`
  contains **comprehensive tests for the change WITHOUT MOCKS**, so `manage.py test netbox_meshcore`
  discovers them, and update any `.md` in the same directory that references it.
- Write concise code (avoid obvious comments; one-liners where possible).
- Every mesh/radio attribute is a **real typed column** — never a JSON blob or `config_context`.
- **SPDX header on every source file**: `# SPDX-License-Identifier: AGPL-3.0-or-later`.

### DO NOT, EVER, UNDER ANY CIRCUMSTANCE:
- Make assumptions, or answer with "is likely", "probably", or "might be".
- Store an admin/guest password (or any secret value) in a model field. Only OpenBao path references.
- Add a plugin dependency beyond netbox-services, or a cross-plugin migration dependency, without
  a ruling on the *NetBox Plugin Map and Conventions* page.
- Use frame-local or thread-local state instead of passing data via parameters.
- Skip a failing test; keep a broken path as a fallback; or re-implement a function in a second
  location to bypass the original. No bandaid fixes.
- **Mock the database, the ORM, the NetBox API test client, or any integration path.** Tests run
  against a **real test database** with real `MeshNetwork` / `MeshNode` / core `dcim.Device` /
  `virtualization.VirtualMachine` rows.

### Python / Django Guidelines:
- Import children of `datetime`: `from datetime import date` — never `import datetime`.
- Package-relative imports inside `netbox_meshcore` (`from .models import MeshNode`); core uses the
  real path (`from dcim.models import Device`).
- FKs to core models in `models.py` use **string labels** (`"dcim.Device"`,
  `"virtualization.VirtualMachine"`) — never import them there.
- Models inherit `netbox.models.NetBoxModel` (custom fields, tags, journaling, GraphQL — free).

---

## Architecture (NetBox 4.6 plugin)

| File | Responsibility |
|------|----------------|
| `__init__.py` | `PluginConfig` — name `netbox_meshcore`, `base_url='meshcore'`, min/max 4.6, no `required_plugins` |
| `choices.py` | `ChoiceSet`s: `MeshRegionChoices` (EU_868/US_915/AU_915/AS_923/IN_865), `MeshNodeRoleChoices` (companion/repeater/room_server/client), `MeshLoopDetectChoices` (off/minimal/moderate/strict), `MeshGpsAdvertChoices` (none/share/prefs), `MeshACLPermChoices` (guest/read_only/read_write/admin — string token; CLI `setperm <pubkey> <0-3>` maps to numeric) |
| `models.py` | `MeshNetwork`, `MeshNode` (companion host/serial + OpenBao-ref `clean()` + repeater/room-server declarative config columns), `MeshNodeACLEntry` (per-subject `setperm` grant, unique + self-ref `clean()`), `MeshLink` (unique pair + self-link `clean()`); `validate_openbao_ref` (re-exported from netbox-services) |
| `migrations/0001_initial.py` | hand-authored (NetBox disables makemigrations in prod); verify with `makemigrations --check --dry-run`; deps: `dcim 0001_initial`, `extras 0001_initial`, `virtualization 0001_virtualization` (each resolved via the deployed squashed initial's `replaces`) |
| `migrations/0002_meshnode_config_and_acl.py` | hand-authored; adds the 24 repeater/room-server config columns to `MeshNode` + the `MeshNodeACLEntry` model; depends only on `netbox_meshcore 0001_initial` |
| `migrations/0003_meshnode_tenant.py` | hand-authored; adds `MeshNode.tenant` FK (`tenancy.Tenant`, PROTECT, null/blank); deps: `netbox_meshcore 0002_meshnode_config_and_acl` + `("tenancy", "0001_initial")` (resolved via tenancy's squashed `0001_squashed_0012` `replaces`) |
| `api/serializers.py`, `api/views.py`, `api/urls.py` | REST (`NetBoxModelViewSet`, `NetBoxRouter`) — routes `mesh-networks` / `mesh-nodes` / `mesh-node-acl-entries` / `mesh-links`; nests dcim/virtualization/tenancy serializers |
| `filtersets.py` | `NetBoxModelFilterSet` per model (explicit `<fk>_id`, `role`/`region`, `search()`); `MeshNode` also mixes in `tenancy.filtersets.TenancyFilterSet` (`tenant`/`tenant_id`/`tenant_group`/`tenant_group_id`) |
| `tables.py`, `forms.py`, `navigation.py`, `views.py`, `urls.py` | UI (generic NetBox views; `_routes()` helper; PluginMenu group "MeshCore") |
| `graphql/__init__.py` | placeholder (auto GraphQL via `NetBoxModel`) |

### Model
- **MeshNetwork**: `name`(uniq)·`region`·`frequency`(MHz)·`bandwidth`(kHz)·`spreading_factor`·
  `coding_rate`·`description`. The shared radio plan.
- **MeshNode** (FK `mesh_network` CASCADE, `related_name="nodes"`): `name`·`role`·`public_key`(uniq)·
  `tenant` (native NetBox `tenancy.Tenant`, FK **PROTECT**, `related_name="meshcore_nodes"`, nullable/
  blank = unowned; the operator/customer owning the node)·
  `tx_power`(dBm)·`advert_interval`(s, nullable)·`admin_password_ref`/`guest_password_ref` (OpenBao
  paths, nullable, `clean()`-validated)·`latitude`/`longitude` (nullable). Companion only:
  `host_device`("dcim.Device", SET_NULL) XOR `host_vm`("virtualization.VirtualMachine", SET_NULL) +
  `serial_device` + `baud`. `clean()`: companion requires serial + one host; non-companion forbids
  all four host/serial fields. **Repeater/room-server declarative config** (all nullable/blank =
  UNMANAGED → inherit firmware default; each maps to a MeshCore CLI verb realized by tofu-meshcore;
  `clean()` does NOT hard-forbid on other roles): `owner_info`·`repeat`·`flood_advert_interval`(3-168h)·
  `allow_read_only`·`rx_boosted_gain`·`path_hash_mode`(0-2)·`loop_detect`(choices)·`tx_delay`·
  `direct_tx_delay`·`rx_delay` (Decimal 6,2)·`duty_cycle`(1-100)·`airtime_factor`(0-9)·
  `interference_threshold`·`agc_reset_interval`·`multi_acks`·`flood_max`·`flood_max_unscoped`·
  `flood_max_advert` (0-64)·`adc_multiplier`(Decimal 8,4)·`power_saving`·`gps_enabled`·
  `gps_advert_policy`(choices)·`home_region`·`default_region`.
- **MeshNodeACLEntry** (FK `node` CASCADE, `related_name="acl_entries"`): `subject_public_key`·
  `permission`(`MeshACLPermChoices`); one row = one `setperm <pubkey> <0-3>` grant. Unique
  `(node, subject_public_key)`; `clean()` rejects `subject_public_key == node.public_key`.
- **MeshLink** (FK `a`, `b` CASCADE): `snr`·`rssi`·`hops`; unique `(a, b)`; `clean()` bans `a == b`.

---

## Testing (NO MOCKS — real DB, NetBox test framework)

- Tests live in `netbox_meshcore/tests/` (`test_models.py`, `test_api.py`, `test_filtersets.py`).
  Build real rows via `make_network`/`make_node` (`_network`/`_node`) helpers; API `create_data`
  rows use non-companion roles so the companion host gate needs no device.
- `test_models` covers `MeshNetwork` str/unique; `MeshNode` role/color, unique `public_key`,
  companion-requires-serial+one-host, both-hosts rejected, VM host accepted, non-companion forbids
  host/serial, and `admin_password_ref` rejecting an inline literal / URL / `@` while accepting an
  OpenBao path; the new repeater/room-server config columns (round-trip, NULL/"" defaults,
  not-forbidden-on-client); native `tenant` ownership (round-trip + `related_name`, NULL default,
  `PROTECT` on tenant delete); `MeshNodeACLEntry` str/color, permission choices, unique `(node,
  subject)`, self-reference rejection, cascade on node delete; `MeshLink` unique `(a, b)`, self-link
  rejection, and cascade on node delete.
  `test_api` runs the CRUD mixins per model (incl. `MeshNodeACLEntry`) plus a `MeshNode` PATCH
  exercising several new config fields and a `tenant` create/PATCH asserting the nested tenant in the
  response; `test_filtersets` covers `region`/`role`/`loop_detect` choice filters, FK-id scoping,
  region-through-network, `tenant_id`/`tenant`-slug scoping, the ACL filterset (`node_id`/
  `permission`/`subject_public_key`/`search`), and `search()`.
- **Run**: `python /opt/netbox/app/netbox/manage.py test netbox_meshcore --keepdb -v2`.
- **Verification owed (cannot run offline — no NetBox env in the build host):**
  `makemigrations netbox_meshcore --check --dry-run` on an ephemeral NetBox, and a full test run.
  Re-confirm the FK-target serialization (`dcim.device`, `virtualization.virtualmachine`,
  `tenancy.tenant`) and the migration `dependencies`. `py_compile` passes on every module today.
- **Never skip a failing test** — fix the root cause.

---

## Licensing
- **AGPL-3.0-or-later**, SPDX header in every file (SOP → *Code Quality and Testing*).

## Gate and ratchets

Never run lint, type checks or tests on the desktop. The gate runs on a build runner under a Chief of Staff GO, on an
ephemeral NetBox at prod's release with every SI 186 plugin loaded (SOP *Testing a NetBox Plugin on a Build Runner*),
in two tiers; the slow tier runs only once the fast tier is green at that SHA.

- **Fast:** `tools/test_ratchet.py`, `ruff format --check` (zero diff, hard), then the measured metrics: `ruff check`,
  `basedpyright --strict` (app and tests counted apart), `--verifytypes` (needs `netbox_meshcore/py.typed`), `vulture
  --min-confidence 80` and `tools/ratchet.py scan`; then `tools/ratchet.py check fast`.
- **Slow:** `makemigrations netbox_meshcore --check --dry-run`, the suite under coverage (`[tool.coverage]` in
  `pyproject.toml`), then `tools/ratchet.py check slow` and `final`.

`.ratchet-baseline.json` holds every metric; a metric may improve and never regress. The gate never writes the
baseline: a seed or an improvement fails the run with the whole baseline printed between `RATCHET_BASELINE_BEGIN` and
`RATCHET_BASELINE_END`, and that block is committed as the new baseline. `tools/ratchet.py` and `tools/test_ratchet.py`
are byte-identical copies of netbox-host's reference (checked by md5); change them there first.
