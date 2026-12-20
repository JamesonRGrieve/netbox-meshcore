# SPDX-License-Identifier: AGPL-3.0-or-later
from __future__ import annotations

from typing import TYPE_CHECKING

from netbox.views import generic

from . import filtersets, forms, models, tables
from .detail import GenericDetailView

if TYPE_CHECKING:
    from django.db.models import QuerySet


class MeshNetworkView(GenericDetailView):
    queryset: QuerySet[models.MeshNetwork] = models.MeshNetwork.objects.all()


class MeshNetworkListView(generic.ObjectListView):
    queryset: QuerySet[models.MeshNetwork] = models.MeshNetwork.objects.all()
    table = tables.MeshNetworkTable
    filterset = filtersets.MeshNetworkFilterSet
    filterset_form = forms.MeshNetworkFilterForm


class MeshNetworkEditView(generic.ObjectEditView):
    queryset: QuerySet[models.MeshNetwork] = models.MeshNetwork.objects.all()
    form = forms.MeshNetworkForm


class MeshNetworkDeleteView(generic.ObjectDeleteView):
    queryset: QuerySet[models.MeshNetwork] = models.MeshNetwork.objects.all()


class MeshNetworkBulkDeleteView(generic.BulkDeleteView):
    queryset: QuerySet[models.MeshNetwork] = models.MeshNetwork.objects.all()
    table = tables.MeshNetworkTable


class MeshNodeView(GenericDetailView):
    queryset: QuerySet[models.MeshNode] = models.MeshNode.objects.all()


class MeshNodeListView(generic.ObjectListView):
    queryset: QuerySet[models.MeshNode] = models.MeshNode.objects.all()
    table = tables.MeshNodeTable
    filterset = filtersets.MeshNodeFilterSet
    filterset_form = forms.MeshNodeFilterForm


class MeshNodeEditView(generic.ObjectEditView):
    queryset: QuerySet[models.MeshNode] = models.MeshNode.objects.all()
    form = forms.MeshNodeForm


class MeshNodeDeleteView(generic.ObjectDeleteView):
    queryset: QuerySet[models.MeshNode] = models.MeshNode.objects.all()


class MeshNodeBulkDeleteView(generic.BulkDeleteView):
    queryset: QuerySet[models.MeshNode] = models.MeshNode.objects.all()
    table = tables.MeshNodeTable


class MeshNodeACLEntryView(GenericDetailView):
    queryset: QuerySet[models.MeshNodeACLEntry] = models.MeshNodeACLEntry.objects.all()


class MeshNodeACLEntryListView(generic.ObjectListView):
    queryset: QuerySet[models.MeshNodeACLEntry] = models.MeshNodeACLEntry.objects.all()
    table = tables.MeshNodeACLEntryTable
    filterset = filtersets.MeshNodeACLEntryFilterSet
    filterset_form = forms.MeshNodeACLEntryFilterForm


class MeshNodeACLEntryEditView(generic.ObjectEditView):
    queryset: QuerySet[models.MeshNodeACLEntry] = models.MeshNodeACLEntry.objects.all()
    form = forms.MeshNodeACLEntryForm


class MeshNodeACLEntryDeleteView(generic.ObjectDeleteView):
    queryset: QuerySet[models.MeshNodeACLEntry] = models.MeshNodeACLEntry.objects.all()


class MeshNodeACLEntryBulkDeleteView(generic.BulkDeleteView):
    queryset: QuerySet[models.MeshNodeACLEntry] = models.MeshNodeACLEntry.objects.all()
    table = tables.MeshNodeACLEntryTable


class MeshLinkView(GenericDetailView):
    queryset: QuerySet[models.MeshLink] = models.MeshLink.objects.all()


class MeshLinkListView(generic.ObjectListView):
    queryset: QuerySet[models.MeshLink] = models.MeshLink.objects.all()
    table = tables.MeshLinkTable
    filterset = filtersets.MeshLinkFilterSet
    filterset_form = forms.MeshLinkFilterForm


class MeshLinkEditView(generic.ObjectEditView):
    queryset: QuerySet[models.MeshLink] = models.MeshLink.objects.all()
    form = forms.MeshLinkForm


class MeshLinkDeleteView(generic.ObjectDeleteView):
    queryset: QuerySet[models.MeshLink] = models.MeshLink.objects.all()


class MeshLinkBulkDeleteView(generic.BulkDeleteView):
    queryset: QuerySet[models.MeshLink] = models.MeshLink.objects.all()
    table = tables.MeshLinkTable
