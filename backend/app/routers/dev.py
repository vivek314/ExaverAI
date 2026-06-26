import uuid

from fastapi import APIRouter, HTTPException, Query, UploadFile

from app.dependencies import get_supabase, get_supabase_authed
from app.tools.extraction import extract_invoice_fields, validate_gstin
from app.tools.ocr import ocr_extract
from app.tools.storage import store_file

router = APIRouter(prefix="/dev", tags=["dev"])


@router.post("/ocr-test")
async def ocr_test(file: UploadFile, firm_id: str, client_id: str):
    file_bytes = await file.read()
    metadata = {"firm_id": firm_id, "client_id": client_id, "filename": file.filename}

    try:
        file_id = store_file(file_bytes, metadata)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

    ocr_result = ocr_extract(file_id)
    return {"file_id": file_id, "ocr_result": ocr_result.model_dump()}


@router.post("/extract-test")
async def extract_test(file: UploadFile, firm_id: str, client_id: str):
    file_bytes = await file.read()
    metadata = {"firm_id": firm_id, "client_id": client_id, "filename": file.filename}

    try:
        file_id = store_file(file_bytes, metadata)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

    fields = extract_invoice_fields(file_id, is_file_id=True)
    gstin_valid = validate_gstin(fields.supplier_gstin) if fields.supplier_gstin else None
    return {"file_id": file_id, "fields": fields.model_dump(), "gstin_valid": gstin_valid}


@router.post("/rls-test")
async def rls_test():
    from app.config import settings

    sb = get_supabase()
    firm_a_id = str(uuid.uuid4())
    firm_b_id = str(uuid.uuid4())
    user_a_email = f"rls-test-a-{firm_a_id[:8]}@xaver.internal"
    user_b_email = f"rls-test-b-{firm_b_id[:8]}@xaver.internal"
    password = "Test1234!"

    auth_user_a_id = None
    auth_user_b_id = None

    try:
        # Create firms
        sb.table("firms").insert({"id": firm_a_id, "name": "RLS Test Firm A"}).execute()
        sb.table("firms").insert({"id": firm_b_id, "name": "RLS Test Firm B"}).execute()

        # Create Supabase Auth users
        resp_a = sb.auth.admin.create_user({"email": user_a_email, "password": password, "email_confirm": True})
        auth_user_a_id = resp_a.user.id
        resp_b = sb.auth.admin.create_user({"email": user_b_email, "password": password, "email_confirm": True})
        auth_user_b_id = resp_b.user.id

        # Insert users table rows linking auth users to firms
        sb.table("users").insert({"id": auth_user_a_id, "firm_id": firm_a_id, "email": user_a_email}).execute()
        sb.table("users").insert({"id": auth_user_b_id, "firm_id": firm_b_id, "email": user_b_email}).execute()

        # Insert one client per firm
        client_a_id = str(uuid.uuid4())
        client_b_id = str(uuid.uuid4())
        sb.table("clients").insert({"id": client_a_id, "firm_id": firm_a_id, "legal_name": "Client A"}).execute()
        sb.table("clients").insert({"id": client_b_id, "firm_id": firm_b_id, "legal_name": "Client B"}).execute()

        # Sign in as each user to get JWT
        from supabase import create_client
        anon_client = create_client(settings.supabase_url, settings.supabase_anon_key)
        session_a = anon_client.auth.sign_in_with_password({"email": user_a_email, "password": password})
        session_b = anon_client.auth.sign_in_with_password({"email": user_b_email, "password": password})
        jwt_a = session_a.session.access_token
        jwt_b = session_b.session.access_token

        # Query clients through RLS-respecting clients
        sb_a = get_supabase_authed(jwt_a)
        sb_b = get_supabase_authed(jwt_b)

        clients_seen_by_a = sb_a.table("clients").select("id, firm_id").execute().data
        clients_seen_by_b = sb_b.table("clients").select("id, firm_id").execute().data

        firm_a_ids_seen_by_a = {r["firm_id"] for r in clients_seen_by_a}
        firm_b_ids_seen_by_b = {r["firm_id"] for r in clients_seen_by_b}

        firm_a_sees_firm_b = firm_b_id in firm_a_ids_seen_by_a
        firm_b_sees_firm_a = firm_a_id in firm_b_ids_seen_by_b
        rls_enforced = not firm_a_sees_firm_b and not firm_b_sees_firm_a

        return {
            "rls_enforced": rls_enforced,
            "firm_a_sees_firm_b": firm_a_sees_firm_b,
            "firm_b_sees_firm_a": firm_b_sees_firm_a,
            "clients_seen_by_a": len(clients_seen_by_a),
            "clients_seen_by_b": len(clients_seen_by_b),
        }

    finally:
        # Clean up in reverse order
        try:
            sb.table("clients").delete().in_("id", [client_a_id, client_b_id]).execute()
        except Exception:
            pass
        try:
            sb.table("users").delete().in_("id", [auth_user_a_id, auth_user_b_id]).execute()
        except Exception:
            pass
        if auth_user_a_id:
            try:
                sb.auth.admin.delete_user(auth_user_a_id)
            except Exception:
                pass
        if auth_user_b_id:
            try:
                sb.auth.admin.delete_user(auth_user_b_id)
            except Exception:
                pass
        try:
            sb.table("firms").delete().in_("id", [firm_a_id, firm_b_id]).execute()
        except Exception:
            pass


@router.post("/recon-test")
async def recon_test():
    """Run reconciliation against fixture files and compare with expected_result.json."""
    import json
    import pathlib
    from decimal import Decimal
    from uuid import UUID

    from app.tools.gstr_loader import load_gstr
    from app.tools.reconciliation import reconcile
    from app.tools.register_loader import load_register

    fixture_dir = pathlib.Path(__file__).parents[2] / "tests" / "fixtures" / "recon"
    register_path = str(fixture_dir / "purchase_register.xlsx")
    gstr_path = str(fixture_dir / "gstr2b.json")
    expected_path = fixture_dir / "expected_result.json"

    register_df = load_register(register_path)
    gstr_df = load_gstr(gstr_path, gstr_type="2B")

    client_id = UUID("00000000-0000-0000-0000-000000000001")
    result = reconcile(register_df, gstr_df, client_id, period="2023-11", gstr_type="2B")

    with open(expected_path) as f:
        expected = json.load(f)

    actual = json.loads(result.model_dump_json())

    # Compare summaries exactly
    summary_diff = {}
    for k, v in expected["summary"].items():
        got = actual["summary"].get(k)
        if got != v:
            summary_diff[k] = {"expected": v, "got": got}

    # Compare scalar totals as Decimal to avoid string repr differences
    total_diffs = {}
    for field in ("total_taxable_register", "total_taxable_gstr", "total_taxable_diff"):
        if Decimal(expected[field]) != Decimal(actual[field]):
            total_diffs[field] = {"expected": expected[field], "got": actual.get(field)}

    # Compare rows as sorted sets keyed by (gstin, invoice_no)
    def _row_key(r):
        return (r["gstin"], r["invoice_no"])

    expected_rows = {_row_key(r): r for r in expected["rows"]}
    actual_rows = {_row_key(r): r for r in actual["rows"]}

    row_diffs = {}
    for key in set(expected_rows) | set(actual_rows):
        exp_r = expected_rows.get(key)
        act_r = actual_rows.get(key)
        if exp_r is None:
            row_diffs[str(key)] = {"expected": None, "got": act_r}
        elif act_r is None:
            row_diffs[str(key)] = {"expected": exp_r, "got": None}
        else:
            field_diffs = {}
            for fld in ("match_type", "cause"):
                if exp_r.get(fld) != act_r.get(fld):
                    field_diffs[fld] = {"expected": exp_r.get(fld), "got": act_r.get(fld)}
            for fld in ("register_amount", "gstr_amount", "diff"):
                ev, av = exp_r.get(fld), act_r.get(fld)
                if (ev is None) != (av is None):
                    field_diffs[fld] = {"expected": ev, "got": av}
                elif ev is not None and av is not None and Decimal(ev) != Decimal(av):
                    field_diffs[fld] = {"expected": ev, "got": av}
            if field_diffs:
                row_diffs[str(key)] = field_diffs

    passed = (
        not summary_diff
        and not total_diffs
        and not row_diffs
        and actual.get("arithmetic_check") == expected.get("arithmetic_check")
    )

    return {
        "pass": passed,
        "summary": actual["summary"],
        "arithmetic_check": actual.get("arithmetic_check"),
        "diff": {
            "summary": summary_diff,
            "totals": total_diffs,
            "rows": row_diffs,
        } if not passed else {},
    }


@router.post("/agent-recon-test")
async def agent_recon_test():
    """Drive run_recon_agent with Phase 5 fixtures; assert schema-valid ReconResult."""
    import json
    import pathlib
    from decimal import Decimal
    from uuid import UUID

    from app.dependencies import get_supabase
    from app.graph.nodes.recon import run_recon_agent

    fixture_dir = pathlib.Path(__file__).parents[2] / "tests" / "fixtures" / "recon"
    register_path = str(fixture_dir / "purchase_register.xlsx")
    gstr_path = str(fixture_dir / "gstr2b.json")
    expected_path = fixture_dir / "expected_result.json"

    CLIENT_ID = "00000000-0000-0000-0000-000000000001"
    FIRM_ID = "00000000-0000-0000-0000-000000000099"

    sb = get_supabase()
    # Insert fixture firm + client (ignore conflicts — rows may already exist from prior runs)
    sb.table("firms").upsert({"id": FIRM_ID, "name": "Agent Test Fixture Firm"}).execute()
    sb.table("clients").upsert({"id": CLIENT_ID, "firm_id": FIRM_ID, "legal_name": "Agent Test Fixture Client"}).execute()

    try:
        state = {
            "client_id": UUID(CLIENT_ID),
            "period": "2023-11",
            "register_source": register_path,
            "gstr_source": gstr_path,
            "gstr_type": "2B",
            "escalate": False,
        }

        result_state = run_recon_agent(state)
    finally:
        # Clean up fixture rows (best-effort)
        try:
            sb.table("reconciliations").delete().eq("client_id", CLIENT_ID).execute()
            sb.table("clients").delete().eq("id", CLIENT_ID).execute()
            sb.table("firms").delete().eq("id", FIRM_ID).execute()
        except Exception:
            pass
    recon_result = result_state["recon_result"]
    recon_id = result_state["recon_id"]
    escalate = result_state["escalate"]

    with open(expected_path) as f:
        expected = json.load(f)

    actual = json.loads(recon_result.model_dump_json())

    # ── Reuse Phase 5 comparison logic ────────────────────────────────────────
    summary_diff = {
        k: {"expected": v, "got": actual["summary"].get(k)}
        for k, v in expected["summary"].items()
        if actual["summary"].get(k) != v
    }

    total_diffs = {
        field: {"expected": expected[field], "got": actual.get(field)}
        for field in ("total_taxable_register", "total_taxable_gstr", "total_taxable_diff")
        if Decimal(expected[field]) != Decimal(actual[field])
    }

    def _row_key(r):
        return (r["gstin"], r["invoice_no"])

    expected_rows = {_row_key(r): r for r in expected["rows"]}
    actual_rows = {_row_key(r): r for r in actual["rows"]}

    row_diffs = {}
    for key in set(expected_rows) | set(actual_rows):
        exp_r = expected_rows.get(key)
        act_r = actual_rows.get(key)
        if exp_r is None:
            row_diffs[str(key)] = {"expected": None, "got": act_r}
        elif act_r is None:
            row_diffs[str(key)] = {"expected": exp_r, "got": None}
        else:
            field_diffs = {}
            for fld in ("match_type", "cause"):
                if exp_r.get(fld) != act_r.get(fld):
                    field_diffs[fld] = {"expected": exp_r.get(fld), "got": act_r.get(fld)}
            for fld in ("register_amount", "gstr_amount", "diff"):
                ev, av = exp_r.get(fld), act_r.get(fld)
                if (ev is None) != (av is None):
                    field_diffs[fld] = {"expected": ev, "got": av}
                elif ev is not None and av is not None and Decimal(ev) != Decimal(av):
                    field_diffs[fld] = {"expected": ev, "got": av}
            if field_diffs:
                row_diffs[str(key)] = field_diffs

    passed = (
        not summary_diff
        and not total_diffs
        and not row_diffs
        and actual.get("arithmetic_check") == expected.get("arithmetic_check")
    )

    return {
        "pass": passed,
        "escalate": escalate,
        "recon_id": str(recon_id),
        "diff": {
            "summary": summary_diff,
            "totals": total_diffs,
            "rows": row_diffs,
        } if not passed else {},
    }


@router.post("/rag-test")
async def rag_test(
    query: str = Query(...),
    period: str = Query(...),
):
    from app.tools.retrieval import (
        effective_date_filter,
        keyword_search,
        rerank,
        vector_search,
    )

    try:
        vec_chunks = vector_search(query, top_k=10)
        kw_chunks = keyword_search(query, top_k=10)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Retrieval error: {e}")

    combined = vec_chunks + kw_chunks

    try:
        reranked = rerank(query, combined, top_k=5)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Rerank error: {e}")

    try:
        filtered = effective_date_filter(reranked, period)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

    return {
        "query": query,
        "period": period,
        "results": [c.model_dump() for c in filtered],
    }
