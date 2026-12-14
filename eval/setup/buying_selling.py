"""Party, commercial and intercompany masters using standard controllers."""
def create(data,writer):
    for dt in ['Price List','Payment Term','Payment Terms Template']:
        writer.ensure_all(data,dt)
    for dt,parent in [('Supplier Group','parent_supplier_group'),('Customer Group','parent_customer_group'),('Territory','parent_territory')]:
        writer.ensure_all(data,dt,parent)
    for dt in ['Supplier','Customer','Address','Contact']:
        writer.ensure_all(data,dt)

