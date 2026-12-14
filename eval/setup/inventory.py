"""Template first, followed by purchased items, assemblies and variants."""
import frappe

def create(data,writer):
    # v16.62 requires this standard feature switch before serialised items can
    # be saved. Existing items keep their individual serial/batch settings.
    writer.fill_missing(frappe.get_doc('Stock Settings'),{'enable_serial_and_batch_no_for_item':1})
    writer.ensure_all(data,'UOM')
    writer.ensure_all(data,'Brand')
    writer.ensure_all(data,'Item Group','parent_item_group')
    writer.ensure_all(data,'Item Attribute')
    for source in sorted(data['Item'],key=lambda d:(bool(d.get('variant_of')),not d.get('has_variants'),d['name'])):
        writer.ensure(source)

