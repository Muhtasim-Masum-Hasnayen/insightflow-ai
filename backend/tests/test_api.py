"""API tests using FastAPI's TestClient. Uses an isolated temporary data directory."""
import io
import os

import pandas as pd
import pytest
from fastapi.testclient import TestClient

SALES = """Order ID,Order Date,Customer Name,Product,Category,Region,Quantity,Unit Price,Revenue,Cost,Profit
1,2025-01-05,Alice,Laptop Pro,Electronics,North,1,1200,1200,800,400
2,2025-01-19,Bob,Desk Chair,Furniture,South,2,180,360,200,160
3,2025-02-02,Alice,Gel Pens,Stationery,East,4,5,20,12,8
4,2025-02-14,Cara,Standing Desk,Furniture,West,1,450,450,300,150
5,2025-03-03,Bob,Wireless Mouse,Electronics,North,3,25,75,40,35
"""
MESSY = SALES + "1,2025-01-05,Alice,Laptop Pro,Electronics,North,1,1200,1200,800,400\n" \
                "6,2025-03-20,,Gel Pens,Stationery,,2,5,10,6,4\n"


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    data_dir = tmp_path_factory.mktemp("data")
    os.environ["DATA_DIR"] = str(data_dir)
    os.environ["DATABASE_PATH"] = str(data_dir / "test.db")
    os.environ["LLM_PROVIDER"] = "none"
    os.environ["LLM_API_KEY"] = ""
    from app.main import app
    with TestClient(app) as c:
        yield c


def upload(client, name, text):
    data = text if isinstance(text, bytes) else text.encode()
    return client.post("/api/datasets/upload", files={"file": (name, data, "text/csv")})


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"
    assert r.json()["llm_configured"] is False


def test_upload_csv_reports_shape(client):
    r = upload(client, "sales.csv", SALES)
    assert r.status_code == 201
    body = r.json()
    assert body["rows"] == 5 and body["columns"] == 11
    assert "raw_path" not in body


def test_upload_excel(client):
    buf = io.BytesIO()
    pd.read_csv(io.StringIO(SALES)).to_excel(buf, index=False)
    r = client.post(
        "/api/datasets/upload",
        files={"file": ("sales.xlsx", buf.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert r.status_code == 201
    assert r.json()["rows"] == 5


def test_rejects_unsupported_type(client):
    assert upload(client, "notes.txt", b"hello").status_code == 415


def test_rejects_empty_file(client):
    assert upload(client, "empty.csv", b"").status_code == 400


def test_profile_detects_duplicates_and_missing(client):
    ds = upload(client, "messy.csv", MESSY).json()
    p = client.get(f"/api/datasets/{ds['id']}/profile").json()
    assert p["duplicate_rows"] >= 1
    assert p["missing_values"] >= 2


def test_cleaning_keeps_original_unchanged(client):
    ds_id = upload(client, "messy2.csv", MESSY).json()["id"]
    before = client.get(f"/api/datasets/{ds_id}/profile").json()
    result = client.post(f"/api/datasets/{ds_id}/clean").json()
    assert result["rows_after"] < result["rows_before"]
    after = client.get(f"/api/datasets/{ds_id}/profile").json()
    assert after["duplicate_rows"] == before["duplicate_rows"]
    assert after["missing_values"] == before["missing_values"]


def test_dashboard_revenue_kpi_matches_pandas(client):
    ds_id = upload(client, "sales3.csv", SALES).json()["id"]
    dash = client.get(f"/api/datasets/{ds_id}/dashboard").json()
    kpis = {k["label"]: k["value"] for k in dash["kpis"]}
    assert kpis["Total Revenue"] == 2105.0
    assert kpis["Total Profit"] == 753.0
    assert kpis["Total Orders"] == 5


def test_dashboard_filter_changes_results(client):
    ds_id = upload(client, "sales4.csv", SALES).json()["id"]
    dash = client.get(f"/api/datasets/{ds_id}/dashboard", params={"region": "North"}).json()
    kpis = {k["label"]: k["value"] for k in dash["kpis"]}
    assert kpis["Total Revenue"] == 1275.0


def test_ask_top_products_is_calculated(client):
    ds_id = upload(client, "sales5.csv", SALES).json()["id"]
    r = client.post(f"/api/datasets/{ds_id}/ask", json={"question": "What are the top 3 selling products?"})
    body = r.json()
    assert body["supported"] is True
    assert body["chart"] is not None
    assert len(body["chart"]["data"]) == 3


def test_ask_average_order_value(client):
    ds_id = upload(client, "sales6.csv", SALES).json()["id"]
    body = client.post(f"/api/datasets/{ds_id}/ask", json={"question": "What is the average order value?"}).json()
    assert body["supported"] is True
    assert body["calculation"]["total_revenue"] == 2105.0


def test_ask_unrelated_question_is_declined(client):
    ds_id = upload(client, "sales7.csv", SALES).json()["id"]
    body = client.post(f"/api/datasets/{ds_id}/ask", json={"question": "What is the weather in Paris?"}).json()
    assert body["supported"] is False


def test_missing_columns_are_handled(client):
    ds_id = upload(client, "names.csv", "Name,Score\nA,1\nB,2\n").json()["id"]
    dash = client.get(f"/api/datasets/{ds_id}/dashboard").json()
    assert dash["kpis"] == []
    body = client.post(f"/api/datasets/{ds_id}/ask", json={"question": "What is the average order value?"}).json()
    assert body["supported"] is False


def test_delete_dataset(client):
    ds_id = upload(client, "temp.csv", SALES).json()["id"]
    assert client.delete(f"/api/datasets/{ds_id}").status_code == 204
    assert client.get(f"/api/datasets/{ds_id}/profile").status_code == 404
