"""Company-specific resources and submitted BOMs; no production transactions."""
from eval.setup.definitions import ELECTRONICS
import frappe

def create(data,writer):
    writer.fill_missing(frappe.get_doc('Manufacturing Settings'),{'enable_operations_and_job_cards':1})
    for dt in ['Workstation Operating Component','Workstation Type','Workstation','Operation','Routing']:
        writer.ensure_all(data,dt)
    # Prices exist before BOM validation so ERPNext recomputes all input costs.
    writer.ensure_all(data,'Item Price')
    for source in sorted(data['BOM'],key=lambda d:(d['company']==ELECTRONICS,d['name'])):
        writer.ensure(source)

