"""Run explicitly with bench --site frappe.finaleval execute eval.setup.master_data.run."""
import gzip
import hashlib
import json
import tarfile
from collections import Counter
from pathlib import Path

import frappe
from frappe.utils import cint

from eval.setup import accounting,buying_selling,companies,inventory,manufacturing
from eval.setup.common import TARGET_BENCH,Writer,existing_name,guard
from eval.setup.definitions import load
from eval.setup.inspection import REPORTS

def verify_backup():
    receipt=json.loads((REPORTS/'backup.json').read_text())
    base=TARGET_BENCH/'sites/frappe.finaleval/private/backups'
    for name,expected in receipt['files'].items():
        path=base/name
        if path.parent!=base or not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=expected:
            raise RuntimeError('Missing or changed backup artifact: '+name)
        if name.endswith('.gz'):
            with gzip.open(path,'rb') as stream:
                while stream.read(1024*1024): pass
        elif name.endswith('.tar'):
            with tarfile.open(path) as archive:
                for member in archive:
                    if member.isfile():
                        with archive.extractfile(member) as stream:
                            while stream.read(1024*1024): pass
    return receipt['prefix']

def preflight():
    guard()
    data=load()
    result={'site':frappe.local.site,'read_only':True,'records':{},'unsupported_fields':[],'missing_links':[]}
    result['required_settings']={dt:{key:{'current':frappe.db.get_single_value(dt,key),'required':1}}
        for dt,key in [('Stock Settings','enable_serial_and_batch_no_for_item'),
                       ('Manufacturing Settings','enable_operations_and_job_cards')]}
    planned={(dt,d['name']) for dt,rows in data.items() for d in rows}
    def inspect(doc):
        meta=frappe.get_meta(doc['doctype'])
        for key,value in doc.items():
            field=meta.get_field(key)
            if not field:
                if key not in ('name','doctype'):
                    result['unsupported_fields'].append(doc['doctype']+'.'+key)
                continue
            if field.fieldtype in ('Table','Table MultiSelect'):
                for row in value: inspect(dict(row,doctype=field.options))
            elif field.fieldtype=='Link' and value and (field.options,value) not in planned and not frappe.db.exists(field.options,value):
                result['missing_links'].append({'doctype':doc['doctype'],'field':key,'target':field.options,'name':value})
    for dt,rows in data.items():
        present=sum(bool(existing_name(d)) for d in rows)
        result['records'][dt]={'target':len(rows),'existing':present,'missing':len(rows)-present}
        for d in rows: inspect(d)
    result['unsupported_fields']=sorted(set(result['unsupported_fields']))
    # No DB writes, inserts or controller execution in preflight.
    print(json.dumps(result,indent=2,default=str))
    return result

def run(dry_run=False):
    if cint(dry_run): return preflight()
    guard()
    backup=verify_backup()
    if not (REPORTS/'baseline.json').exists(): raise RuntimeError('Capture preservation baseline before running')
    data=load()
    writer=Writer()
    before={dt:frappe.db.count(dt) for dt in data}
    try:
        companies.create(data,writer)
        accounting.create(data,writer)
        companies.warehouses(data,writer)
        companies.defaults(data,writer)
        buying_selling.create(data,writer)
        for dt in ['Quality Inspection Parameter','Quality Inspection Template']:
            writer.ensure_all(data,dt)
        inventory.create(data,writer)
        manufacturing.create(data,writer)
        accounting.taxes(data,writer)
        writer.ensure_all(data,'Role Profile')
        from eval.setup.verification import verify
        verification=verify()
        if verification['errors']:
            raise RuntimeError('Verification failed: '+json.dumps(verification['errors']))
        after={dt:frappe.db.count(dt) for dt in data}
        result={'site':frappe.local.site,'backup':backup,'before':before,'after':after,
            'events':writer.events,'verification':verification}
        frappe.db.commit()
    except Exception:
        frappe.db.rollback()
        print('ABC setup failed; the database transaction was rolled back.')
        raise
    # Append-only run evidence; never replace the first successful run.
    REPORTS.mkdir(parents=True,exist_ok=True)
    index=1
    while (REPORTS/f'run_{index}.json').exists(): index+=1
    (REPORTS/f'run_{index}.json').write_text(json.dumps(result,indent=2,default=str)+'\n')
    print(json.dumps({'run':index,'actions':dict(Counter(e['action'] for e in writer.events)),
        'checks':verification['checks'],'errors':verification['errors']}))
    return {'run':index,'status':'passed'}
