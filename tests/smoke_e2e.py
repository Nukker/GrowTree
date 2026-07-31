# -*- coding: utf-8 -*-
"""Standalone end-to-end smoke test of the full user loop against the real app
(with startup seeding). Run: python tests/smoke_e2e.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Use a throwaway DB file so we don't touch dev data.
os.environ["GROWTREE_DATABASE_URL"] = "sqlite:///./data/smoke.db"

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


def main():
    if os.path.exists("./data/smoke.db"):
        os.remove("./data/smoke.db")
    c = TestClient(app)
    with c:
        r = c.post(
            "/api/auth/register",
            json={"account": "demo@test.com", "password": "pw123456", "nickname": "演示爸爸"},
        ).json()
        h = {"Authorization": f"Bearer {r['data']['token']}"}

        cid = c.post(
            "/api/children", json={"name": "小明", "birthday": "2020-05-01"}, headers=h
        ).json()["data"]["id"]

        subs = {s["name"]: s["id"] for s in c.get("/api/subjects", headers=h).json()["data"]}
        cats = c.get(
            f"/api/categories?subject_id={subs['英语']}", headers=h
        ).json()["data"]
        raz = next(x for x in cats if x["name"] == "RazABC")

        c.post(f"/api/children/{cid}/categories", json={"category_id": raz["id"]}, headers=h)

        u1 = c.post(
            "/api/units", json={"category_id": raz["id"], "name": "Level 1"}, headers=h
        ).json()["data"]
        c.post("/api/units", json={"category_id": raz["id"], "name": "Level 2"}, headers=h)
        c.put(
            f"/api/children/{cid}/progress",
            json={"unit_id": u1["id"], "status": "done"},
            headers=h,
        )

        c.post(
            "/api/records",
            json={
                "child_id": cid,
                "category_id": raz["id"],
                "unit_id": u1["id"],
                "learn_date": "2024-06-01",
                "duration_min": 25,
                "mastery": "good",
                "note": "读完Level1",
            },
            headers=h,
        )

        ov = c.get(f"/api/children/{cid}/overview", headers=h).json()["data"]
        cat = ov[0]["categories"][0]
        assert cat["total_minutes"] == 25
        assert cat["completion_percent"] == 50.0  # 1 of 2 units done
        assert cat["recent_learn_date"] == "2024-06-01"

        tl = c.get(f"/api/records?child_id={cid}", headers=h).json()["data"]
        assert tl["total"] == 1

        print("E2E OK:", ov[0]["subject_name"], "/", cat["category_name"],
              "minutes=", cat["total_minutes"], "pct=", cat["completion_percent"])

    # Release the SQLite file handle before deleting (Windows locks open files).
    from app.db import engine

    engine.dispose()
    if os.path.exists("./data/smoke.db"):
        os.remove("./data/smoke.db")


if __name__ == "__main__":
    sys.exit(main())
