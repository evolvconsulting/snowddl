"""evolv fork patch (OIE-2789): PROPERTY GRAPH object type.

Snowflake Graph (private preview). A property graph stores only a definition over
tables, views or subqueries. There is no ALTER, COMMENT ON or COPY GRANTS, and
GET_DDL normalises the text, so the resolver stores a hash of its CREATE text in
COMMENT and replaces the graph on any change. SHOW PROPERTY GRAPHS round-trips the
comment exactly (probed on the oie account, 2026-12-16).

Pure-unit: no Snowflake connection, no credentials.
"""

from pathlib import Path

import jsonschema
import pytest

from snowddl.blueprint import ObjectType, PropertyGraphBlueprint
from snowddl.config import SnowDDLConfig
from snowddl.formatter import SnowDDLFormatter
from snowddl.parser import default_parse_sequence, singledb_parse_sequence
from snowddl.parser._scanner import DirectoryScanner
from snowddl.parser.property_graph import PropertyGraphParser, property_graph_json_schema
from snowddl.query_builder import SnowDDLQueryBuilder
from snowddl.resolver import (
    PropertyGraphResolver,
    ViewResolver,
    default_resolve_sequence,
    singledb_resolve_sequence,
)
from snowddl.resolver.abc_resolver import ResolveResult

OIE_GRAPH_YAML = """\
vertex_tables:
  - table_name: mart.v_graph_entity
    alias: entity
    key: [entity_id]
    label: entity
    properties: [entity_id, entity_type, "upper(display_name) AS name_uc"]
edge_tables:
  - table_name: mart.v_graph_relation
    alias: rel
    key: [relation_id]
    source: {key: [src_entity_id], references: entity, columns: [entity_id]}
    destination: {key: [dst_entity_id], references: entity, columns: [entity_id]}
    label: related_to
    properties: [relation_type, weight]
grants:
  SELECT: [OIE_READER]
comment: OIE entity graph
"""

EXPECTED_CREATE = (
    'CREATE OR REPLACE PROPERTY GRAPH "OIE"."MART"."ENTITY_GRAPH"\n'
    "COMMENT = {comment}\n"
    "VERTEX TABLES (\n"
    '    "OIE"."MART"."V_GRAPH_ENTITY" AS "ENTITY" KEY ("ENTITY_ID") LABEL "ENTITY"'
    " PROPERTIES (entity_id, entity_type, upper(display_name) AS name_uc)\n"
    ")\n"
    "EDGE TABLES (\n"
    '    "OIE"."MART"."V_GRAPH_RELATION" AS "REL" KEY ("RELATION_ID")'
    ' SOURCE KEY ("SRC_ENTITY_ID") REFERENCES "ENTITY" ("ENTITY_ID")'
    ' DESTINATION KEY ("DST_ENTITY_ID") REFERENCES "ENTITY" ("ENTITY_ID")'
    ' LABEL "RELATED_TO" PROPERTIES (relation_type, weight)\n'
    ")"
)


def _parse(tmp_path: Path, yaml_text: str, name="entity_graph"):
    d = tmp_path / "OIE" / "MART" / "property_graph"
    d.mkdir(parents=True)
    (d / f"{name}.yaml").write_text(yaml_text, encoding="utf-8")

    config = SnowDDLConfig(env_prefix="")
    parser = PropertyGraphParser(config, DirectoryScanner(tmp_path))
    parser.load_blueprints()
    assert parser.errors == {}, parser.errors
    return config.get_blueprints_by_type(PropertyGraphBlueprint)[f"OIE.MART.{name.upper()}"]


class _Engine:
    def __init__(self):
        self.formatter = SnowDDLFormatter()
        self.sql = []

    def query_builder(self):
        return SnowDDLQueryBuilder(self.formatter)

    def execute_safe_ddl(self, sql, params=None):
        self.sql.append(str(sql) if params is None else self.formatter.format_sql(sql, params))

    def execute_unsafe_ddl(self, sql, params=None):
        raise AssertionError("property graph DDL is safe DDL")


def _resolver():
    resolver = PropertyGraphResolver.__new__(PropertyGraphResolver)
    resolver.engine = _Engine()
    return resolver


# --- Schema -------------------------------------------------------------------


def _validate(doc):
    jsonschema.validate(doc, property_graph_json_schema)


def _vertex(**kw):
    return {"table_name": "t", **kw}


def test_schema_accepts_a_subquery_vertex_with_alias():
    _validate({"vertex_tables": [{"sql": "SELECT 1 AS id", "alias": "v", "key": ["id"], "default_label": True}]})


@pytest.mark.parametrize(
    "vertex",
    [
        {"table_name": "t", "sql": "SELECT 1"},  # both sources
        {"alias": "v"},  # no source
        {"sql": "SELECT 1"},  # subquery without alias
        _vertex(label="a", default_label=True),
        _vertex(properties=["a"], no_properties=True),
        _vertex(source={"key": ["a"], "references": "v"}),  # edge-only key on a vertex
        _vertex(unknown=1),
    ],
)
def test_schema_refuses_bad_vertices(vertex):
    with pytest.raises(jsonschema.ValidationError):
        _validate({"vertex_tables": [vertex]})


def test_schema_requires_source_and_destination_on_edges():
    with pytest.raises(jsonschema.ValidationError):
        _validate(
            {"vertex_tables": [_vertex()], "edge_tables": [{"table_name": "e", "source": {"key": ["a"], "references": "v"}}]}
        )


def test_schema_requires_vertex_tables():
    with pytest.raises(jsonschema.ValidationError):
        _validate({"comment": "x"})


def test_schema_allows_an_empty_grant_list():
    _validate({"vertex_tables": [_vertex()], "grants": {"SELECT": []}})


# --- Parser and CREATE text ---------------------------------------------------


def test_parser_builds_the_oie_graph(tmp_path):
    bp = _parse(tmp_path, OIE_GRAPH_YAML)
    assert str(bp.vertex_tables[0].table_name) == "OIE.MART.V_GRAPH_ENTITY"
    assert str(bp.edge_tables[0].source.references) == "ENTITY"
    assert bp.grants == {"SELECT": ["OIE_READER"]}
    assert bp.comment == "OIE entity graph"


def test_create_text_matches_the_documented_syntax(tmp_path):
    bp = _parse(tmp_path, OIE_GRAPH_YAML)
    resolver = _resolver()
    comment = resolver._hashed_comment(bp)
    sql = str(resolver._build_create_property_graph_sql(bp, comment))
    assert sql == EXPECTED_CREATE.format(comment=resolver.engine.formatter.format_sql("{c}", {"c": comment}))


def test_unqualified_table_resolves_to_the_graph_schema_and_subquery_is_verbatim(tmp_path):
    bp = _parse(
        tmp_path,
        "vertex_tables:\n"
        "  - table_name: v_local\n"
        "    no_properties: true\n"
        "  - sql: SELECT id FROM t\n"
        "    alias: sub\n"
        "    default_label: true\n",
    )
    sql = str(_resolver()._build_create_property_graph_sql(bp, None))
    assert '    "OIE"."MART"."V_LOCAL" NO PROPERTIES' in sql
    assert '  , (SELECT id FROM t) AS "SUB" DEFAULT LABEL' in sql
    assert "COMMENT" not in sql


# --- Resolver -----------------------------------------------------------------


def test_missing_graph_is_created_with_the_hash_in_comment(tmp_path):
    bp = _parse(tmp_path, OIE_GRAPH_YAML)
    resolver = _resolver()
    assert resolver.create_object(bp) == ResolveResult.CREATE
    assert len(resolver.engine.sql) == 1
    assert "COMMENT = 'OIE entity graph #" in resolver.engine.sql[0]


def test_unchanged_graph_is_nochange(tmp_path):
    bp = _parse(tmp_path, OIE_GRAPH_YAML)
    resolver = _resolver()
    row = {"comment": resolver._hashed_comment(bp)}
    assert resolver.compare_object(bp, row) == ResolveResult.NOCHANGE
    assert resolver.engine.sql == []


def test_definition_change_replaces(tmp_path):
    old = _parse(tmp_path / "a", OIE_GRAPH_YAML)
    new = _parse(tmp_path / "b", OIE_GRAPH_YAML.replace("weight]", "weight, since]"))
    resolver = _resolver()
    assert resolver.compare_object(new, {"comment": resolver._hashed_comment(old)}) == ResolveResult.REPLACE
    assert resolver.engine.sql[0].startswith('CREATE OR REPLACE PROPERTY GRAPH "OIE"."MART"."ENTITY_GRAPH"')


def test_comment_only_change_replaces(tmp_path):
    # No COMMENT ON PROPERTY GRAPH exists, and semantic views miss comment-only
    # changes because they compare only the hash suffix. This compares the whole value.
    old = _parse(tmp_path / "a", OIE_GRAPH_YAML)
    new = _parse(tmp_path / "b", OIE_GRAPH_YAML.replace("OIE entity graph", "OIE entity graph v2"))
    resolver = _resolver()
    assert resolver.compare_object(new, {"comment": resolver._hashed_comment(old)}) == ResolveResult.REPLACE


def test_graph_without_comment_or_hash_is_replaced(tmp_path):
    # A graph created by hand (the OIE spikes) carries no hash, so adopting one replaces it.
    bp = _parse(tmp_path, OIE_GRAPH_YAML)
    assert _resolver().compare_object(bp, {"comment": None}) == ResolveResult.REPLACE


def test_drop_uses_the_property_graph_keyword():
    resolver = _resolver()
    assert resolver.drop_object({"database": "OIE", "schema": "MART", "name": "OLD"}) == ResolveResult.DROP
    assert resolver.engine.sql == ['DROP PROPERTY GRAPH "OIE"."MART"."OLD"']


# --- Wiring -------------------------------------------------------------------


def test_object_type_grants_on_property_graph():
    assert ObjectType.PROPERTY_GRAPH.singular_for_grant == "PROPERTY GRAPH"
    assert ObjectType.PROPERTY_GRAPH.blueprint_cls is PropertyGraphBlueprint
    # Untested on Snowflake, so schema permission models must not emit FUTURE grants.
    assert not ObjectType.PROPERTY_GRAPH.is_future_grant_supported


@pytest.mark.parametrize("sequence", [default_resolve_sequence, singledb_resolve_sequence])
def test_resolver_runs_after_views(sequence):
    assert sequence.index(PropertyGraphResolver) > sequence.index(ViewResolver)


@pytest.mark.parametrize("sequence", [default_parse_sequence, singledb_parse_sequence])
def test_parser_is_registered(sequence):
    assert PropertyGraphParser in sequence


def test_resolver_is_skipped_without_blueprints():
    # SHOW PROPERTY GRAPHS fails on accounts without the preview.
    assert PropertyGraphResolver.skip_on_empty_blueprints
