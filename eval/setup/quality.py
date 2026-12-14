"""Reuse reference checks and add explicit numeric acceptance criteria."""
def extend_definitions(data):
    for name in ['Failed Functional Tests','Dead Pixel Count','Boot Test']:
        data['Quality Inspection Parameter'].append({'doctype':'Quality Inspection Parameter','name':name,'parameter':name})
    numeric={'doctype':'Item Quality Inspection Parameter','specification':'Failed Functional Tests','numeric':1,'min_value':0,'max_value':0}
    for template in data['Quality Inspection Template']:
        template['item_quality_inspection_parameter'].append(dict(numeric))
        if template['name']=='ABC Display Inspection':
            template['item_quality_inspection_parameter'].append(dict(numeric,specification='Dead Pixel Count'))
        if template['name']=='ABC Finished Laptop Inspection':
            template['item_quality_inspection_parameter'].append({'specification':'Boot Test','value':'Accepted','numeric':0})
    for kind in ['Motherboard','RAM','SSD']:
        name=f'ABC {kind} Inspection'
        data['Quality Inspection Template'].append({'doctype':'Quality Inspection Template','name':name,
            'quality_inspection_template_name':name,'item_quality_inspection_parameter':[
                {'specification':'Physical Condition','value':'Accepted','numeric':0},
                {'specification':'Part Identification','value':'Accepted','numeric':0},
                {'specification': 'Processor Verification' if kind=='Motherboard' else 'Capacity Verification','value':'Accepted','numeric':0},
                {'specification':'Electrical Functionality','value':'Accepted','numeric':0},dict(numeric)]})
    for dt in ['Item','BOM']:
        for d in data[dt]:
            code=d.get('item_code',d.get('item',''))
            for prefix,kind in [('MB-','Motherboard'),('RAM-KIT-','RAM'),('SSD-ASM-','SSD')]:
                if code.startswith(prefix): d['quality_inspection_template']=f'ABC {kind} Inspection'
