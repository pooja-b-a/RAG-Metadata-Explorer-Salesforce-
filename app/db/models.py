from sqlalchemy.orm import Mapped, mapped_column, declarative_base
from sqlalchemy import String, Integer, Boolean, Text, JSON, Index

Base = declarative_base()

class SFObject(Base):
    __tablename__ = "objects"
    id: Mapped[int] = mapped_column(primary_key=True)
    api_name: Mapped[str] = mapped_column(String, index=True, unique=True)
    label: Mapped[str] = mapped_column(String)
    is_custom: Mapped[bool]


class Field(Base):
    __tablename__ = "fields"
    id: Mapped[int] = mapped_column(primary_key=True)
    object_api: Mapped[str] = mapped_column(String, index=True)
    field_api: Mapped[str] = mapped_column(String, index=True)
    label: Mapped[str] = mapped_column(String)
    data_type: Mapped[str] = mapped_column(String)
    is_custom: Mapped[bool]
    helptext: Mapped[str] = mapped_column(Text, default="")
    __table_args__ = (Index("idx_obj_field", "object_api", "field_api", unique=True),)


class Apex(Base):
    __tablename__ = "apex"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String, index=True)
    kind: Mapped[str] = mapped_column(String) # Class|Trigger
    body: Mapped[str] = mapped_column(Text)


class FlowDoc(Base):
    __tablename__ = "flows"
    id: Mapped[int] = mapped_column(primary_key=True)
    api_name: Mapped[str] = mapped_column(String, index=True)
    version: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String)
    json: Mapped[dict] = mapped_column(JSON)


class ValidationRule(Base):
    __tablename__ = "validation_rules"
    id: Mapped[int] = mapped_column(primary_key=True)
    object_api: Mapped[str] = mapped_column(String, index=True)
    name: Mapped[str] = mapped_column(String, index=True)
    formula: Mapped[str] = mapped_column(Text)


class ReferenceEdge(Base):
    __tablename__ = "references"
    id: Mapped[int] = mapped_column(primary_key=True)
    from_type: Mapped[str] = mapped_column(String) # Apex|Flow|LWC|VR
    from_id: Mapped[int] = mapped_column(Integer)
    to_type: Mapped[str] = mapped_column(String) # Field|Object|Label
    to_key: Mapped[str] = mapped_column(String) # e.g., Account.Industry
    ref_kind: Mapped[str] = mapped_column(String) # read|write|mention
    line_number: Mapped[int] = mapped_column(Integer, default=0) # Line number where reference occurs
    __table_args__ = (Index("idx_ref_lookup", "to_key"),)


class FieldUsage(Base):
    __tablename__ = "field_usage"
    id: Mapped[int] = mapped_column(primary_key=True)
    object_api: Mapped[str] = mapped_column(String, index=True)
    field_api: Mapped[str] = mapped_column(String, index=True)
    window_days: Mapped[int] = mapped_column(Integer)
    non_null_count: Mapped[int] = mapped_column(Integer)