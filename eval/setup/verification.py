"""Read-only structural, costing, ownership, duplicate and preservation checks."""
import hashlib
import json

import frappe
from frappe.utils import flt

from eval.setup.common import existing_name,guard,identity
from eval.setup.definitions import COMPANIES,ELECTRONICS,load
from eval.setup.inspection import APP,REPORTS,digest,rows_digest

def verify():
    guard()
    data=load()
    errors=[]
    checks=0
    def check(ok,message):
        nonlocal checks
        checks+=1
        if not ok: errors.append(message)
    for dt,rows in data.items():
        for source in rows:
            check(bool(existing_name(source)),f'Missing {dt}: {source["name"]}')
    if errors: return {'checks':checks,'errors':errors}
    for company,abbr in COMPANIES.items():
        doc=frappe.get_doc('Company',company)
        check(doc.abbr==abbr and doc.country=='India' and doc.default_currency=='INR',f'Company identity: {company}')
        check(doc.enable_perpetual_inventory==1,f'Perpetual inventory: {company}')
        for key in ['default_bank_account','default_cash_account','default_receivable_account','default_payable_account',
                    'default_income_account','default_expense_account','default_inventory_account',
                    'stock_received_but_not_billed','default_operating_cost_account']:
            value=doc.get(key)
            check(bool(value) and frappe.db.get_value('Account',value,'company')==company,f'{company}: {key}')
        for key in ['default_warehouse','default_in_transit_warehouse','default_fg_warehouse','default_wip_warehouse','default_scrap_warehouse']:
            check(frappe.db.get_value('Warehouse',doc.get(key),'company')==company,f'{company}: {key}')
        check(doc.default_holiday_list=='ABC Demonstration Calendar 2026-2027',f'{company}: holiday calendar')
        check(frappe.db.count('Cost Center',{'company':company})==9,f'{company}: cost center count')
        check(frappe.db.count('Warehouse',{'company':company})==6,f'{company}: warehouse count')
    for dt,parent in [('Account','parent_account'),('Cost Center','parent_cost_center'),('Warehouse','parent_warehouse')]:
        for source in data[dt]:
            doc=frappe.get_doc(dt,source['name'])
            check(doc.company==source['company'],f'{dt} company: {doc.name}')
            check(bool(doc.is_group)==bool(source.get('is_group')),f'{dt} group: {doc.name}')
            if source.get(parent):
                check(doc.get(parent)==source[parent],f'{dt} parent: {doc.name}')
                check(frappe.db.get_value(dt,doc.get(parent),'company')==doc.company,f'{dt} parent company: {doc.name}')
            if dt=='Account':
                check(doc.root_type==source['root_type'],f'Account root: {doc.name}')
                check((doc.account_type or '')==(source.get('account_type') or ''),f'Account type: {doc.name}')
                check(doc.account_currency=='INR',f'Account currency: {doc.name}')
            if dt=='Warehouse' and not doc.is_group:
                check(frappe.db.get_value('Account',doc.account,'company')==doc.company,f'Warehouse account: {doc.name}')
    for source in data['Item']:
        doc=frappe.get_doc('Item',source['name'])
        for key in ['item_code','item_group','stock_uom','has_variants','has_serial_no','is_stock_item','is_purchase_item','is_sales_item','variant_of','warranty_period','quality_inspection_template']:
            if key in source: check(str(doc.get(key) or '')==str(source[key] or ''),f'Item {doc.name}: {key}')
        check(not doc.is_sub_contracted_item,f'Subcontracting enabled: {doc.name}')
        check(any(u.uom==doc.stock_uom and flt(u.conversion_factor)==1 for u in doc.uoms),f'Item UOM: {doc.name}')
        for row in doc.item_defaults:
            check(frappe.db.get_value('Warehouse',row.default_warehouse,'company')==row.company,f'Item warehouse company: {doc.name}')
            for key in ['expense_account','income_account','default_inventory_account']:
                check(frappe.db.get_value('Account',row.get(key),'company')==row.company,f'Item account company: {doc.name} {key}')
        actual={(r.attribute,r.attribute_value or '') for r in doc.attributes}
        expected={(r['attribute'],r.get('attribute_value') or '') for r in source['attributes']}
        check(actual==expected,f'Item attributes: {doc.name}')
    costs=[]
    from erpnext.manufacturing.doctype.bom.bom import get_bom_items_as_dict
    for source in data['BOM']:
        doc=frappe.get_doc('BOM',source['name'])
        check(doc.docstatus==1 and doc.is_active==1 and doc.is_default==1,f'BOM status: {doc.name}')
        check(doc.company==source['company'],f'BOM company: {doc.name}')
        check(flt(doc.quantity)==flt(source['quantity']),f'BOM quantity: {doc.name}')
        check(frappe.db.get_value('Item',doc.item,'default_bom')==doc.name,f'Item default BOM: {doc.item}')
        actual={(r.item_code,flt(r.qty),r.uom) for r in doc.items}
        expected={(r['item_code'],flt(r['qty']),r['uom']) for r in source['items']}
        check(actual==expected,f'BOM input quantities/UOM: {doc.name}')
        raw=sum(flt(r.qty)*flt(r.rate) for r in doc.items)
        op=sum(flt(r.time_in_mins)*flt(r.hour_rate)/60 for r in doc.operations)
        check(abs(flt(doc.raw_material_cost)-raw)<0.01,f'BOM material costing: {doc.name}')
        check(abs(flt(doc.operating_cost)-op)<0.01,f'BOM operation costing: {doc.name}')
        check(abs(flt(doc.total_cost)-raw-op)<0.01,f'BOM total costing: {doc.name}')
        check(abs(flt(doc.total_cost)-flt(source['total_cost']))<0.01,f'BOM reference cost: {doc.name}')
        check(len(doc.operations)==len(source['operations']),f'BOM operation count: {doc.name}')
        for row in doc.operations:
            wh=frappe.db.get_value('Workstation',row.workstation,'warehouse')
            check(frappe.db.get_value('Warehouse',wh,'company')==doc.company,f'BOM workstation company: {doc.name}/{row.operation}')
        for row in doc.items:
            check(row.do_not_explode and not row.bom_no,f'Unexpected child BOM: {doc.name}/{row.item_code}')
            price=frappe.db.get_value('Item Price',{'item_code':row.item_code,'price_list':'Standard Buying'},'price_list_rate')
            check(price is not None and abs(flt(price)-flt(row.rate))<0.01,f'BOM input price: {doc.name}/{row.item_code}')
        if doc.company==ELECTRONICS:
            exploded=get_bom_items_as_dict(doc.name,doc.company,qty=1,fetch_exploded=1)
            check(set(exploded)=={r.item_code for r in doc.items},f'Cross-company BOM explosion: {doc.name}')
        costs.append({'bom':doc.name,'company':doc.company,'material_cost':raw,'operating_cost':op,'total_cost':flt(doc.total_cost)})
    for source in data['Workstation']:
        doc=frappe.get_doc('Workstation',source['name'])
        check(abs(flt(doc.hour_rate)-flt(source['hour_rate']))<0.01,f'Workstation rate: {doc.name}')
        check(flt(doc.total_working_hours)==8,f'Workstation hours: {doc.name}')
        check(doc.holiday_list==source['holiday_list'],f'Workstation holidays: {doc.name}')
    for source in data['Item Price']:
        matches=frappe.get_all('Item Price',filters=identity(source),fields=['name','price_list_rate'])
        check(len(matches)==1,f'Duplicate Item Price: {source["item_code"]}/{source["price_list"]}')
        check(len(matches)==1 and abs(flt(matches[0].price_list_rate)-flt(source['price_list_rate']))<0.01,f'Price mismatch: {source["item_code"]}/{source["price_list"]}')
    for dt,flag in [('Supplier','is_internal_supplier'),('Customer','is_internal_customer')]:
        for source in data[dt]:
            doc=frappe.get_doc(dt,source['name'])
            check(doc.default_currency=='INR' and doc.payment_terms==source['payment_terms'],f'Party terms/currency: {doc.name}')
            if source.get(flag):
                check(doc.get(flag)==1 and doc.represents_company==source['represents_company'],f'Internal party representation: {doc.name}')
                check({r.company for r in doc.companies}=={r['company'] for r in source['companies']},f'Internal allowed companies: {doc.name}')
            check({(r.company,r.account) for r in doc.accounts}=={(r['company'],r['account']) for r in source['accounts']},f'Party account mapping: {doc.name}')
    for source in data['Payment Terms Template']:
        doc=frappe.get_doc('Payment Terms Template',source['name'])
        check(abs(sum(flt(r.invoice_portion) for r in doc.terms)-100)<0.001,f'Payment portion: {doc.name}')
    # Contact convenience fields can cause party controllers to create a second
    # contact. Compare business identity, not merely Contact document names.
    for source in data['Contact']:
        candidates=set()
        for link in source['links']:
            candidates.update(frappe.get_all('Dynamic Link',filters={'parenttype':'Contact',
                'link_doctype':link['link_doctype'],'link_name':link['link_name']},pluck='parent'))
        emails={r['email_id'] for r in source['email_ids']}
        matching=[name for name in candidates if emails and
            {r.email_id for r in frappe.get_doc('Contact',name).email_ids}==emails]
        check(matching==[source['name']],f'Duplicate contact identity: {source["name"]}: {matching}')
    for source in data['Quality Inspection Template']:
        doc=frappe.get_doc('Quality Inspection Template',source['name'])
        check(any(r.numeric for r in doc.item_quality_inspection_parameter),f'Quantitative quality check missing: {doc.name}')
        check(any(not r.numeric for r in doc.item_quality_inspection_parameter),f'Qualitative quality check missing: {doc.name}')
    for dt in ['Sales Taxes and Charges Template','Purchase Taxes and Charges Template']:
        for source in data[dt]:
            doc=frappe.get_doc(dt,source['name'])
            check(doc.disabled==1 and doc.is_default==0,f'Tax template review gate: {doc.name}')
            for row in doc.taxes:
                check(frappe.db.get_value('Account',row.account_head,'company')==doc.company,f'Tax account company: {doc.name}')
    for source in data['Role Profile']:
        doc=frappe.get_doc('Role Profile',source['name'])
        check({r.role for r in doc.roles}=={r['role'] for r in source['roles']},f'Role profile: {doc.name}')
    baseline=json.loads((REPORTS/'baseline.json').read_text())
    user_evidence=json.loads((REPORTS/'existing_settings.json').read_text())
    user_names=frappe.get_all('User',pluck='name',order_by='name')
    check(len(user_names)==user_evidence['user_count'] and hashlib.sha256(json.dumps(user_names).encode()).hexdigest()==user_evidence['user_names_sha256'],
        'Existing user identities changed')
    for path,expected in baseline['files'].items():
        check((APP/path).is_file() and hashlib.sha256((APP/path).read_bytes()).hexdigest()==expected,f'Phase 1 source changed: {path}')
    for dt,expected in baseline['transactions'].items():
        check(rows_digest(dt)==expected,f'Transaction data changed: {dt}')
    for dt,expected in baseline['protected'].items():
        if dt=='Has Role':
            # Exclude only newly created profile children. Existing user roles
            # and pre-existing profile children must remain byte-for-byte equal.
            new_profiles=[d['name'] for d in data['Role Profile'] if d['name'] not in baseline['masters']['Role Profile']]
            actual=rows_digest(dt,{'parent':['not in',new_profiles]})
        elif dt=='Property Setter':
            old_rows=json.loads((REPORTS/'existing_settings.json').read_text())[dt]
            new_rows=json.loads(json.dumps(frappe.get_all(dt,fields=['*'],order_by='name'),default=str))
            refreshed={'Item-item_code-hidden','Item-item_code-reqd','Item-naming_series-hidden','Item-naming_series-reqd'}
            def properties(rows):
                return [{k:v for k,v in row.items() if not (row['name'] in refreshed and k in ('creation','modified'))} for row in rows]
            old_props={r['name']:r for r in properties(old_rows)}
            new_props={r['name']:r for r in properties(new_rows)}
            # Company saves create this core setter even though its parent field
            # no longer exists on Purchase Receipt in the installed version.
            controller_setter='Purchase Receipt-provisional_expense_account-hidden'
            if controller_setter not in old_props and controller_setter in new_props:
                setter=new_props[controller_setter]
                check(setter['value']=='1' and setter['is_system_generated']==1
                    and setter['property']=='hidden' and setter['property_type']=='Check'
                    and not frappe.get_meta('Purchase Receipt').has_field('provisional_expense_account'),
                    'Unexpected Company-generated Purchase Receipt property')
                del new_props[controller_setter]
            differences={name:{k:[old_props.get(name,{}).get(k),new_props.get(name,{}).get(k)]
                for k in set(old_props.get(name,{}))|set(new_props.get(name,{}))
                if old_props.get(name,{}).get(k)!=new_props.get(name,{}).get(k)}
                for name in set(old_props)|set(new_props) if old_props.get(name)!=new_props.get(name)}
            check(not differences,'Phase 1 property-setter behavior changed: '+json.dumps(differences))
            continue
        else: actual=rows_digest(dt)
        check(actual==expected,f'Phase 1 configuration changed: {dt}')
    for dt,expected in baseline['phase1_doctypes'].items():
        check(digest(frappe.get_doc('DocType',dt).as_dict())==expected,f'Phase 1 DocType changed: {dt}')
    check(digest(frappe.get_doc('Item','RAM-001').as_dict())==baseline['legacy_item'],'Existing RAM-001 modified')
    check(digest(frappe.get_doc('Supplier','Supplier-1').as_dict())==baseline['legacy_supplier'],'Existing Supplier-1 modified')
    old=baseline['company']
    current=frappe.get_doc('Company',ELECTRONICS)
    for key,value in old.items():
        if value and key not in ['modified','modified_by','lft','rgt']:
            check(str(current.get(key))==str(value),f'Existing company setting overwritten: {key}')
    for dt,filename,enabled in [('Stock Settings','stock_settings_before.json','enable_serial_and_batch_no_for_item'),
        ('Manufacturing Settings','manufacturing_settings_before.json','enable_operations_and_job_cards')]:
        old_settings=json.loads((REPORTS/filename).read_text())
        current=frappe.get_doc(dt)
        check(current.get(enabled)==1,f'{dt} feature disabled: {enabled}')
        for key,value in old_settings.items():
            if key not in (enabled,'modified','modified_by'):
                check(str(current.get(key))==str(value),f'Unrelated setting changed: {dt}.{key}')
    count_by_company={company:{dt:frappe.db.count(dt,{'company':company}) for dt in ['Account','Cost Center','Warehouse','Department','BOM']} for company in COMPANIES}
    return {'checks':checks,'errors':errors,'company_counts':count_by_company,'bom_costs':costs,
        'phase1_preserved':not any('Phase 1' in e or 'Transaction data' in e or 'Existing ' in e for e in errors)}

def run():
    result=verify()
    print(json.dumps(result,indent=2,default=str))
    if result['errors']: raise RuntimeError('ABC master verification failed')
    return result
