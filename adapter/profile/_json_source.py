import re

from _terms import BRIDGE

RFC_6901 = "https://www.rfc-editor.org/rfc/rfc6901"
JSON_MEDIA_TYPE = re.compile(r"^(application/json|[a-z]+/[a-z0-9.!#$&^_-]+[+]json)$")
XML_MEDIA_TYPE = re.compile(r"^(application/xml|text/xml|[a-z]+/[a-z0-9.!#$&^_-]+[+]xml)$")


def syntax_of(crate):
    declared = str(crate.graph.value(crate.root, BRIDGE.sourceMediaType) or "")
    if JSON_MEDIA_TYPE.match(declared):
        return "json"
    if XML_MEDIA_TYPE.match(declared):
        return "xml"
    return None
