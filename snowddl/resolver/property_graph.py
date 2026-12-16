from snowddl.blueprint import PropertyGraphBlueprint, PropertyGraphElement
from snowddl.resolver.abc_schema_object_resolver import AbstractSchemaObjectResolver, ResolveResult, ObjectType


class PropertyGraphResolver(AbstractSchemaObjectResolver):
    # evolv patch (OIE-2789): PROPERTY GRAPH, Snowflake Graph private preview.
    #
    # There is no ALTER PROPERTY GRAPH, no COMMENT ON, no COPY GRANTS and no
    # INFORMATION_SCHEMA view. SHOW PROPERTY GRAPHS returns name, owner and comment but
    # no definition, and GET_DDL normalises the text (upper-cases identifiers, rewrites
    # properties as COL AS COL), so it cannot be diffed. Same approach as semantic views:
    # a hash of the CREATE text is stored at the end of COMMENT, and any change -- to the
    # definition or to the comment -- is a CREATE OR REPLACE. The replace drops grants;
    # _compare_object_entry_point reconciles `grants:` right after, in the same apply.
    #
    # Skipped on empty blueprints: SHOW PROPERTY GRAPHS fails on accounts without the
    # preview. Trade-off, as for Cortex Search: removing the last graph from config does
    # not drop it on apply.
    #
    # Known limit: a base-column change can leave a graph broken without changing its
    # CREATE text, so the hash cannot see it. Recreate it by changing the yaml or by hand.
    skip_on_empty_blueprints = True

    def get_object_type(self) -> ObjectType:
        return ObjectType.PROPERTY_GRAPH

    def get_existing_objects_in_schema(self, schema: dict):
        existing_objects = {}

        cur = self.engine.execute_meta(
            "SHOW PROPERTY GRAPHS IN SCHEMA {database:i}.{schema:i}",
            {
                "database": schema["database"],
                "schema": schema["schema"],
            },
        )

        for r in cur:
            existing_objects[f"{r['database_name']}.{r['schema_name']}.{r['name']}"] = {
                "database": r["database_name"],
                "schema": r["schema_name"],
                "name": r["name"],
                "owner": r["owner"],
                "comment": r["comment"] if r["comment"] else None,
            }

        return existing_objects

    def get_blueprints(self):
        return self.config.get_blueprints_by_type(PropertyGraphBlueprint)

    def create_object(self, bp: PropertyGraphBlueprint):
        self.engine.execute_safe_ddl(self._build_create_property_graph_sql(bp, self._hashed_comment(bp)))

        return ResolveResult.CREATE

    def compare_object(self, bp: PropertyGraphBlueprint, row: dict):
        comment = self._hashed_comment(bp)

        if row["comment"] != comment:
            # Safe DDL, as for views: a graph stores no data, only a definition.
            self.engine.execute_safe_ddl(self._build_create_property_graph_sql(bp, comment))

            return ResolveResult.REPLACE

        return ResolveResult.NOCHANGE

    def drop_object(self, row: dict):
        self.engine.execute_safe_ddl(
            "DROP PROPERTY GRAPH {database:i}.{schema:i}.{name:i}",
            {
                "database": row["database"],
                "schema": row["schema"],
                "name": row["name"],
            },
        )

        return ResolveResult.DROP

    def _hashed_comment(self, bp: PropertyGraphBlueprint):
        # Hash the CREATE text without COMMENT, then store "<comment> #<hash>". Comparing
        # the whole comment (not just its hash suffix) also catches a comment-only change.
        return self._build_create_property_graph_sql(bp, None).add_short_hash(bp.comment)

    def _build_create_property_graph_sql(self, bp: PropertyGraphBlueprint, comment):
        query = self.engine.query_builder()

        query.append(
            "CREATE OR REPLACE PROPERTY GRAPH {full_name:i}",
            {
                "full_name": bp.full_name,
            },
        )

        if comment is not None:
            query.append_nl(
                "COMMENT = {comment}",
                {
                    "comment": comment,
                },
            )

        query.append_nl("VERTEX TABLES (")

        for idx, e in enumerate(bp.vertex_tables):
            self._append_element(query, e, idx)

        query.append_nl(")")

        if bp.edge_tables:
            query.append_nl("EDGE TABLES (")

            for idx, e in enumerate(bp.edge_tables):
                self._append_element(query, e, idx)

            query.append_nl(")")

        return query

    def _append_element(self, query, e: PropertyGraphElement, idx):
        comma = "  " if idx == 0 else ", "

        if e.sql:
            query.append_nl("  {comma:r}({sql:r})", {"comma": comma, "sql": e.sql})
        else:
            query.append_nl("  {comma:r}{table_name:i}", {"comma": comma, "table_name": e.table_name})

        if e.alias:
            query.append("AS {alias:i}", {"alias": e.alias})

        if e.key:
            query.append("KEY ({key:i})", {"key": e.key})

        for direction, ref in (("SOURCE", e.source), ("DESTINATION", e.destination)):
            if ref is None:
                continue

            query.append(
                "{direction:r} KEY ({key:i}) REFERENCES {references:i}",
                {
                    "direction": direction,
                    "key": ref.key,
                    "references": ref.references,
                },
            )

            if ref.columns:
                query.append("({columns:i})", {"columns": ref.columns})

        if e.label:
            query.append("LABEL {label:i}", {"label": e.label})
        elif e.default_label:
            query.append("DEFAULT LABEL")

        if e.properties:
            query.append("PROPERTIES ({properties:r})", {"properties": ", ".join(e.properties)})
        elif e.no_properties:
            query.append("NO PROPERTIES")
