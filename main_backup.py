from fastapi import FastAPI
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from fastapi import FastAPI, Request
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi import FastAPI, Request, Form
from fastapi.responses import RedirectResponse


app = FastAPI(
    title="시설·장비 점검 요청 관리 API",
    description="사내 시설·장비 고장 요청을 등록하고 처리 상태를 관리하는 API",
    version="1.0.0",
)
templates = Jinja2Templates(directory="templates")
app.mount("/static", StaticFiles(directory="static"), name="static")

requests_db = []
request_id = 1


class MaintenanceRequest(BaseModel):
    requester: str
    location: str
    category: str
    title: str
    description: str
    priority: Optional[str] = "보통"


@app.get("/")
def read_root():
    return {"message": "시설·장비 점검 요청 관리 API입니다."}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/requests")
def create_request(req: MaintenanceRequest):
    global request_id

    new_request = {
        "id": request_id,
        "requester": req.requester,
        "location": req.location,
        "category": req.category,
        "title": req.title,
        "description": req.description,
        "priority": req.priority,
        "status": "접수됨",
        "assignee": None,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }

    requests_db.append(new_request)
    request_id += 1

    return new_request


@app.get("/requests")
def get_requests():
    return requests_db


@app.get("/requests/{request_id}")
def get_request(request_id: int):
    for req in requests_db:
        if req["id"] == request_id:
            return req
    return {"message": "요청을 찾을 수 없습니다."}


@app.patch("/requests/{request_id}/status")
def update_status(request_id: int, status: str):
    for req in requests_db:
        if req["id"] == request_id:
            req["status"] = status
            req["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            return req
    return {"message": "요청을 찾을 수 없습니다."}


@app.patch("/requests/{request_id}/assignee")
def assign_manager(request_id: int, assignee: str):
    for req in requests_db:
        if req["id"] == request_id:
            req["assignee"] = assignee
            req["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            return req
    return {"message": "요청을 찾을 수 없습니다."}


@app.delete("/requests/{request_id}")
def delete_request(request_id: int):
    for req in requests_db:
        if req["id"] == request_id:
            requests_db.remove(req)
            return {"message": "요청이 삭제되었습니다."}
    return {"message": "요청을 찾을 수 없습니다."}

@app.get("/web/requests")
def web_requests(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="list.html",
        context={
            "requests": requests_db
        }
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
    global request_id

    new_request = {
        "id": request_id,
        "requester": requester,
        "location": location,
        "category": category,
        "title": title,
        "description": description,
        "priority": priority,
        "status": "접수됨",
        "assignee": None,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }

    requests_db.append(new_request)
    request_id += 1

    return RedirectResponse(url="/web/requests", status_code=303)
@app.get("/web/requests/{request_id}")
def web_request_detail(request: Request, request_id: int):
    for req in requests_db:
        if req["id"] == request_id:
            return templates.TemplateResponse(
                request=request,
                name="detail.html",
                context={"req": req}
            )

    return {"message": "요청을 찾을 수 없습니다."}


@app.post("/web/requests/{request_id}/status")
def web_update_status(request_id: int, status: str = Form(...)):
    for req in requests_db:
        if req["id"] == request_id:
            req["status"] = status
            req["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            break

    return RedirectResponse(url=f"/web/requests/{request_id}", status_code=303)


@app.post("/web/requests/{request_id}/assignee")
def web_assign_manager(request_id: int, assignee: str = Form(...)):
    for req in requests_db:
        if req["id"] == request_id:
            req["assignee"] = assignee
            req["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            break

    return RedirectResponse(url=f"/web/requests/{request_id}", status_code=303)


@app.post("/web/requests/{request_id}/delete")
def web_delete_request(request_id: int):
    for req in requests_db:
        if req["id"] == request_id:
            requests_db.remove(req)
            break

    return RedirectResponse(url="/web/requests", status_code=303)
@app.get("/web/dashboard")
def web_dashboard(request: Request):
    total = len(requests_db)
    received = sum(1 for req in requests_db if req["status"] == "접수됨")
    checking = sum(1 for req in requests_db if req["status"] == "확인중")
    in_progress = sum(1 for req in requests_db if req["status"] == "처리중")
    completed = sum(1 for req in requests_db if req["status"] == "완료")
    canceled = sum(1 for req in requests_db if req["status"] == "취소")

    pending = received + checking
    recent_requests = list(reversed(requests_db))[:5]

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
        }
    )
