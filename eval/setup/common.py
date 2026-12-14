"""Target guard, dependency ordering and non-destructive Document API helpers."""
from pathlib import Path

import frappe
from frappe.utils import cint, flt

TARGET_BENCH=Path('/home/sanjayh/frappe16-bench')
TARGET_SITE='frappe.finaleval'
OMIT={'lft','rgt','old_parent','reference_docstatus','opening_stock','total_projected_qty',
      'primary_address','address_display','contact_display','contact_html','address_html'}

def guard():
    if frappe.local.site!=TARGET_SITE or Path(frappe.get_app_path('eval')).resolve()!=TARGET_BENCH/'apps/eval/eval':
        raise RuntimeError('ABC setup is restricted to frappe16-bench / frappe.finaleval')
    if set(frappe.get_installed_apps())!={'frappe','erpnext','eval'}:
        raise RuntimeError('Installed apps changed; review compatibility before running')
    if not cint(frappe.db.get_single_value('System Settings','setup_complete')):
        raise RuntimeError('ERPNext setup must be completed first')

def clean(source, dt=None):
    dt=dt or source['doctype']
    result={'doctype':dt}
    meta=frappe.get_meta(dt)
    if source.get('name'): result['name']=source['name']
    for key,value in source.items():
        if key in OMIT or key in ('doctype','name'): continue
        field=meta.get_field(key)
        if not field or field.fieldtype in ('Password','Attach','Attach Image'): continue
        if field.fieldtype in ('Table','Table MultiSelect'):
            result[key]=[clean(row,field.options) for row in value]
        elif field.fieldtype in ('Check','Int'): result[key]=cint(value)
        elif field.fieldtype in ('Float','Currency','Percent'): result[key]=flt(value)
        else: result[key]=value
    return result

def identity(source):
    if source['doctype']=='Item Price':
        keys=['item_code','price_list','currency','uom','valid_from','valid_upto','supplier','customer','batch_no','packing_unit']
        return {k:source[k] if source.get(k) not in (None,'') else ['is','not set']
                for k in keys if frappe.get_meta('Item Price').has_field(k)}
    return source['name']

def existing_name(source):
    return frappe.db.exists(source['doctype'],identity(source))

def ordered(records,parent_field):
    pending={d['name']:d for d in records}
    while pending:
        ready=[d for d in pending.values() if not d.get(parent_field) or d[parent_field] not in pending]
        if not ready: raise RuntimeError('Circular master hierarchy: '+str(list(pending)))
        for d in ready:
            yield d
            del pending[d['name']]

class Writer:
    def __init__(self):
        self.events=[]

    def ensure(self,source):
        dt=source['doctype']
        name=existing_name(source)
        if name:
            # Protect company ownership and essential identity instead of silently
            # binding a same-named master to a different existing company/item.
            current=frappe.get_doc(dt,name)
            for key in ['company','abbr','stock_uom','variant_of','item','currency','represents_company']:
                expected=source.get(key)
                if expected and current.meta.has_field(key) and current.get(key)!=expected:
                    raise RuntimeError(f'{dt} {name}: conflicting {key}: {current.get(key)!r} != {expected!r}')
            if dt=='Item Price' and abs(flt(current.price_list_rate)-flt(source['price_list_rate']))>0.005:
                raise RuntimeError(f'Existing price conflicts: {source["item_code"]} / {source["price_list"]}')
            self.events.append({'doctype':dt,'name':name,'action':'skipped'})
            return current
        payload=clean(source)
        if dt=='Item Price': payload.pop('name',None)
        doc=frappe.get_doc(payload)
        try:
            doc.insert()
            if dt=='BOM': doc.submit()
        except Exception:
            print(f'Failed creating {dt}: {source.get("name")}')
            raise
        if dt!='Item Price' and doc.name!=source['name']:
            raise RuntimeError(f'Unexpected name for {dt}: {doc.name}; expected {source["name"]}')
        self.events.append({'doctype':dt,'name':doc.name,'action':'created'})
        return doc

    def ensure_all(self,data,dt,parent_field=None):
        rows=ordered(data[dt],parent_field) if parent_field else data[dt]
        for source in rows: self.ensure(source)
        print(f'{dt}: {len(data[dt])} definitions processed')

    def fill_missing(self,doc,values):
        changes={key:value for key,value in values.items() if value not in (None,'') and doc.meta.has_field(key) and not doc.get(key)}
        if changes:
            doc.update(changes)
            doc.save()
            self.events.append({'doctype':doc.doctype,'name':doc.name,'action':'filled_missing','fields':list(changes)})
