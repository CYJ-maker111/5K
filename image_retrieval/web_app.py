from __future__ import annotations

import argparse
import shutil
import tempfile
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi import HTTPException
from fastapi.responses import FileResponse, HTMLResponse

from .index import ImageRetrievalIndex, list_images

APP_STATE: dict[str, object] = {}


def create_app(index_dir: Path, image_dir: Path) -> FastAPI:
    app = FastAPI(title="图像检索系统", version="1.0.0")
    if not index_dir.exists():
        raise RuntimeError(f"Index directory does not exist: {index_dir}")
    if not image_dir.exists():
        raise RuntimeError(f"Image directory does not exist: {image_dir}")
    APP_STATE["index"] = ImageRetrievalIndex.load(index_dir)
    APP_STATE["image_dir"] = image_dir
    APP_STATE["sample_images"] = [p.name for p in list_images(image_dir)[:80]]

    @app.get("/", response_class=HTMLResponse)
    async def home() -> str:
        return HTML

    @app.get("/api/samples")
    async def samples() -> dict[str, object]:
        return {"images": APP_STATE["sample_images"]}

    @app.get("/images/{image_name}")
    async def image(image_name: str) -> FileResponse:
        path = Path(APP_STATE["image_dir"]) / image_name
        if not path.exists():
            raise HTTPException(status_code=404, detail="image not found")
        return FileResponse(path)

    @app.post("/api/search")
    async def search(
        request: Request,
        query_name: str = Form(default=""),
        top_k: int = Form(default=12),
        file: Optional[UploadFile] = File(default=None),
    ) -> dict[str, object]:
        index: ImageRetrievalIndex = APP_STATE["index"]  # type: ignore[assignment]
        image_dir = Path(APP_STATE["image_dir"])
        if file and file.filename:
            suffix = Path(file.filename).suffix or ".jpg"
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                shutil.copyfileobj(file.file, tmp)
                query_path = Path(tmp.name)
            query_label = file.filename
            results = index.search_path(query_path, top_k=top_k)
            query_url = ""
            query_path.unlink(missing_ok=True)
        else:
            if not query_name:
                raise HTTPException(status_code=400, detail="请选择数据库图像或上传查询图像")
            query_path = image_dir / query_name
            if not query_path.exists():
                raise HTTPException(status_code=404, detail=f"查询图像不存在: {query_name}")
            query_label = query_name
            results = index.search_path(query_path, top_k=top_k)
            query_url = f"/images/{query_name}"

        return {
            "query": query_label,
            "query_url": query_url,
            "results": [
                {
                    "image": item.image_name,
                    "url": f"/images/{item.image_name}",
                    "score": round(item.score, 4),
                    "bow_score": round(item.bow_score, 4),
                    "spatial_inliers": item.spatial_inliers,
                    "shared_words": item.shared_words,
                }
                for item in results
            ],
        }

    return app


HTML = """
<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>图像检索系统</title>
  <style>
    :root { --bg:#101820; --panel:#f4efe7; --ink:#18242d; --muted:#6d716f; --accent:#d76735; --green:#2d6f5f; }
    body { margin:0; font-family: Georgia, "Noto Serif SC", serif; background: radial-gradient(circle at top left,#27475a,var(--bg) 42%,#0b1117); color:var(--panel); }
    header { padding:42px clamp(20px,6vw,80px) 22px; }
    h1 { margin:0; font-size:clamp(34px,6vw,72px); line-height:.95; letter-spacing:-2px; }
    .sub { max-width:760px; color:#d5cbbc; font-size:18px; line-height:1.7; }
    main { display:grid; grid-template-columns:360px 1fr; gap:24px; padding:0 clamp(20px,6vw,80px) 56px; }
    .card { background:var(--panel); color:var(--ink); border-radius:24px; padding:24px; box-shadow:0 20px 60px rgba(0,0,0,.24); }
    label { display:block; font-weight:700; margin:14px 0 8px; }
    select,input,button { width:100%; box-sizing:border-box; padding:12px 14px; border:1px solid #d6cbbd; border-radius:12px; font-size:15px; }
    button { margin-top:16px; background:var(--accent); color:white; border:none; font-weight:700; cursor:pointer; }
    .query img { width:100%; border-radius:16px; margin-top:16px; }
    .grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(210px,1fr)); gap:18px; }
    .result { overflow:hidden; border-radius:18px; background:#fffaf1; color:var(--ink); border:1px solid #eadfce; }
    .result img { width:100%; height:155px; object-fit:cover; display:block; }
    .meta { padding:12px 14px 16px; font-family:"Trebuchet MS", sans-serif; }
    .name { font-weight:700; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
    .score { color:var(--green); margin-top:6px; font-size:13px; line-height:1.5; }
    .empty { color:#d5cbbc; font-size:18px; padding:34px; border:1px dashed rgba(255,255,255,.35); border-radius:20px; }
    @media (max-width: 900px) { main { grid-template-columns:1fr; } }
  </style>
</head>
<body>
  <header>
    <h1>Object Retrieval<br>with Visual Words</h1>
    <p class="sub">输入一张目标图像，系统使用 OpenCV 局部特征、视觉词袋、TF-IDF 倒排检索和 RANSAC 空间验证，返回数据库中包含相同建筑目标的图像。</p>
  </header>
  <main>
    <section class="card">
      <form id="searchForm">
        <label>从数据库选择查询图像</label>
        <select id="queryName" name="query_name"></select>
        <label>或上传外部查询图像</label>
        <input id="file" name="file" type="file" accept="image/*">
        <label>返回数量</label>
        <input name="top_k" type="number" value="12" min="1" max="40">
        <button type="submit">开始检索</button>
      </form>
      <div class="query" id="queryBox"></div>
    </section>
    <section>
      <div id="results" class="empty">请选择或上传一张图像。</div>
    </section>
  </main>
  <script>
    async function loadSamples() {
      const res = await fetch('/api/samples');
      const data = await res.json();
      const select = document.getElementById('queryName');
      data.images.forEach(name => {
        const option = document.createElement('option');
        option.value = name;
        option.textContent = name;
        select.appendChild(option);
      });
    }
    document.getElementById('searchForm').addEventListener('submit', async (event) => {
      event.preventDefault();
      const fileInput = document.getElementById('file');
      const form = new FormData();
      form.set('query_name', document.getElementById('queryName').value);
      form.set('top_k', event.target.elements.top_k.value);
      if (fileInput.files.length) form.set('file', fileInput.files[0]);
      const res = await fetch('/api/search', { method:'POST', body:form });
      const data = await res.json();
      if (!res.ok) {
        const results = document.getElementById('results');
        results.className = 'empty';
        results.textContent = data.detail || data.error || '检索失败，请检查索引和查询图片。';
        return;
      }
      const queryBox = document.getElementById('queryBox');
      queryBox.innerHTML = `<p><b>查询：</b>${data.query}</p>` + (data.query_url ? `<img src="${data.query_url}">` : '');
      const results = document.getElementById('results');
      results.className = 'grid';
      results.innerHTML = data.results.map(item => `
        <article class="result">
          <img src="${item.url}" loading="lazy">
          <div class="meta">
            <div class="name">${item.image}</div>
            <div class="score">综合 ${item.score} · BoW ${item.bow_score}<br>空间内点 ${item.spatial_inliers} · 共享视觉词 ${item.shared_words}</div>
          </div>
        </article>`).join('');
    });
    loadSamples();
  </script>
</body>
</html>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the image retrieval web UI.")
    parser.add_argument("--index", type=Path, default=Path("outputs/index"))
    parser.add_argument("--images", type=Path, default=Path("images"))
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    import uvicorn

    uvicorn.run(create_app(args.index, args.images), host=args.host, port=args.port)


if __name__ == "__main__":
    main()
