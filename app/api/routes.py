import re
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.session import SessionLocal
from app.db.models import FieldUsage, ReferenceEdge, Apex, ValidationRule, FlowDoc, Field
from app.ml import embed


router = APIRouter()


def _unique_extend(context_list: list, new_snippets: list) -> None:
    """Extend context_list with new_snippets, skipping duplicates by (line_number, line_content)."""
    if not new_snippets:
        return
    seen = {(c.get("line_number"), c.get("line_content")) for c in context_list}
    for s in new_snippets:
        key = (s.get("line_number"), s.get("line_content"))
        if key not in seen:
            context_list.append(s)
            seen.add(key)


def _get_field_context(text: str, field: str, context_lines: int = 3) -> list:
    """Extract context lines around field usage."""
    if not text:
        return []
    
    lines = text.split('\n')
    context_snippets = []
    
    for i, line in enumerate(lines):
        if field in line:
            # Get context around the line
            start = max(0, i - context_lines)
            end = min(len(lines), i + context_lines + 1)
            
            snippet = {
                "line_number": i + 1,
                "line_content": line.strip(),
                "context": lines[start:end]
            }
            context_snippets.append(snippet)
    
    return context_snippets


def _get_field_context_at_line(text: str, field: str, line_number: int, context_lines: int = 3) -> list:
    """Extract context lines around a specific line number where field is used."""
    if not text:
        return []
    
    lines = text.split('\n')
    if line_number < 1 or line_number > len(lines):
        return []
    
    # Get context around the specific line
    start = max(0, line_number - 1 - context_lines)
    end = min(len(lines), line_number - 1 + context_lines + 1)
    
    snippet = {
        "line_number": line_number,
        "line_content": lines[line_number - 1].strip(),
        "context": lines[start:end]
    }
    
    return [snippet]


def _canonicalize_dot(db: Session, text: str) -> str | None:
    """Given text like 'Account.Name' (any case), try to map to canonical Object.Field from DB."""
    if '.' not in text:
        return None
    obj_raw, fld_raw = text.split('.', 1)
    obj = obj_raw.strip()
    fld = fld_raw.strip()
    # Find exact object
    f = db.query(Field).filter(Field.object_api.ilike(obj), Field.field_api.ilike(fld)).first()
    if f:
        return f"{f.object_api}.{f.field_api}"
    # Try label match for field
    f = db.query(Field).filter(Field.object_api.ilike(obj), Field.label.ilike(fld)).first()
    if f:
        return f"{f.object_api}.{f.field_api}"
    # Title-case fallback
    return f"{obj[:1].upper()}{obj[1:].lower()}.{fld[:1].upper()}{fld[1:]}"


def _resolve_field_key(db: Session, q: str) -> str | None:
    """Resolve natural language like 'account name field' or 'name of account' to Object.Field."""
    s = q.lower()
    # Strip filler words
    s = re.sub(r"\b(field|the|of|in|for|object)\b", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    # Try direct dot first present anywhere
    m = re.search(r"([a-zA-Z][\w]*)\s*\.\s*([a-zA-Z][\w]*)", s)
    if m:
        cand = f"{m.group(1)}.{m.group(2)}"
        key = _canonicalize_dot(db, cand)
        if key:
            return key
    # Try patterns: '<object> <field>' (two consecutive tokens)
    m2 = re.search(r"\b([a-zA-Z][\w]*)\s+([a-zA-Z][\w]*)\b", s)
    if m2:
        obj_tok, fld_tok = m2.group(1), m2.group(2)
        # Find matching object in DB
        obj_exists = db.query(Field.object_api).filter(Field.object_api.ilike(obj_tok)).limit(1).first()
        if obj_exists:
            # Prefer field_api match, fallback to label
            f = db.query(Field).filter(Field.object_api.ilike(obj_tok), Field.field_api.ilike(fld_tok)).first()
            if not f:
                f = db.query(Field).filter(Field.object_api.ilike(obj_tok), Field.label.ilike(fld_tok)).first()
            if f:
                return f"{f.object_api}.{f.field_api}"
    return None


def get_db():
    db = SessionLocal()
    try: yield db
    finally: db.close()


@router.get("/health")
def health():
    return {"ok": True}


@router.get("/references")
def references(field: str, db: Session = Depends(get_db)):
    rows = db.query(ReferenceEdge).filter(ReferenceEdge.to_key == field).all()
    
    # Group by source (from_type, from_id)
    grouped = {}
    for r in rows:
        key = (r.from_type, r.from_id)
        bucket = grouped.get(key)
        if not bucket:
            item = {
                "from_type": r.from_type,
                "from_id": r.from_id,
                "ref_kind": r.ref_kind,
                "to_key": r.to_key,
                "occurrences": 0,
                "contexts": []
            }
            # Enrich based on type once
            if r.from_type == "Apex":
                apex = db.query(Apex).filter(Apex.id == r.from_id).first()
                if apex:
                    item.update({
                        "apex_name": apex.name,
                        "apex_kind": apex.kind,
                    })
                    _unique_extend(item["contexts"], _get_field_context_at_line(apex.body, field, r.line_number))
            elif r.from_type == "ValidationRule":
                vr = db.query(ValidationRule).filter(ValidationRule.id == r.from_id).first()
                if vr:
                    item.update({
                        "object_api": vr.object_api,
                        "rule_name": vr.name,
                    })
                    _unique_extend(item["contexts"], _get_field_context(vr.formula, field))
            elif r.from_type == "Flow":
                flow = db.query(FlowDoc).filter(FlowDoc.id == r.from_id).first()
                if flow:
                    item.update({
                        "flow_name": flow.api_name,
                        "version": flow.version,
                        "status": flow.status
                    })
            item["occurrences"] = 1
            grouped[key] = item
        else:
            # Add additional occurrence/context to existing item
            if r.from_type == "Apex":
                apex = db.query(Apex).filter(Apex.id == r.from_id).first()
                if apex:
                    _unique_extend(bucket["contexts"], _get_field_context_at_line(apex.body, field, r.line_number))
            bucket["occurrences"] += 1
    
    detailed_items = list(grouped.values())
    return {"field": field, "count": len(detailed_items), "items": detailed_items}


@router.get("/ask")
def ask(q: str, db: Session = Depends(get_db)):
    # Check if this is a field reference query
    field_query_patterns = [
        r"where is (.+?) used",
        r"where is (.+?) referenced", 
        r"where is (.+?) mentioned",
        r"usage of (.+?)",
        r"references to (.+?)",
        r"where is (.+?) field used",
        r"where is (.+?) field referenced",
        r"where is (.+?) field mentioned",
    ]
    
    field_name = None
    for pattern in field_query_patterns:
        match = re.search(pattern, q.lower())
        if match:
            field_name = match.group(1).strip()
            break
    
    # Try resolve from captured text or full query
    key = None
    if field_name:
        # If contains dot, canonicalize, else resolve from tokens
        key = _canonicalize_dot(db, field_name) if '.' in field_name else _resolve_field_key(db, field_name)
    if not key:
        key = _resolve_field_key(db, q)
    
    if key:
        rows = db.query(ReferenceEdge).filter(ReferenceEdge.to_key == key).all()
        
        # Group by source (from_type, from_id)
        grouped = {}
        for r in rows:
            k = (r.from_type, r.from_id)
            bucket = grouped.get(k)
            if not bucket:
                ref = {
                    "from_type": r.from_type,
                    "from_id": r.from_id,
                    "ref_kind": r.ref_kind,
                    "to_key": r.to_key,
                    "occurrences": 0,
                    "contexts": []
                }
                if r.from_type == "Apex":
                    apex = db.query(Apex).filter(Apex.id == r.from_id).first()
                    if apex:
                        ref.update({
                            "apex_name": apex.name,
                            "apex_kind": apex.kind,
                        })
                        _unique_extend(ref["contexts"], _get_field_context_at_line(apex.body, key, r.line_number))
                elif r.from_type == "ValidationRule":
                    vr = db.query(ValidationRule).filter(ValidationRule.id == r.from_id).first()
                    if vr:
                        ref.update({
                            "object_api": vr.object_api,
                            "rule_name": vr.name,
                        })
                        _unique_extend(ref["contexts"], _get_field_context(vr.formula, key))
                elif r.from_type == "Flow":
                    flow = db.query(FlowDoc).filter(FlowDoc.id == r.from_id).first()
                    if flow:
                        ref.update({
                            "flow_name": flow.api_name,
                            "version": flow.version,
                            "status": flow.status
                        })
                ref["occurrences"] = 1
                grouped[k] = ref
            else:
                if r.from_type == "Apex":
                    apex = db.query(Apex).filter(Apex.id == r.from_id).first()
                    if apex:
                        _unique_extend(bucket["contexts"], _get_field_context_at_line(apex.body, key, r.line_number))
                bucket["occurrences"] += 1
        
        detailed_references = list(grouped.values())
        
        return {
            "query": q,
            "field": key,
            "count": len(detailed_references),
            "references": detailed_references
        }
    else:
        # Use ML search for general queries
        if not embed.embed_index:
            return {"error": "embedding index not built yet", "hint": "run scripts/build_embeddings.py"}
        hits = embed.embed_index.search(q, k=5)
        return {"query": q, "hits": hits}