# SPDX-License-Identifier: AGPL-3.0-or-later
from netbox.views import generic

from . import filtersets, forms, models, tables
from .detail import GenericDetailView


class MeshNetworkView(GenericDetailView):
    queryset = models.MeshNetwork.objects.all()


class MeshNetworkListView(generic.ObjectListView):
    queryset = models.MeshNetwork.objects.all()
    table = tables.MeshNetworkTable
    filterset = filtersets.MeshNetworkFilterSet
    filterset_form = forms.MeshNetworkFilterForm


class MeshNetworkEditView(generic.ObjectEditView):
    queryset = models.MeshNetwork.objects.all()
    form = forms.MeshNetworkForm


class MeshNetworkDeleteView(generic.ObjectDeleteView):
    queryset = models.MeshNetwork.objects.all()


class MeshNetworkBulkDeleteView(generic.BulkDeleteView):
    queryset = models.MeshNetwork.objects.all()
    table = tables.MeshNetworkTable


class MeshNodeView(GenericDetailView):
    queryset = models.MeshNode.objects.all()


class MeshNodeListView(generic.ObjectListView):
    queryset = models.MeshNode.objects.all()
    table = tables.MeshNodeTable
    filterset = filtersets.MeshNodeFilterSet
    filterset_form = forms.MeshNodeFilterForm


class MeshNodeEditView(generic.ObjectEditView):
    queryset = models.MeshNode.objects.all()
    form = forms.MeshNodeForm


class MeshNodeDeleteView(generic.ObjectDeleteView):
    queryset = models.MeshNode.objects.all()


class MeshNodeBulkDeleteView(generic.BulkDeleteView):
    queryset = models.MeshNode.objects.all()
    table = tables.MeshNodeTable


class MeshNodeACLEntryView(GenericDetailView):
    queryset = models.MeshNodeACLEntry.objects.all()


class MeshNodeACLEntryListView(generic.ObjectListView):
    queryset = models.MeshNodeACLEntry.objects.all()
    table = tables.MeshNodeACLEntryTable
    filterset = filtersets.MeshNodeACLEntryFilterSet
    filterset_form = forms.MeshNodeACLEntryFilterForm


class MeshNodeACLEntryEditView(generic.ObjectEditView):
    queryset = models.MeshNodeACLEntry.objects.all()
    form = forms.MeshNodeACLEntryForm


class MeshNodeACLEntryDeleteView(generic.ObjectDeleteView):
    queryset = models.MeshNodeACLEntry.objects.all()


class MeshNodeACLEntryBulkDeleteView(generic.BulkDeleteView):
    queryset = models.MeshNodeACLEntry.objects.all()
    table = tables.MeshNodeACLEntryTable


class MeshLinkView(GenericDetailView):
    queryset = models.MeshLink.objects.all()


class MeshLinkListView(generic.ObjectListView):
    queryset = models.MeshLink.objects.all()
    table = tables.MeshLinkTable
    filterset = filtersets.MeshLinkFilterSet
    filterset_form = forms.MeshLinkFilterForm


class MeshLinkEditView(generic.ObjectEditView):
    queryset = models.MeshLink.objects.all()
    form = forms.MeshLinkForm


class MeshLinkDeleteView(generic.ObjectDeleteView):
    queryset = models.MeshLink.objects.all()


class MeshLinkBulkDeleteView(generic.BulkDeleteView):
    queryset = models.MeshLink.objects.all()
    table = tables.MeshLinkTable
