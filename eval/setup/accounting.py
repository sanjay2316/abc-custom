"""Recover chart additions without changing existing account semantics."""
def create(data,writer):
    writer.ensure_all(data,'Account','parent_account')
    writer.ensure_all(data,'Cost Center','parent_cost_center')
    writer.ensure_all(data,'Department','parent_department')

def taxes(data,writer):
    writer.ensure_all(data,'Tax Category')
    for dt in ['Sales Taxes and Charges Template','Purchase Taxes and Charges Template']:
        # The reference intentionally disables GST templates pending tax review.
        # Preserve that policy; no India Compliance fields or registrations copied.
        writer.ensure_all(data,dt)

