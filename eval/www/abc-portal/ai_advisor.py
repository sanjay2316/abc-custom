from eval.portal.customer import setup_context


def get_context(context):

    return setup_context(
        context,
        "AI Laptop Advisor",
        "ai-advisor"
    )
