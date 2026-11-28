import pytest
from rdflib import Literal, URIRef

import inputs
from _terms import BRIDGE, MF, SCHEMA
from adapter_profile_world import named_by_rows, rows_file

A_DOCUMENT_SCHEMA_HOLDING_EVERY_RECORD_TO_NOTHING = """<?xml version="1.0" encoding="UTF-8"?>
<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema">
  <xs:element name="ExampleRecordSet">
    <xs:complexType>
      <xs:sequence>
        <xs:any processContents="skip" maxOccurs="unbounded"/>
      </xs:sequence>
    </xs:complexType>
  </xs:element>
</xs:schema>
"""


def schemas_of(crate):
    return set(crate.graph.objects(crate.root, BRIDGE.sourceSchema)) | set(
        crate.graph.objects(None, BRIDGE.documentSchema)
    )


XML_NAMESPACE = "http://www.w3.org/XML/1998/namespace"
XLINK = "http://www.w3.org/1999/xlink"

A_SHIPPED_XML_NAMESPACE_SCHEMA_ALLOWING_ONLY_ENGLISH = """<?xml version="1.0" encoding="UTF-8"?>
<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema" targetNamespace="http://www.w3.org/XML/1998/namespace">
  <xs:attribute name="lang">
    <xs:simpleType>
      <xs:restriction base="xs:string">
        <xs:enumeration value="en"/>
      </xs:restriction>
    </xs:simpleType>
  </xs:attribute>
</xs:schema>
"""


def importing(package, namespace, attribute=None, location=None):
    named = "" if location is None else f' schemaLocation="{location}"'
    package.edit(
        "schema/example-record.xsd",
        'elementFormDefault="qualified">',
        f'elementFormDefault="qualified" xmlns:xlink="{XLINK}">\n  <xs:import namespace="{namespace}"{named}/>',
    )
    if attribute is None:
        return package
    package.edit(
        "schema/example-record.xsd",
        '<xs:attribute name="Curated" type="xs:string"/>',
        f'<xs:attribute name="Curated" type="xs:string"/>\n    <xs:attribute ref="{attribute}"/>',
    )
    return package


class TestCommittedInputsHeldToTheirSchemas:
    """Committed inputs held to their schemas · adapter/profile/must/inputs.py

    Each input a test names is validated against the schema the adapter or its envelope names, record by record. A
    schema failure is the adapter's own business only where the test's expected findings record it at that node.
    """

    class TestGivenAnInputAndTheSchemaItIsValidatedAgainst:
        def test_reports_nothing_for_inputs_that_satisfy_their_schemas_or_whose_failures_their_findings_record(
            self, crate
        ):
            assert not list(inputs.invalid(crate))

        def test_reports_an_input_that_does_not_satisfy_its_schema(self, package):
            package.edit("fixtures/in/example-0001.xml", 'Version="3"', 'Version="third"')
            assert "does not validate against" in "\n".join(inputs.invalid(package.crate))

        def test_reports_a_schema_failure_its_entrys_expected_findings_record_at_a_lesser_severity(self, package):
            """reports a schema failure its entry's expected findings record at a lesser severity"""
            package.edit("fixtures/findings/example-0003.ttl", "sh:Violation", "sh:Warning", times=2)
            assert "example-0003.xml does not validate against example-set.xsd" in "\n".join(
                inputs.invalid(package.crate)
            )

        def test_reports_nothing_for_a_schema_failure_recorded_against_the_same_node_named_another_way(self, package):
            package.edit(
                "fixtures/findings/example-0003.ttl",
                '"/ExampleRecordSet"',
                "\"/*[local-name()='ExampleRecordSet']\"",
                times=2,
            )
            assert not [message for message in inputs.invalid(package.crate) if "example-0003" in message]

        def test_reports_a_schema_failure_its_entrys_expected_findings_record_against_another_node(self, package):
            """reports a schema failure its entry's expected findings record against another node"""
            package.edit(
                "fixtures/findings/example-0003.ttl",
                '"/ExampleRecordSet"',
                '"/ExampleRecordSet/ExampleRecord[1]"',
                times=2,
            )
            assert "example-0003.xml does not validate against example-set.xsd" in "\n".join(
                inputs.invalid(package.crate)
            )

        def test_reports_a_record_that_fails_the_source_schema_where_the_document_schema_passes_the_document(
            self, package
        ):
            package.write("schema/example-set.xsd", A_DOCUMENT_SCHEMA_HOLDING_EVERY_RECORD_TO_NOTHING)
            package.edit("fixtures/in/example-0001.xml", 'Version="1"', 'Version="first"')
            assert (
                "/ExampleRecordSet/ExampleRecord[2] of example-0001.xml does not validate against "
                "example-record.xsd, the adapter's bridge:sourceSchema"
            ) in "\n".join(inputs.invalid(package.crate))

        def test_validates_a_record_against_the_source_schema_when_its_envelope_declares_no_document_schema(
            self, package
        ):
            package.edit("fixtures/in/example-0002.xml", 'Version="2"', 'Version="second"')
            assert (
                "/ExampleRecord of example-0002.xml does not validate against "
                "example-record.xsd, the adapter's bridge:sourceSchema"
            ) in "\n".join(inputs.invalid(package.crate))

        def test_reports_an_input_holding_no_record_of_the_element_name_the_adapter_declares(self, crate):
            crate.graph.set((crate.root, BRIDGE.elementNameOfEachRecord, Literal("MissingRecord")))
            assert (
                "example-0001.xml holds no MissingRecord, the adapter's bridge:elementNameOfEachRecord"
            ) in "\n".join(inputs.invalid(crate))

        def test_reports_an_input_that_is_not_well_formed_xml_where_the_schema_is_one_it_reads(self, package):
            """reports an input that is not well formed XML where the schema is one it reads"""
            package.edit("fixtures/in/example-0001.xml", "</ExampleRecordSet>", "")
            assert "example-0001.xml is not well-formed XML" in "\n".join(inputs.invalid(package.crate))

        def test_reports_a_schema_failure_its_entrys_expected_findings_record_as_a_gap_rather_than_a_broken_rule(
            self, package
        ):
            """reports a schema failure its entry's expected findings record as a gap rather than a broken rule"""
            for rule in ("cvc-complex-type", "cvc-elt"):
                package.edit(
                    "fixtures/findings/example-0003.ttl",
                    f"<https://www.w3.org/TR/xmlschema-1/#{rule}>",
                    "<https://example.org/synthetic-adapter/v1#no-term-for-a-free-text-note>",
                )
            assert "example-0003.xml does not validate against example-set.xsd" in "\n".join(
                inputs.invalid(package.crate)
            )

    class TestGivenTheSchemaAnAdapterNames:
        def test_reports_a_source_schema_no_record_was_validated_against_for_want_of_an_element_name(self, crate):
            crate.graph.remove((crate.root, BRIDGE.elementNameOfEachRecord, None))
            assert (
                "the adapter declares bridge:sourceSchema and no bridge:elementNameOfEachRecord, "
                "so no record of example-0001.xml was validated against it"
            ) in "\n".join(inputs.invalid(crate))

        def test_reports_an_xml_adapter_whose_schema_is_a_json_schema(self, crate):
            """reports an XML adapter whose schema is a JSON schema"""
            for schema in schemas_of(crate):
                crate.graph.set((schema, SCHEMA.encodingFormat, Literal("application/schema+json")))
            assert (
                "example-record.xsd is declared application/schema+json, a JSON Schema, where an XML source is validated "
                "against an XSD 1.0 schema declared application/xml or text/xml"
            ) in "\n".join(inputs.invalid(crate))

        def test_reports_a_schema_that_is_not_a_file_in_the_package(self, crate):
            schema = crate.graph.value(crate.root, BRIDGE.sourceSchema)
            crate.graph.set((crate.root, BRIDGE.sourceSchema, URIRef(f"{schema}.absent")))
            assert "which is not a file in this package" in "\n".join(inputs.invalid(crate))

        def test_reports_a_schema_declared_in_a_media_type_it_cannot_validate_against(self, crate):
            for schema in schemas_of(crate):
                crate.graph.set((schema, SCHEMA.encodingFormat, Literal("text/plain")))
            assert "which this lint cannot validate against" in "\n".join(inputs.invalid(crate))

        def test_reports_a_schema_that_declares_no_media_type(self, crate):
            for schema in schemas_of(crate):
                crate.graph.remove((schema, SCHEMA.encodingFormat, None))
            assert "declares no encodingFormat" in "\n".join(inputs.invalid(crate))

        def test_reports_a_schema_that_does_not_compile_for_every_input_validated_against_it(self, package):
            crate = package.crate
            crate.graph.remove((None, BRIDGE.documentSchema, None))
            tests = list(inputs.committed_inputs(crate))
            assert len(tests) > 1, "the fixture has more than one input to share the schema"
            source_schema = crate.graph.value(crate.root, BRIDGE.sourceSchema)
            crate.file_at(source_schema).write_text("<not-a-schema/>", encoding="utf-8")
            faults = [message for message in inputs.invalid(crate) if "does not compile" in message]
            assert len(faults) == len(tests)

        def test_reports_an_xsd_named_with_a_fragment(self, crate):
            """reports an XSD named with a fragment"""
            schema = crate.graph.value(crate.root, BRIDGE.sourceSchema)
            crate.graph.set((crate.root, BRIDGE.sourceSchema, URIRef(f"{schema}#ExampleRecord")))
            assert "example-record.xsd#ExampleRecord names an XSD, whose IRI carries no fragment" in "\n".join(
                inputs.invalid(crate)
            )

    class TestGivenASchemaImportingAW3CNamespace:
        """given a schema importing a W3C namespace"""

        @pytest.mark.parametrize(
            "namespace, attribute, location",
            [
                pytest.param(XML_NAMESPACE, "xml:lang", None, id="xml:lang with no location"),
                pytest.param(XLINK, "xlink:href", None, id="xlink:href with no location"),
                pytest.param(
                    XML_NAMESPACE, "xml:lang", "http://www.w3.org/2009/01/xml.xsd", id="xml:lang at its W3C address"
                ),
                pytest.param(
                    XLINK, "xlink:href", "http://www.w3.org/XML/2008/06/xlink.xsd", id="xlink:href at its W3C address"
                ),
                pytest.param(XML_NAMESPACE, "xml:lang", "xml.xsd", id="xml:lang at xml.xsd, a file the package lacks"),
                pytest.param(XLINK, "xlink:href", "xlink.xsd", id="xlink:href at xlink.xsd, a file the package lacks"),
            ],
        )
        def test_supplies_a_w3c_schema_the_package_ships_no_copy_of(self, package, namespace, attribute, location):
            """supplies a W3C schema the package ships no copy of"""
            assert not list(inputs.invalid(importing(package, namespace, attribute, location).crate))

        def test_reads_a_w3c_schema_the_package_ships_from_the_package(self, package):
            """reads a W3C schema the package ships from the package"""
            package.write("schema/xml.xsd", A_SHIPPED_XML_NAMESPACE_SCHEMA_ALLOWING_ONLY_ENGLISH)
            importing(package, XML_NAMESPACE, "xml:lang", "xml.xsd")
            package.edit("fixtures/in/example-0002.xml", 'Version="2"', 'Version="2" xml:lang="fr"')
            assert "/ExampleRecord of example-0002.xml does not validate against example-record.xsd" in "\n".join(
                inputs.invalid(package.crate)
            )

    class TestGivenASchemaImportingAnotherNamespace:
        @pytest.mark.parametrize(
            "location",
            ["https://example.invalid/elsewhere.xsd", "../../elsewhere.xsd"],
            ids=["an address on the web", "a path above the package"],
        )
        def test_reports_an_import_of_another_namespace_that_names_no_file_in_the_package(self, package, location):
            importing(package, "https://example.org/elsewhere", location=location)
            assert "elsewhere.xsd, which is not a file in this package" in "\n".join(inputs.invalid(package.crate))

    class TestGivenAnInputNamedOnlyByAConversionOfAnIdentityRelationTest:
        def test_validates_the_input(self, package):
            package.edit("fixtures/in/example-0007.xml", 'Version="3"', 'Version="third"')
            assert "example-0002-and-example-0007-name-one-record: example-0007.xml does not validate against" in (
                "\n".join(inputs.invalid(package.crate))
            )

        def test_reports_nothing_for_a_conversion_whose_schema_failure_an_entry_converting_that_input_in_that_envelope_records(
            self,
            package,
        ):
            package.edit(
                "fixtures/manifest.ttl",
                "bridge:input <in/example-0007.xml> ;",
                "bridge:input <in/example-0003.xml> ;",
            )
            assert "example-0002-and-example-0007-name-one-record: example-0003.xml" not in (
                "\n".join(inputs.invalid(package.crate))
            )

        def test_reports_an_input_named_only_by_a_conversion_that_is_not_a_file_in_the_package(self, package):
            (package.path / "fixtures/in/example-0007.xml").unlink()
            assert "bridge:input names" in "\n".join(inputs.invalid(package.crate))

    class TestGivenTheSchemaFailuresAnEntrysRowsRecord:
        """given the schema failures an entry's rows record"""

        def failures_of(self, package):
            return "\n".join(message for message in inputs.invalid(package.crate) if "example-0003" in message)

        def test_reports_nothing_for_a_failure_the_rows_record_at_its_node(self, package):
            named_by_rows(package, "example-0003")
            assert not self.failures_of(package)

        def test_reports_a_failure_where_the_rows_hold_none(self, package):
            named_by_rows(package, "example-0003", rows_file())
            assert "example-0003.xml does not validate against example-set.xsd" in self.failures_of(package)

        def test_reports_nothing_for_a_failure_recorded_against_the_same_node_named_another_way(self, package):
            package.edit(
                "fixtures/findings/example-0003.ttl",
                '"/ExampleRecordSet"',
                "\"/*[local-name()='ExampleRecordSet']\"",
                times=2,
            )
            named_by_rows(package, "example-0003")
            assert not self.failures_of(package)

        def test_reports_a_failure_recorded_against_another_node(self, package):
            package.edit(
                "fixtures/findings/example-0003.ttl",
                '"/ExampleRecordSet"',
                '"/ExampleRecordSet/ExampleRecord[1]"',
                times=2,
            )
            named_by_rows(package, "example-0003")
            assert "example-0003.xml does not validate against example-set.xsd" in self.failures_of(package)

        def test_reports_a_failure_recorded_as_a_gap_rather_than_a_broken_rule(self, package):
            for rule in ("cvc-complex-type", "cvc-elt"):
                package.edit(
                    "fixtures/findings/example-0003.ttl",
                    f"<https://www.w3.org/TR/xmlschema-1/#{rule}>",
                    "<https://example.org/synthetic-adapter/v1#no-term-for-a-free-text-note>",
                )
            named_by_rows(package, "example-0003")
            assert "example-0003.xml does not validate against example-set.xsd" in self.failures_of(package)

        def test_reports_a_failure_where_the_rows_cannot_be_read(self, package):
            named_by_rows(package, "example-0003", "not rows\n")
            assert "example-0003.xml does not validate against example-set.xsd" in self.failures_of(package)

        def test_reports_nothing_for_a_conversion_of_an_identity_relation_test_whose_input_an_entry_records_as_rows(
            self, package
        ):
            named_by_rows(package, "example-0003")
            package.edit(
                "fixtures/manifest.ttl",
                "bridge:input <in/example-0007.xml> ;",
                "bridge:input <in/example-0003.xml> ;",
            )
            assert "example-0002-and-example-0007-name-one-record: example-0003.xml" not in (
                "\n".join(inputs.invalid(package.crate))
            )

    class TestGivenAConversionTestThatNamesNoNotes:
        def test_reports_a_schema_failure_of_its_input_though_no_notes_record_it(self, crate):
            test = next(test for test in crate.entries if crate.name_of(test) == "example-0003")
            crate.graph.remove((crate.graph.value(test, MF.result), BRIDGE.expectedFindings, None))
            assert "example-0003.xml does not validate against example-set.xsd" in "\n".join(inputs.invalid(crate))
