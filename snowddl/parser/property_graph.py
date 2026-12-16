from snowddl.blueprint import (
    PropertyGraphBlueprint,
    PropertyGraphElement,
    PropertyGraphKeyReference,
    SchemaObjectIdent,
    Ident,
    build_schema_object_ident,
)
from snowddl.parser.abc_parser import AbstractParser, ParsedFile


# evolv patch (OIE-2789): PROPERTY GRAPH, Snowflake Graph private preview.

# fmt: off
_ident_list = {
    "type": "array",
    "items": {
        "type": "string"
    },
    "minItems": 1
}

_key_reference = {
    "type": "object",
    "properties": {
        "key": _ident_list,
        "references": {
            "type": "string"
        },
        "columns": _ident_list,
    },
    "required": ["key", "references"],
    "additionalProperties": False
}

_element_properties = {
    "table_name": {
        "type": "string"
    },
    "sql": {
        "type": "string"
    },
    "alias": {
        "type": "string"
    },
    "key": _ident_list,
    "label": {
        "type": "string"
    },
    "default_label": {
        "type": "boolean"
    },
    "properties": _ident_list,
    "no_properties": {
        "type": "boolean"
    },
}

# A subquery has no name to default the alias from, so it must declare one. LABEL and
# DEFAULT LABEL are exclusive, and so are PROPERTIES and NO PROPERTIES.
_element_rules = [
    {"oneOf": [{"required": ["table_name"]}, {"required": ["sql"]}]},
    {"if": {"required": ["sql"]}, "then": {"required": ["alias"]}},
    {"not": {"required": ["label", "default_label"]}},
    {"not": {"required": ["properties", "no_properties"]}},
]

property_graph_json_schema = {
    "type": "object",
    "properties": {
        "vertex_tables": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": _element_properties,
                "allOf": _element_rules,
                "additionalProperties": False
            },
            "minItems": 1
        },
        "edge_tables": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    **_element_properties,
                    "source": _key_reference,
                    "destination": _key_reference,
                },
                "allOf": _element_rules,
                "required": ["source", "destination"],
                "additionalProperties": False
            },
            "minItems": 1
        },
        "grants": {
            "type": "object",
            "additionalProperties": {
                "type": "array",
                "items": {
                    "type": "string"
                },
                # OIE patch (#10): minItems 0 -- an empty list means "no role holds this privilege".
                "minItems": 0
            }
        },
        "comment": {
            "type": "string"
        },
    },
    "required": ["vertex_tables"],
    "additionalProperties": False
}
# fmt: on


class PropertyGraphParser(AbstractParser):
    def load_blueprints(self):
        self.parse_schema_object_files("property_graph", property_graph_json_schema, self.process_property_graph)

    def process_property_graph(self, f: ParsedFile):
        bp = PropertyGraphBlueprint(
            full_name=SchemaObjectIdent(self.env_prefix, f.database, f.schema, f.name),
            vertex_tables=[self.build_element(e, f) for e in f.params.get("vertex_tables", [])],
            edge_tables=[self.build_element(e, f) for e in f.params.get("edge_tables", [])],
            grants=f.params.get("grants"),
            comment=f.params.get("comment"),
        )

        self.config.add_blueprint(bp)

    def build_element(self, e: dict, f: ParsedFile):
        return PropertyGraphElement(
            table_name=build_schema_object_ident(self.env_prefix, e["table_name"], f.database, f.schema)
            if e.get("table_name")
            else None,
            sql=self.normalise_sql_text_param(e["sql"]) if e.get("sql") else None,
            alias=Ident(e["alias"]) if e.get("alias") else None,
            key=[Ident(c) for c in e["key"]] if e.get("key") else None,
            label=Ident(e["label"]) if e.get("label") else None,
            default_label=bool(e.get("default_label")),
            properties=list(e["properties"]) if e.get("properties") else None,
            no_properties=bool(e.get("no_properties")),
            source=self.build_key_reference(e["source"]) if e.get("source") else None,
            destination=self.build_key_reference(e["destination"]) if e.get("destination") else None,
        )

    def build_key_reference(self, r: dict):
        return PropertyGraphKeyReference(
            key=[Ident(c) for c in r["key"]],
            references=Ident(r["references"]),
            columns=[Ident(c) for c in r["columns"]] if r.get("columns") else None,
        )
