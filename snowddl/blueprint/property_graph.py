from typing import List, Optional

from .ident import Ident, SchemaObjectIdent
from ..model import BaseModelWithConfig


class PropertyGraphKeyReference(BaseModelWithConfig):
    # SOURCE KEY (key) REFERENCES <vertex alias> (columns), and the same for DESTINATION.
    key: List[Ident]
    references: Ident
    columns: Optional[List[Ident]] = None


class PropertyGraphElement(BaseModelWithConfig):
    # A vertex or edge table. Exactly one of table_name / sql is set; the parser enforces it.
    table_name: Optional[SchemaObjectIdent] = None
    sql: Optional[str] = None
    alias: Optional[Ident] = None
    key: Optional[List[Ident]] = None
    label: Optional[Ident] = None
    default_label: bool = False
    # Each item is emitted verbatim: a column name or `<expr> AS <name>`.
    properties: Optional[List[str]] = None
    no_properties: bool = False
    # Edge tables only
    source: Optional[PropertyGraphKeyReference] = None
    destination: Optional[PropertyGraphKeyReference] = None
