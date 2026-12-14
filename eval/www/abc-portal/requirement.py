from eval.portal.customer import setup_context

no_cache = 1
sitemap = 0


def get_context(context):

    setup_context(
        context,
        "Submit Custom Requirement",
        "requirement"
    )

    return context