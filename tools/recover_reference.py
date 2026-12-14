"""One-time, read-only recovery of explicitly selected public demo master definitions."""
import json
from pathlib import Path
import pymysql

ROOT=Path('/home/sanjayh')
BENCH=ROOT/'frappe16-bench-new'
import argparse
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output',required=True,type=Path,help='New destination file; existing files are never replaced')
OUTPUT=parser.parse_args().output.resolve()
if OUTPUT.exists(): raise RuntimeError('Refusing to replace an existing recovery file')
OUTPUT.parent.mkdir(parents=True,exist_ok=True)
cfg=json.loads((BENCH/'sites/common_site_config.json').read_text())
cfg.update(json.loads((BENCH/'sites/site1.local/site_config.json').read_text()))
db=pymysql.connect(host=cfg.get('db_host','127.0.0.1'),port=int(cfg.get('db_port',3306)),user=cfg.get('db_user',cfg['db_name']),password=cfg['db_password'],database=cfg['db_name'],cursorclass=pymysql.cursors.DictCursor)
types=['Brand','Tax Category','Company','Fiscal Year','Account','Cost Center','Warehouse','Warehouse Type','Department','Holiday List','Item Group','UOM','Item Attribute','Item','Operation','Workstation','Workstation Type','Workstation Operating Component','Routing','BOM','Supplier Group','Customer Group','Territory','Supplier','Customer','Address','Contact','Payment Term','Payment Terms Template','Terms and Conditions','Price List','Item Price','Quality Inspection Parameter','Quality Inspection Template','Role Profile','Sales Taxes and Charges Template','Purchase Taxes and Charges Template']
metadata={}
for app in ['frappe','erpnext']:
    for path in (BENCH/'apps'/app/app).glob('**/doctype/*/*.json'):
        try:
            meta=json.loads(path.read_text())
            if isinstance(meta,dict) and meta.get('doctype')=='DocType': metadata[meta['name']]=meta
        except (ValueError,UnicodeDecodeError): pass
exclude={'image','website_image','signature','tax_id','gstin','pan','company_logo','attach_document','email_signature','user','user_id','primary_contact','customer_primary_contact','supplier_primary_contact','customer_primary_address','supplier_primary_address','company_address','default_letter_head','letter_head'}
def read(cur,dt,where='',args=(),child=False):
    cur.execute(f'SELECT * FROM `tab{dt}` {where} ORDER BY '+('idx' if child else 'name'),args)
    rows=cur.fetchall()
    result=[]
    for row in rows:
        doc={'doctype':dt}
        if not child: doc['name']=row['name']
        for f in metadata[dt]['fields']:
            key=f['fieldname']
            if key in exclude or f['fieldtype'] in ['Password','Attach','Attach Image']: continue
            if f['fieldtype'] in ['Table','Table MultiSelect']:
                doc[key]=read(cur,f['options'],'WHERE parent=%s AND parenttype=%s AND parentfield=%s',(row['name'],dt,key),True)
            elif key in row and row[key] is not None: doc[key]=row[key]
        if dt=='BOM': doc['reference_docstatus']=row['docstatus']
        result.append(doc)
    return result
with db.cursor() as cur:
    cur.execute('SET SESSION TRANSACTION READ ONLY')
    cur.execute('START TRANSACTION READ ONLY')
    data={dt:read(cur,dt) for dt in types}
    used_uoms={d['stock_uom'] for d in data['Item']} | {'Nos','Hour'}
    data['UOM']=[d for d in data['UOM'] if d['name'] in used_uoms]
    data['Role Profile']=[d for d in data['Role Profile'] if d['name'].startswith('ABC ')]
    data['Operation']=[d for d in data['Operation'] if d['name']!='Assembly']
db.rollback()
db.close()
OUTPUT.write_text(json.dumps(data,indent=2,default=str)+'\n')
print('Recovered master definitions:', {dt:len(v) for dt,v in data.items()})
