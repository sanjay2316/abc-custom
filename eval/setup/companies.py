"""Company controllers create the standard chart, warehouses and departments."""
import frappe
from eval.setup.definitions import COMPANIES

def create(data,writer):
    for dt in ['Holiday List','Fiscal Year','Terms and Conditions','Warehouse Type']:
        writer.ensure_all(data,dt)
    for source in data['Company']:
        writer.ensure({key:source[key] for key in ['doctype','name','company_name','abbr','country','default_currency',
            'create_chart_of_accounts_based_on','chart_of_accounts','existing_company','enable_perpetual_inventory'] if key in source})

def defaults(data,writer):
    for source in data['Company']:
        doc=frappe.get_doc('Company',source['name'])
        values={key:value for key,value in source.items() if key.startswith('default_') or key in (
            'cost_center','round_off_cost_center','stock_received_but_not_billed','stock_adjustment_account',
            'expenses_included_in_valuation','round_off_account','write_off_account','exchange_gain_loss_account')}
        writer.fill_missing(doc,values)
        if not doc.enable_perpetual_inventory:
            raise RuntimeError(f'Perpetual inventory is disabled for {doc.name}; existing policy cannot be overwritten')

def warehouses(data,writer):
    writer.ensure_all(data,'Warehouse','parent_warehouse')
    for source in data['Warehouse']:
        if not source.get('is_group'):
            doc=frappe.get_doc('Warehouse',source['name'])
            writer.fill_missing(doc,{'account':'Stock In Hand - '+COMPANIES[doc.company]})

