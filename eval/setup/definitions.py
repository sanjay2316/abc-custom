"""Reference business definitions and explicit, reviewable target adaptations."""
import json
from pathlib import Path

ELECTRONICS = 'A Better Computer'
COMPANIES = {ELECTRONICS:'ABC', 'ABC Displays Pvt Ltd':'ABCD', 'ABC Components Pvt Ltd':'ABCC'}
SOURCE_COMPANY = 'ABC Electronics Pvt Ltd'

def remap(value):
    if isinstance(value,dict): return {k:remap(v) for k,v in value.items()}
    if isinstance(value,list): return [remap(v) for v in value]
    if isinstance(value,str): return value.replace(SOURCE_COMPANY,ELECTRONICS)
    return value

def load():
    data=remap(json.loads(Path(__file__).with_name('reference_data.json').read_text()))
    # The existing Phase 1 India chart matches the reference base chart. Use the
    # supported Existing Company controller path, avoiding generic chart drift.
    for d in data['Company']:
        if d['name']!=ELECTRONICS:
            d['chart_of_accounts']=''
            d['create_chart_of_accounts_based_on']='Existing Company'
            d['existing_company']=ELECTRONICS
    for d in data['Item']:
        d.pop('default_bom',None)  # installed by the submitted BOM controller
        d['opening_stock']=0
        d['standard_rate']=0  # prices are created explicitly with natural keys
        d['is_sub_contracted_item']=0
        if d.get('description'):
            d['description']=d['description'].split(' HSN category checked')[0]
    for d in data['BOM']:
        d.pop('reference_docstatus',None)
        d.pop('exploded_items',None)  # recompute, never transfer derived tables
        d['set_rate_of_sub_assembly_item_based_on_bom']=0
        for row in d['items']:
            row['do_not_explode']=1
            row['bom_no']=''
    # Dedicated intercompany control accounts were absent in the reference.
    for company,abbr in COMPANIES.items():
        for label,parent,typ,root in [('Intercompany Receivables','Accounts Receivable','Receivable','Asset'),
                                    ('Intercompany Payables','Accounts Payable','Payable','Liability')]:
            data['Account'].append({'doctype':'Account','name':f'{label} - {abbr}',
                'account_name':label,'company':company,'parent_account':f'{parent} - {abbr}',
                'account_type':typ,'root_type':root,'report_type':'Balance Sheet',
                'account_currency':'INR','is_group':0})
    for d in data['Supplier']:
        # Contacts are inserted explicitly later. These convenience fields make
        # party controllers create additional contacts during an initial insert.
        for key in ['email_id','mobile_no','first_name','last_name']: d.pop(key,None)
        if d.get('is_internal_supplier'):
            for row in d['accounts']:
                row['account']='Intercompany Payables - '+COMPANIES[row['company']]
    for d in data['Customer']:
        for key in ['email_id','mobile_no','first_name','last_name']: d.pop(key,None)
        if d.get('is_internal_customer'):
            for row in d['accounts']:
                row['account']='Intercompany Receivables - '+COMPANIES[row['company']]
    # Keep existing three terms; add the two explicitly requested payment options.
    for name,days,portion in [('ABC Net 45',45,100),('ABC 30 Percent Advance',0,30),('ABC 70 Percent Balance',30,70)]:
        data['Payment Term'].append({'doctype':'Payment Term','name':name,'payment_term_name':name,
            'invoice_portion':portion,'due_date_based_on':'Day(s) after invoice date','credit_days':days,
            'description':'Demonstration payment schedule; contractual approval required.'})
    for name,terms in [('ABC Net 45',['ABC Net 45']),('ABC 30 Advance 70 Net 30',['ABC 30 Percent Advance','ABC 70 Percent Balance'])]:
        data['Payment Terms Template'].append({'doctype':'Payment Terms Template','name':name,'template_name':name,
            'terms':[dict(payment_term=t,invoice_portion=next(x['invoice_portion'] for x in data['Payment Term'] if x['name']==t),
                due_date_based_on='Day(s) after invoice date',credit_days=next(x['credit_days'] for x in data['Payment Term'] if x['name']==t)) for t in terms]})
    from eval.setup.quality import extend_definitions
    extend_definitions(data)
    # Profiles are templates only; no users or permissions are changed.
    data['Role Profile']=[d for d in data['Role Profile'] if d['name']!='ABC System Manager']
    profiles={'ABC Company Manager':['Purchase Manager','Sales Manager','Stock Manager','Manufacturing Manager'],
        'ABC Purchase Manager':['Purchase Manager'],'ABC Purchase Master Manager':['Purchase Master Manager'],
        'ABC Warehouse Manager':['Stock Manager'],'ABC Manufacturing Manager':['Manufacturing Manager'],
        'ABC Sales Manager':['Sales Manager'],'ABC Accounts Manager':['Accounts Manager']}
    for name,roles in profiles.items():
        data['Role Profile'].append({'doctype':'Role Profile','name':name,'role_profile':name,'roles':[{'role':r} for r in roles]})
    return data
