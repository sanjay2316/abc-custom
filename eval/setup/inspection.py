"""Read-only target inspection and preservation fingerprints (no user secrets)."""
import hashlib
import json
import subprocess
from pathlib import Path

import frappe

APP = Path(__file__).resolve().parents[2]
REPORTS = APP / 'docs' / 'phase_2_1'
TRANSACTIONS = ['Purchase Order','Purchase Receipt','Purchase Invoice','Sales Order','Delivery Note',
    'Sales Invoice','Stock Entry','Stock Ledger Entry','GL Entry','Payment Entry','Journal Entry',
    'Work Order','Job Card','Serial No','Serial and Batch Bundle','Quality Inspection','PO Processing']
PROTECTED = ['Client Script','Server Script','Custom Field','Property Setter','Custom DocPerm',
    'Role','Has Role','User Permission','Print Format','Page','Report']

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, default=str).encode()).hexdigest()

def rows_digest(dt, filters=None):
    rows = frappe.get_all(dt, filters=filters or {}, fields=['*'], order_by='name')
    return {'count': len(rows), 'sha256': digest(rows)}

def snapshot():
    from eval.setup.definitions import load
    data = load()
    tracked = subprocess.check_output(['git','ls-files'], cwd=APP, text=True).splitlines()
    return {
        'site': frappe.local.site,
        'apps': frappe.get_installed_apps(),
        'files': {p: hashlib.sha256((APP/p).read_bytes()).hexdigest() for p in tracked if (APP/p).is_file()},
        'transactions': {dt: rows_digest(dt) for dt in TRANSACTIONS if frappe.db.exists('DocType',dt)},
        'protected': {dt: rows_digest(dt) for dt in PROTECTED if frappe.db.exists('DocType',dt)},
        'phase1_doctypes': {dt: digest(frappe.get_doc('DocType',dt).as_dict()) for dt in ['PO Processing','PO Processing Item']},
        'masters': {dt: frappe.get_all(dt, pluck='name', order_by='name') for dt in data},
        'company': frappe.get_doc('Company','A Better Computer').as_dict(),
        'legacy_item': digest(frappe.get_doc('Item','RAM-001').as_dict()),
        'legacy_supplier': digest(frappe.get_doc('Supplier','Supplier-1').as_dict()),
    }

def baseline():
    from eval.setup.common import guard
    guard()
    path = REPORTS/'baseline.json'
    if path.exists():
        raise RuntimeError('Baseline already exists; refusing to replace preservation evidence')
    REPORTS.mkdir(parents=True, exist_ok=True)
    result = snapshot()
    path.write_text(json.dumps(result,indent=2,default=str)+'\n')
    print(json.dumps({'baseline':str(path),'counts':{dt:len(v) for dt,v in result['masters'].items()},
        'transactions':{dt:v['count'] for dt,v in result['transactions'].items()}}))

def metadata():
    from eval.setup.definitions import load
    result = {}
    for dt in load():
        meta=frappe.get_meta(dt)
        result[dt]={'autoname':meta.autoname,'required':[f.fieldname for f in meta.fields if f.reqd],
            'links':{f.fieldname:f.options for f in meta.fields if f.fieldtype in ('Link','Dynamic Link','Table','Table MultiSelect')}}
    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS/'target_metadata.json').write_text(json.dumps(result,indent=2)+'\n')
    print('Target metadata inspected: '+str(len(result))+' DocTypes')

def confirm_rollback():
    before=json.loads((REPORTS/'baseline.json').read_text())
    differences={dt:frappe.db.count(dt)-len(names) for dt,names in before['masters'].items() if frappe.db.count(dt)!=len(names)}
    print(json.dumps({'master_count_differences_after_rollback':differences}))
    if differences: raise RuntimeError('Unexpected persisted records after rollback')
    path=REPORTS/'stock_settings_before.json'
    if not path.exists(): path.write_text(json.dumps(frappe.get_doc('Stock Settings').as_dict(),indent=2,default=str)+'\n')
    path=REPORTS/'manufacturing_settings_before.json'
    if not path.exists(): path.write_text(json.dumps(frappe.get_doc('Manufacturing Settings').as_dict(),indent=2,default=str)+'\n')

def capture_existing_semantics():
    path=REPORTS/'existing_settings.json'
    if path.exists(): raise RuntimeError('Existing settings evidence already captured')
    data={dt:frappe.get_all(dt,fields=['*'],order_by='name') for dt in ['Property Setter','Custom DocPerm']}
    user_names=frappe.get_all('User',pluck='name',order_by='name')
    data['user_count']=len(user_names)
    data['user_names_sha256']=hashlib.sha256(json.dumps(user_names).encode()).hexdigest()
    path.write_text(json.dumps(data,indent=2,default=str)+'\n')
    print('Captured existing property and permission settings')

def inspect_settings_effect():
    before=json.loads((REPORTS/'existing_settings.json').read_text())['Property Setter']
    try:
        doc=frappe.get_doc('Stock Settings')
        doc.enable_serial_and_batch_no_for_item=1
        doc.save()
        after=frappe.get_all('Property Setter',fields=['*'],order_by='name')
        old={r['name']:r for r in before}
        changes=[]
        for row in after:
            prior=old.pop(row['name'],{})
            diff={k:{'before':prior.get(k),'after':v} for k,v in row.items() if str(prior.get(k))!=str(v)}
            if diff: changes.append({'name':row['name'],'changes':diff})
        print(json.dumps({'property_setter_changes':changes,'removed':list(old)},indent=2,default=str))
    finally:
        frappe.db.rollback()

def contact_audit():
    from eval.setup.definitions import load
    baseline=json.loads((REPORTS/'baseline.json').read_text())
    expected={d['name']:d for d in load()['Contact']}
    generated=[]
    for name in frappe.get_all('Contact',pluck='name',order_by='name'):
        if name in expected or name in baseline['masters']['Contact']: continue
        doc=frappe.get_doc('Contact',name)
        links={(r.link_doctype,r.link_name) for r in doc.links}
        emails={r.email_id for r in doc.email_ids}
        candidates=[]
        for target in expected.values():
            target_links={(r['link_doctype'],r['link_name']) for r in target['links']}
            target_emails={r['email_id'] for r in target['email_ids']}
            if links & target_links and emails==target_emails:
                candidates.append(target['name'])
        generated.append({'name':name,'first_name':doc.first_name,'same_party_and_email_as':candidates})
    plan={'site':frappe.local.site,'duplicate_contacts':generated,'protected_baseline_contacts':baseline['masters']['Contact'],
        'reason':'ERPNext supplier/customer controllers generated primary contacts before explicit source contacts were inserted.',
        'proposal':'Merge each generated contact into its unique same-party/same-email reference contact using standard Frappe rename/merge.'}
    (REPORTS/'contact-merge-plan.json').write_text(json.dumps(plan,indent=2)+'\n')
    print(json.dumps(generated,indent=2))
