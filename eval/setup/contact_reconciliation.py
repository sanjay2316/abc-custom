"""One-time, user-approved reconciliation of the 13 audited demo contacts."""
import json

import frappe

from eval.setup.common import guard
from eval.setup.definitions import load
from eval.setup.inspection import REPORTS,digest
from eval.setup.verification import verify

def run():
    """Not called by setup. Applies only the exact separately approved manifest."""
    guard()
    plan=json.loads((REPORTS/'contact-merge-plan.json').read_text())
    baseline=json.loads((REPORTS/'baseline.json').read_text())
    expected={d['name'] for d in load()['Contact']}
    protected=set(baseline['masters']['Contact'])
    if plan['site']!=frappe.local.site or len(plan['duplicate_contacts'])!=13:
        raise RuntimeError('The approved manifest must contain exactly 13 target-site demo duplicates')
    path=REPORTS/'contact-reconciliation.json'
    if path.exists() and any(frappe.db.exists('Contact',e['name']) for e in plan['duplicate_contacts']):
        raise RuntimeError('Prior reconciliation evidence exists; new duplicate records need a fresh review')
    old_contacts={name:digest(frappe.get_doc('Contact',name).as_dict()) for name in protected}
    result={'authorization':'User explicitly approved merging the 13 verified duplicates and preserving all Phase 1 contacts.',
        'merged':[],'already_merged':[],'source_documents':[]}
    try:
        for entry in plan['duplicate_contacts']:
            old=entry['name']
            candidates=entry['same_party_and_email_as']
            if len(candidates)!=1: raise RuntimeError('Ambiguous merge target: '+old)
            new=candidates[0]
            if old in protected or new in protected or old in expected or new not in expected:
                raise RuntimeError('Merge would affect a protected or non-reference contact')
            if not frappe.db.exists('Contact',old):
                if not frappe.db.exists('Contact',new): raise RuntimeError('Merge target missing: '+new)
                result['already_merged'].append(old)
                continue
            source=frappe.get_doc('Contact',old)
            target=frappe.get_doc('Contact',new)
            emails={r.email_id for r in source.email_ids}
            if not emails or emails!={r.email_id for r in target.email_ids} or not all(e.endswith('.example') for e in emails):
                raise RuntimeError('Contact email mismatch: '+old)
            source_links={(r.link_doctype,r.link_name) for r in source.links}
            target_links={(r.link_doctype,r.link_name) for r in target.links}
            if not source_links or not source_links.issubset(target_links):
                raise RuntimeError('Contact party mismatch: '+old)
            if source.get('user') or target.get('user') or source.phone_nos:
                raise RuntimeError('Unexpected user/phone information; review before merging '+old)
            result['source_documents'].append(source.as_dict())
            frappe.rename_doc('Contact',old,new,merge=True,rebuild_search=False)
            result['merged'].append({'source':old,'target':new})
        for name,expected_hash in old_contacts.items():
            if digest(frappe.get_doc('Contact',name).as_dict())!=expected_hash:
                raise RuntimeError('Phase 1 contact changed: '+name)
        verification=verify()
        if verification['errors']: raise RuntimeError(str(verification['errors']))
        result['verification']=verification
        result['phase1_contacts_preserved']=True
        frappe.db.commit()
    except Exception:
        frappe.db.rollback()
        raise
    if result['merged']:
        path.write_text(json.dumps(result,indent=2,default=str)+'\n')
    print(json.dumps({'merged':len(result['merged']),'already_merged':len(result['already_merged']),
        'phase1_contacts_preserved':True,'checks':verification['checks']}))
