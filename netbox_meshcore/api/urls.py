# SPDX-License-Identifier: AGPL-3.0-or-later
from netbox.api.routers import NetBoxRouter

from . import views

app_name = "netbox_meshcore"

router: NetBoxRouter = NetBoxRouter()
router.register("mesh-networks", views.MeshNetworkViewSet)
router.register("mesh-nodes", views.MeshNodeViewSet)
router.register("mesh-node-acl-entries", views.MeshNodeACLEntryViewSet)
router.register("mesh-links", views.MeshLinkViewSet)

urlpatterns = router.urls
