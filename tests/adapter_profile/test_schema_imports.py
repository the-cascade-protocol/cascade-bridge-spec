from rdflib import URIRef

import schema_imports
from _terms import BRIDGE

A_SCHEMA = """<?xml version="1.0" encoding="UTF-8"?>
<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema" elementFormDefault="qualified">
{body}
</xs:schema>
"""


def written(package, name):
    package.write(f"schema/{name}.xsd", A_SCHEMA.format(body=""))


def including(package, included):
    package.edit(
        "schema/example-record.xsd",
        '<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema" elementFormDefault="qualified">',
        '<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema" elementFormDefault="qualified">\n'
        f'  <xs:include schemaLocation="{included}.xsd"/>',
    )


def said(crate):
    return "\n".join(schema_imports.undeclared(crate))


class TestSchemaFilesASchemaIncludesOrImports:
    """Schema files a schema includes or imports · adapter/profile/must/schema_imports.py, bridge:schemaImport

    A Bridge fetches nothing, so every file a named schema reaches by include, import or redefine is declared on the
    root entity or an envelope.
    """

    class TestGivenASchemaFileAnAdaptersSchemasReach:
        """given a schema file an adapter's schemas reach"""

        def test_reports_a_schema_file_a_named_schema_includes_when_no_bridge_schemaimport_declares_it(self, package):
            """reports a schema file a named schema includes when no `bridge:schemaImport` declares it"""
            written(package, "example-part")
            including(package, "example-part")
            assert "schema/example-part.xsd is included or imported by a schema of the adapter" in said(package.crate)

        def test_reports_a_declaration_no_schema_of_the_adapter_includes_or_imports(self, package):
            written(package, "example-part")
            crate = package.crate
            iri = URIRef(package.path.resolve().as_uri().rstrip("/") + "/schema/example-part.xsd")
            crate.graph.add((crate.root, BRIDGE.schemaImport, iri))
            assert "bridge:schemaImport names schema/example-part.xsd, which no schema of the adapter" in said(crate)
