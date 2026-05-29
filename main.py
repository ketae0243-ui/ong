from fastapi import FastAPI, Request, Form
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
import sqlite3

app = FastAPI(
    title="시설·장비 점검 요청 관리 API",
    description="사내 시설·장비 고장 요청을 등록하고 처리 상태를 관리하는 API",
    version="1.0.0",
)

templates = Jinja2Templates(directory="templates")
app.mount("/static", StaticFiles(directory="static"), name="static")

DB_NAME = "requests.db"


def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS maintenance_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            requester TEXT NOT NULL,
            location TEXT NOT NULL,
            category TEXT NOT NULL,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            priority TEXT DEFAULT '보통',
            status TEXT DEFAULT '접수됨',
            assignee TEXT,
            created_at TEXT,
            updated_at TEXT
        )
    """)
    conn.commit()
    conn.close()


init_db()


class MaintenanceRequest(BaseModel):
    requester: str
    location: str
    category: str
    title: str
    description: str
    priority: Optional[str] = "보통"


@app.get("/")
def read_root():
    return RedirectResponse(url="/web/requests")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/requests")
def create_request(req: MaintenanceRequest):
    conn = get_db_connection()
    cursor = conn.execute(
        """
        INSERT INTO maintenance_requests
        (requester, location, category, title, description, priority, status, assignee, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            req.requester,
            req.location,
            req.category,
            req.title,
            req.description,
            req.priority,
            "접수됨",
            None,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            None,
        )
    )
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()
    return {"message": "요청이 등록되었습니다.", "id": new_id}


@app.get("/requests")
def get_requests():
    conn = get_db_connection()
    rows = conn.execute("SELECT * FROM maintenance_requests ORDER BY id DESC").fetchall()
    conn.close()
    return [dict(row) for row in rows]


@app.get("/requests/{request_id}")
def get_request(request_id: int):
    conn = get_db_connection()
    row = conn.execute(
        "SELECT * FROM maintenance_requests WHERE id = ?",
        (request_id,)
    ).fetchone()
    conn.close()

    if row is None:
        return {"message": "요청을 찾을 수 없습니다."}

    return dict(row)


@app.patch("/requests/{request_id}/status")
def update_status(request_id: int, status: str):
    conn = get_db_connection()
    conn.execute(
        "UPDATE maintenance_requests SET status = ?, updated_at = ? WHERE id = ?",
        (status, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), request_id)
    )
    conn.commit()
    conn.close()
    return {"message": "상태가 변경되었습니다."}


@app.patch("/requests/{request_id}/assignee")
def assign_manager(request_id: int, assignee: str):
    conn = get_db_connection()
    conn.execute(
        "UPDATE maintenance_requests SET assignee = ?, updated_at = ? WHERE id = ?",
        (assignee, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), request_id)
    )
    conn.commit()
    conn.close()
    return {"message": "담당자가 지정되었습니다."}


@app.delete("/requests/{request_id}")
def delete_request(request_id: int):
    conn = get_db_connection()
    conn.execute("DELETE FROM maintenance_requests WHERE id = ?", (request_id,))
    conn.commit()
    conn.close()
    return {"message": "요청이 삭제되었습니다."}


@app.get("/web/requests")
def web_requests(request: Request):
    conn = get_db_connection()
    rows = conn.execute("SELECT * FROM maintenance_requests ORDER BY id DESC").fetchall()
    conn.close()

    return templates.TemplateResponse(
        request=request,
        name="list.html",
        context={"requests": [dict(row) for row in rows]}
    )


@app.get("/web/requests/new")
def web_create_request_form(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="create.html",
        context={}
    )


@app.post("/web/requests/new")
def web_create_request(
    requester: str = Form(...),
    location: str = Form(...),
    category: str = Form(...),
    title: str = Form(...),
    description: str = Form(...),
    priority: str = Form(...)
):
    conn = get_db_connection()
    conn.execute(
        """
        INSERT INTO maintenance_requests
        (requester, location, category, title, description, priority, status, assignee, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            requester,
            location,
            category,
            title,
            description,
            priority,
            "접수됨",
            None,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            None,
        )
    )
    conn.commit()
    conn.close()

    return RedirectResponse(url="/web/requests", status_code=303)


@app.get("/web/requests/{request_id}")
def web_request_detail(request: Request, request_id: int):
    conn = get_db_connection()
    row = conn.execute(
        "SELECT * FROM maintenance_requests WHERE id = ?",
        (request_id,)
    ).fetchone()
    conn.close()

    if row is None:
        return {"message": "요청을 찾을 수 없습니다."}

    return templates.TemplateResponse(
        request=request,
        name="detail.html",
        context={"req": dict(row)}
    )


@app.post("/web/requests/{request_id}/status")
def web_update_status(request_id: int, status: str = Form(...)):
    conn = get_db_connection()
    conn.execute(
        "UPDATE maintenance_requests SET status = ?, updated_at = ? WHERE id = ?",
        (status, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), request_id)
    )
    conn.commit()
    conn.close()

    return RedirectResponse(url=f"/web/requests/{request_id}", status_code=303)


@app.post("/web/requests/{request_id}/assignee")
def web_assign_manager(request_id: int, assignee: str = Form(...)):
    conn = get_db_connection()
    conn.execute(
        "UPDATE maintenance_requests SET assignee = ?, updated_at = ? WHERE id = ?",
        (assignee, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), request_id)
    )
    conn.commit()
    conn.close()

    return RedirectResponse(url=f"/web/requests/{request_id}", status_code=303)


@app.post("/web/requests/{request_id}/delete")
def web_delete_request(request_id: int):
    conn = get_db_connection()
    conn.execute("DELETE FROM maintenance_requests WHERE id = ?", (request_id,))
    conn.commit()
    conn.close()

    return RedirectResponse(url="/web/requests", status_code=303)


@app.get("/web/dashboard")
def web_dashboard(request: Request):
    conn = get_db_connection()
    rows = conn.execute("SELECT * FROM maintenance_requests ORDER BY id DESC").fetchall()
    conn.close()

    requests = [dict(row) for row in rows]

    total = len(requests)
    received = sum(1 for req in requests if req["status"] == "접수됨")
    checking = sum(1 for req in requests if req["status"] == "확인중")
    in_progress = sum(1 for req in requests if req["status"] == "처리중")
    completed = sum(1 for req in requests if req["status"] == "완료")
    canceled = sum(1 for req in requests if req["status"] == "취소")

    pending = received + checking
    def rate(value):
        if total == 0:
            return 0
        return int((value / total) * 100)

    received_rate = rate(received)
    checking_rate = rate(checking)
    in_progress_rate = rate(in_progress)
    completed_rate = rate(completed)
    recent_requests = requests[:5]

    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "total": total,
            "received": received,
            "checking": checking,
            "in_progress": in_progress,
            "completed": completed,
            "canceled": canceled,
            "pending": pending,
            "recent_requests": recent_requests,
            "received_rate": received_rate,
            "checking_rate": checking_rate,
            "in_progress_rate": in_progress_rate,
            "completed_rate": completed_rate,  
        }
    )
@app.get("/user/request")
def user_request_form(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="user_request.html",
        context={}
    )


@app.post("/user/request")
def user_create_request(
    requester: str = Form(...),
    location: str = Form(...),
    category: str = Form(...),
    title: str = Form(...),
    description: str = Form(...),
):
    conn = get_db_connection()
    conn.execute(
        """
        INSERT INTO maintenance_requests
        (requester, location, category, title, description, priority, status, assignee, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            requester,
            location,
            category,
            title,
            description,
            "미지정",
            "접수됨",
            None,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            None,
        )
    )
    conn.commit()
    conn.close()

    return RedirectResponse(url="/user/success", status_code=303)


@app.get("/user/success")
def user_success(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="user_success.html",
        context={}
    )
@app.get("/admin/requests")
def admin_requests(request: Request):
    return web_requests(request)


@app.get("/admin/requests/{request_id}")
def admin_request_detail(request: Request, request_id: int):
    return web_request_detail(request, request_id)


@app.get("/admin/dashboard")
def admin_dashboard(request: Request):
    return web_dashboard(request)
@app.post("/admin/requests/{request_id}/priority")
def admin_update_priority(request_id: int, priority: str = Form(...)):
    conn = get_db_connection()

    conn.execute(
        """
        UPDATE maintenance_requests
        SET priority = ?, updated_at = ?
        WHERE id = ?
        """,
        (
            priority,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            request_id
        )
    )

    conn.commit()
    conn.close()

    return RedirectResponse(
        url=f"/admin/requests/{request_id}",
        status_code=303
    )
