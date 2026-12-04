#!/usr/bin/env python3
import os, base64, hashlib, shutil
from pathlib import Path
from typing import Optional
from fastapi import FastAPI, Query, HTTPException, Body, Request
from fastapi.responses import HTMLResponse, RedirectResponse, FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import uvicorn

app = FastAPI(title="File Tree Viewer")
ROOT_DIR = Path(os.environ.get("FILE_TREE_ROOT", os.path.expanduser("~")))
FILEBROWSER_URL = os.environ.get("FILEBROWSER_URL", "https://localhost:8443")
PORT = int(os.environ.get("FILE_TREE_PORT", "8444"))
SESSION_SECRET = "ftv-fixed-secret-2026"
MAX_FILE_SIZE = 10 * 1024 * 1024
TEXT_EXTENSIONS = {'.txt','.md','.py','.js','.ts','.html','.css','.json','.xml',
    '.yaml','.yml','.sh','.bash','.zsh','.c','.cpp','.h','.java','.go','.rs',
    '.rb','.php','.sql','.log','.cfg','.ini','.conf','.toml','.env','.gitignore',
    '.dockerfile','.makefile','.csv','.tsv','.rst','.tex','.latex','.r','.m',
    '.swift','.kt','.scala'}
IMAGE_EXTENSIONS = {'.jpg','.jpeg','.png','.gif','.svg','.webp','.bmp','.ico'}
templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))
app.mount("/static", StaticFiles(directory=str(Path(__file__).parent / "static")), name="static")

def get_password():
    pwd_file = Path.home() / ".file-tree-viewer" / ".password"
    if pwd_file.exists():
        return pwd_file.read_text().strip()
    return os.environ.get("FILE_TREE_PASSWORD", "")

def hash_password(p):
    return hashlib.sha256((p + SESSION_SECRET).encode()).hexdigest()

def is_authed(request):
    pwd = get_password()
    if not pwd:
        return True
    return request.cookies.get("ftv_session") == hash_password(pwd)

def require_api_auth(request):
    if not is_authed(request):
        raise HTTPException(status_code=401, detail="Unauthorized")

def check_path(p):
    try:
        p.resolve().relative_to(ROOT_DIR.resolve())
    except ValueError:
        raise HTTPException(status_code=403, detail="Access denied")

def get_dir_contents(dir_path, show_hidden=False):
    entries = []
    for item in sorted(dir_path.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower())):
        if not show_hidden and item.name.startswith('.'):
            if item.name not in {'.filebrowser','.config','.ssh','.termux','.file-tree-viewer'}:
                continue
        entries.append({"name": item.name, "path": str(item), "is_dir": item.is_dir(),
            "size": item.stat().st_size if item.is_file() else 0})
    return entries

@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse(name="login.html", request=request, context={})

@app.post("/api/login")
async def do_login(request: Request, password: str = Body(..., embed=True)):
    pwd = get_password()
    if not pwd:
        return JSONResponse({"error": "Password not set"}, status_code=500)
    if password == pwd:
        resp = JSONResponse({"ok": True})
        resp.set_cookie(key="ftv_session", value=hash_password(pwd),
            httponly=True, samesite="lax", max_age=86400*7, secure=True)
        return resp
    return JSONResponse({"error": "Wrong password"}, status_code=401)

@app.post("/api/logout")
async def do_logout():
    resp = JSONResponse({"ok": True})
    resp.delete_cookie("ftv_session")
    return resp

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    if not is_authed(request):
        return RedirectResponse(url="/login", status_code=302)
    return templates.TemplateResponse(name="index.html", request=request,
        context={"root_dir": str(ROOT_DIR), "filebrowser_url": FILEBROWSER_URL})

@app.get("/api/tree")
async def get_tree(request: Request, dir_path: Optional[str] = Query(default=None, alias="path"),
                   show_hidden: bool = Query(default=False)):
    require_api_auth(request)
    target = Path(dir_path) if dir_path else ROOT_DIR
    if dir_path: check_path(target)
    if not target.exists(): raise HTTPException(404, "Not found")
    if not target.is_dir(): raise HTTPException(400, "Not a directory")
    return {"name": target.name, "path": str(target), "is_dir": True,
            "children": get_dir_contents(target, show_hidden)}

@app.get("/api/file")
async def get_file_info(request: Request, file_path: str = Query(..., alias="path")):
    require_api_auth(request)
    target = Path(file_path)
    check_path(target)
    if not target.exists(): raise HTTPException(404, "Not found")
    if target.is_dir(): raise HTTPException(400, "Is a directory")
    sz = target.stat().st_size
    ext = target.suffix.lower()
    ft = "image" if ext in IMAGE_EXTENSIONS else "pdf" if ext == '.pdf' else "text" if ext in TEXT_EXTENSIONS or sz < 1024*1024 else "binary"
    r = {"name": target.name, "path": str(target), "size": sz, "type": ft, "extension": ext}
    if ft == "text" and sz <= MAX_FILE_SIZE:
        try:
            with open(target, 'r', encoding='utf-8', errors='replace') as f: r["content"] = f.read()
        except Exception as e: r["error"] = str(e)
    elif ft == "image" and sz <= MAX_FILE_SIZE:
        try:
            with open(target, 'rb') as f: r["content"] = base64.b64encode(f.read()).decode()
        except Exception as e: r["error"] = str(e)
    elif ft in ("pdf", "binary"):
        r["url"] = f"/api/file/content?path={file_path}"
    return r

@app.get("/api/file/content")
async def file_content(request: Request, file_path: str = Query(..., alias="path")):
    require_api_auth(request)
    target = Path(file_path)
    check_path(target)
    if not target.exists(): raise HTTPException(404, "Not found")
    if target.is_dir(): raise HTTPException(400, "Is a directory")
    mt = {'.jpg':'image/jpeg','.jpeg':'image/jpeg','.png':'image/png','.gif':'image/gif',
          '.svg':'image/svg+xml','.webp':'image/webp','.pdf':'application/pdf'}
    return FileResponse(str(target), media_type=mt.get(target.suffix.lower(), 'application/octet-stream'))

@app.post("/api/file/save")
async def save_file(request: Request, file_path: str = Query(..., alias="path"), content: str = Body(...)):
    require_api_auth(request)
    target = Path(file_path); check_path(target)
    with open(target, 'w', encoding='utf-8') as f: f.write(content)
    return {"status": "ok"}

@app.post("/api/file/create")
async def create_item(request: Request, parent_path: str = Query(..., alias="path"),
                      name: str = Body(...), is_dir: bool = Body(False)):
    require_api_auth(request)
    parent = Path(parent_path); check_path(parent)
    if not parent.exists() or not parent.is_dir(): raise HTTPException(404, "Parent not found")
    new = parent / name
    if new.exists(): raise HTTPException(409, "Exists")
    new.mkdir(parents=True) if is_dir else new.touch()
    return {"status": "ok", "path": str(new)}

@app.post("/api/file/copy")
async def copy_item(request: Request, source_path: str = Query(..., alias="source"),
                    dest_path: str = Query(..., alias="dest")):
    require_api_auth(request)
    s, d = Path(source_path), Path(dest_path)
    check_path(s); check_path(d)
    if not s.exists(): raise HTTPException(404, "Source not found")
    shutil.copytree(s, d) if s.is_dir() else shutil.copy2(s, d)
    return {"status": "ok", "path": str(d)}

@app.post("/api/file/move")
async def move_item(request: Request, source_path: str = Query(..., alias="source"),
                    dest_path: str = Query(..., alias="dest")):
    require_api_auth(request)
    s, d = Path(source_path), Path(dest_path)
    check_path(s); check_path(d)
    if not s.exists(): raise HTTPException(404, "Source not found")
    shutil.move(str(s), str(d))
    return {"status": "ok", "path": str(d)}

@app.delete("/api/file")
async def delete_item(request: Request, file_path: str = Query(..., alias="path")):
    require_api_auth(request)
    target = Path(file_path); check_path(target)
    if not target.exists(): raise HTTPException(404, "Not found")
    shutil.rmtree(target) if target.is_dir() else target.unlink()
    return {"status": "ok"}

@app.post("/api/file/rename")
async def rename_item(request: Request, file_path: str = Query(..., alias="path"), new_name: str = Body(...)):
    require_api_auth(request)
    target = Path(file_path); check_path(target)
    if not target.exists(): raise HTTPException(404, "Not found")
    new_path = target.parent / new_name; check_path(new_path)
    target.rename(new_path)
    return {"status": "ok", "path": str(new_path)}

@app.get("/open")
async def open_file(request: Request, file_path: str = Query(..., alias="path")):
    require_api_auth(request)
    target = Path(file_path); check_path(target)
    if not target.exists(): raise HTTPException(404, "Not found")
    return RedirectResponse(url=f"{FILEBROWSER_URL}/files/{target.relative_to(ROOT_DIR)}")

def main():
    pwd = get_password()
    cert_dir = Path.home() / ".filebrowser"
    cf, kf = cert_dir / "tls.crt", cert_dir / "tls.key"
    use_https = cf.exists() and kf.exists()
    print(f"Root: {ROOT_DIR}")
    print(f"Port: {PORT}")
    print(f"Password: {'SET (' + str(len(pwd)) + ' chars)' if pwd else 'NOT SET'}")
    print(f"Open: {'https' if use_https else 'http'}://localhost:{PORT}")
    if use_https:
        uvicorn.run(app, host="0.0.0.0", port=PORT, ssl_keyfile=str(kf), ssl_certfile=str(cf))
    else:
        uvicorn.run(app, host="0.0.0.0", port=PORT)

if __name__ == "__main__":
    main()
