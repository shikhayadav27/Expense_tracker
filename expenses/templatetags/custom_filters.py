# In your custom_filters.py (create if not exists)
from django import template
register = template.Library()


@register.filter
def dict_get(d, key):
    return d.get(key)


@register.filter
def div(value, arg):
    try:
        return float(value) / float(arg)
    except:
        return 0

@register.filter
def mul(value, arg):
    try:
        return float(value) * float(arg)
    except:
        return 0
