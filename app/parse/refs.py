import regex as re
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.db.models import Apex, ReferenceEdge, FlowDoc, ValidationRule


# More precise regex for Salesforce field references
# Matches patterns like: Account.Name, Contact.Email, Opportunity.Amount
# Also matches: result?.Account?.Name, obj.Account.Name, etc.
# Excludes system methods like System.debug, Test.startTest, etc.
FIELD_REF = re.compile(r"([A-Z][A-Za-z0-9_]+)\s*\?*\s*\.\s*\?*\s*([A-Za-z][A-Za-z0-9_]*)")

# Variable.field (where variable is a local identifier)
VAR_FIELD_REF = re.compile(r"\b([a-zA-Z_][A-Za-z0-9_]*)\s*\?*\s*\.\s*\?*\s*([A-Za-z][A-Za-z0-9_]*)\b")

# Simple variable declarations: Account acc; Contact c = ...; List<Account> accs;
VAR_DECL = re.compile(r"\b(?:List<\s*)?([A-Z][A-Za-z0-9_]*)>?\s+([a-zA-Z_][A-Za-z0-9_]*)\b")

# Foreach over Trigger.new/old: for (Account a : Trigger.new) {
FOR_VAR_DECL = re.compile(r"for\s*\(\s*([A-Z][A-Za-z0-9_]*)\s+([a-zA-Z_][A-Za-z0-9_]*)\s*:\s*Trigger\.(?:new|old)\s*\)")

# Trigger header: trigger Name on Account (before insert, after update)
TRIGGER_ON = re.compile(r"\btrigger\s+\w+\s+on\s+([A-Z][A-Za-z0-9_]*)\s*\(")

# Flow-specific patterns
# {! ... Object.Field ... }
FLOW_BANG_EXPR = re.compile(r"\{![^}]*?([A-Z][A-Za-z0-9_]*)\s*\.\s*([A-Za-z][A-Za-z0-9_]*)[^}]*?\}")
# $Record.Object.Field or $Record__Prior.Object.Field
FLOW_RECORD_EXPR = re.compile(r"\$Record(?:__Prior)?\.[A-Za-z_][\w]*\.([A-Z][A-Za-z0-9_]*)\.([A-Za-z][A-Za-z0-9_]*)")
# JSON pairs: "sObject"/"object" and "field"/"fieldName"
FLOW_JSON_PAIR = re.compile(r"\b(?:sObjectType|sObject|object)\"?\s*:\s*\"([A-Z][A-Za-z0-9_]*)\"[\s\S]*?(?:field|fieldName)\"?\s*:\s*\"([A-Za-z][A-Za-z0-9_]*)\"", re.IGNORECASE)

# Common Salesforce objects to focus on
SALESFORCE_OBJECTS = {
    'Account', 'Contact', 'Opportunity', 'Case', 'Lead', 'User', 'Profile', 
    'PermissionSet', 'Group', 'Queue', 'Campaign', 'Product2', 'Pricebook2',
    'PricebookEntry', 'Quote', 'QuoteLineItem', 'Order', 'OrderItem',
    'Contract', 'Asset', 'Task', 'Event', 'Note', 'Attachment', 'Document',
    'ContentVersion', 'ContentDocument', 'FeedItem', 'FeedComment'
}


def scan_all_refs(db: Session):
    """Scan all metadata types for field references."""
    # Clear existing references to avoid duplicates
    db.query(ReferenceEdge).delete()
    db.commit()
    
    # Collect all references - allow multiple references from same source
    references_to_add = []
    
    # Scan Apex classes and triggers
    for a in db.query(Apex).all():
        body = a.body or ""
        lines = body.split('\n')

        # 1) Direct Object.Field matches
        for line_num, line in enumerate(lines, 1):
            for m in FIELD_REF.finditer(line):
                obj, field = m.group(1), m.group(2)
                if obj in SALESFORCE_OBJECTS:
                    to_key = f"{obj}.{field}"
                    ref_key = ("Apex", a.id, "Field", to_key, "mention", line_num)
                    references_to_add.append(ref_key)

        # 2) Infer variable types from simple declarations and foreach
        var_to_type = {}
        # Trigger sObject context (used mainly to sanity-check types)
        trigger_on_obj = None
        header_match = TRIGGER_ON.search(body)
        if header_match:
            trigger_on_obj = header_match.group(1)

        # Build variable type map by scanning all lines
        for line in lines:
            # foreach style
            for fm in FOR_VAR_DECL.finditer(line):
                typ, var = fm.group(1), fm.group(2)
                if typ in SALESFORCE_OBJECTS:
                    var_to_type[var] = typ
            # declarations
            for dm in VAR_DECL.finditer(line):
                typ, var = dm.group(1), dm.group(2)
                if typ in SALESFORCE_OBJECTS:
                    var_to_type[var] = typ

        # 3) Variable.field usages resolved via var_to_type
        for line_num, line in enumerate(lines, 1):
            for m in VAR_FIELD_REF.finditer(line):
                var, field = m.group(1), m.group(2)
                obj = var_to_type.get(var)
                if obj in SALESFORCE_OBJECTS:
                    to_key = f"{obj}.{field}"
                    ref_key = ("Apex", a.id, "Field", to_key, "mention", line_num)
                    references_to_add.append(ref_key)
    
    # Scan Validation Rules
    for vr in db.query(ValidationRule).all():
        for m in FIELD_REF.finditer(vr.formula or ""):
            obj, field = m.group(1), m.group(2)
            if obj in SALESFORCE_OBJECTS:
                to_key = f"{obj}.{field}"
                ref_key = ("ValidationRule", vr.id, "Field", to_key, "formula")
                references_to_add.append(ref_key)
    
    # Scan Flows (if they have JSON content with field references)
    for flow in db.query(FlowDoc).all():
        if flow.json:
            flow_text = str(flow.json)
            # a) Straight Object.Field in text
            for m in FIELD_REF.finditer(flow_text):
                obj, field = m.group(1), m.group(2)
                if obj in SALESFORCE_OBJECTS:
                    to_key = f"{obj}.{field}"
                    ref_key = ("Flow", flow.id, "Field", to_key, "reference")
                    references_to_add.append(ref_key)
            # b) {! ... Object.Field ... }
            for m in FLOW_BANG_EXPR.finditer(flow_text):
                obj, field = m.group(1), m.group(2)
                if obj in SALESFORCE_OBJECTS:
                    to_key = f"{obj}.{field}"
                    ref_key = ("Flow", flow.id, "Field", to_key, "reference")
                    references_to_add.append(ref_key)
            # c) $Record.Object.Field patterns
            for m in FLOW_RECORD_EXPR.finditer(flow_text):
                obj, field = m.group(1), m.group(2)
                if obj in SALESFORCE_OBJECTS:
                    to_key = f"{obj}.{field}"
                    ref_key = ("Flow", flow.id, "Field", to_key, "reference")
                    references_to_add.append(ref_key)
            # d) JSON pair object+field
            for m in FLOW_JSON_PAIR.finditer(flow_text):
                obj, field = m.group(1), m.group(2)
                # normalize case
                if obj in SALESFORCE_OBJECTS:
                    to_key = f"{obj}.{field}"
                    ref_key = ("Flow", flow.id, "Field", to_key, "reference")
                    references_to_add.append(ref_key)
    
    # Add all references
    for ref_tuple in references_to_add:
        if len(ref_tuple) == 6:  # Has line number
            db.add(ReferenceEdge(
                from_type=ref_tuple[0],
                from_id=ref_tuple[1], 
                to_type=ref_tuple[2], 
                to_key=ref_tuple[3], 
                ref_kind=ref_tuple[4],
                line_number=ref_tuple[5]
            ))
        else:  # No line number
            db.add(ReferenceEdge(
                from_type=ref_tuple[0],
                from_id=ref_tuple[1], 
                to_type=ref_tuple[2], 
                to_key=ref_tuple[3], 
                ref_kind=ref_tuple[4]
            ))
    
    db.commit()

# Keep the old function for backward compatibility
def scan_apex_refs(db: Session):
    scan_all_refs(db)