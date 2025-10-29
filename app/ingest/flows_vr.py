from app.sf.client import SFClient
from app.db.session import SessionLocal
from app.db.models import FlowDoc, ValidationRule
from sqlalchemy import select

def _to_int(v, default=0):
    try:
        return int(v)
    except (TypeError, ValueError):
        return default


def ingest_flows_and_vr():
    sf = SFClient(); db = SessionLocal()
    try:
        # Flows (Tooling stub — many orgs expose simplified JSON)
        # -------- Pull definitions (name + active version id if any) --------
        defs = sf.tooling("SELECT Id, DeveloperName, ActiveVersionId FROM FlowDefinition").get("records", [])
        def_by_id = {d["Id"]: d for d in defs}
        active_ids = [d["ActiveVersionId"] for d in defs if d.get("ActiveVersionId")]

        # -------- Resolve active version numbers (from Flow rows) ------------
        active_vernum_by_flowid = {}
        if active_ids:
            in_list = ",".join([f"'{x}'" for x in active_ids])
            q = f"SELECT Id, VersionNumber FROM Flow WHERE Id IN ({in_list})"
            for r in sf.tooling(q).get("records", []):
                active_vernum_by_flowid[r["Id"]] = r.get("VersionNumber")

        # -------- Pull all Flow rows and map name via relationship ----------
        flows = sf.tooling(
            "SELECT Id, DefinitionId, Definition.DeveloperName, VersionNumber, Status "
            "FROM Flow"
        ).get("records", [])

        for f in flows:
            dev_name = (f.get("Definition") or {}).get("DeveloperName")
            if not dev_name and f.get("DefinitionId"):
                d = def_by_id.get(f["DefinitionId"])
                dev_name = d.get("DeveloperName") if d else None
            dev_name = dev_name or ""

            version_num = _to_int(f.get("VersionNumber"), 0)
            status = f.get("Status") or "Unknown"

            # Try to fetch full Flow metadata JSON via tooling_get
            full = None
            md = {}
            try:
                full = sf.tooling_get("Flow", f["Id"]) or {}
                md = full.get("Metadata") or {}
            except Exception:
                md = {}

            existing = db.execute(
                select(FlowDoc).where(FlowDoc.api_name == dev_name, FlowDoc.version == version_num)
            ).scalar_one_or_none()

            if not existing:
                db.add(FlowDoc(
                    api_name=dev_name,
                    version=version_num,
                    status=status,
                    json=md
                ))
            else:
                existing.status = status
                # update stored JSON if we fetched anything
                if md:
                    existing.json = md

        # Validation Rules
        qv = ("SELECT Id, Active, ValidationName, "
              "EntityDefinition.QualifiedApiName, ErrorMessage, ErrorDisplayField "
              "FROM ValidationRule")
        recs = sf.tooling(qv).get("records", [])

        for r in recs:
            obj_api = (r.get("EntityDefinition") or {}).get("QualifiedApiName", "")
            # Fetch full Tooling record to access Metadata.errorConditionFormula
            full = sf.tooling_get("ValidationRule", r["Id"])
            md = full.get("Metadata") or {}
            formula = md.get("errorConditionFormula", "")

            existing = db.execute(
                select(ValidationRule).where(
                    ValidationRule.object_api == obj_api,
                    ValidationRule.name == (r.get("ValidationName", "") or "")
                )
            ).scalar_one_or_none()

            if not existing:
                db.add(ValidationRule(
                    object_api=obj_api,
                    name=r.get("ValidationName", "") or "",
                    formula=formula
                ))
            else:
                existing.formula = formula
        db.commit()
    finally:
        db.close()