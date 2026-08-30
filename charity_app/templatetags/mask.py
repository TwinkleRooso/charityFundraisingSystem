from django import template

register = template.Library()

@register.filter
def mask_username(value):
    if not value:
        return ""
    if len(value) <= 2:
        return value[0] + "*"
    return value[:2] + "*" * (len(value) - 3) + value[-1]

@register.filter
def mask_email(value):
    if not value or "@" not in value:
        return value

    name, domain = value.split("@")

    # Remove any existing stars
    name = name.replace("*", "")

    if len(name) <= 2:
        masked = name[0] + "*"
    elif len(name) <= 4:
        masked = name[0] + "*" * (len(name) - 2) + name[-1]
    else:
        masked = name[:2] + "*" * (len(name) - 4) + name[-2:]

    return masked + "@" + domain
