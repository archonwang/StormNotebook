from .state import *


def fields(e, name):
    return {i["m_key"]: i.get("m_value") for i in e.get(name) or []}
