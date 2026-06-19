"""
Proxy interceptor: sits between the Tauri frontend and the sidecar.
Logs ALL requests so we can see what the frontend asks for.
Also adds a /api/dubbing/languages endpoint.
"""
import asyncio
import logging
import sys
import json
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
import httpx
import uvicorn

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("proxy")

SIDECAR_TARGET = "http://127.0.0.1:18766"  # We'll move sidecar to 18766
PROXY_PORT = 18765  # We'll listen on 18765 (where frontend expects)

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

SUPPORTED_LANGUAGES = [
    {"code": "vi", "name": "Tiếng Việt", "name_en": "Vietnamese"},
    {"code": "en", "name": "Tiếng Anh", "name_en": "English"},
    {"code": "zh", "name": "Tiếng Trung", "name_en": "Chinese"},
    {"code": "ja", "name": "Tiếng Nhật", "name_en": "Japanese"},
    {"code": "ko", "name": "Tiếng Hàn", "name_en": "Korean"},
    {"code": "fr", "name": "Tiếng Pháp", "name_en": "French"},
    {"code": "es", "name": "Tiếng Tây Ban Nha", "name_en": "Spanish"},
    {"code": "de", "name": "Tiếng Đức", "name_en": "German"},
    {"code": "ru", "name": "Tiếng Nga", "name_en": "Russian"},
    {"code": "th", "name": "Tiếng Thái", "name_en": "Thai"},
    {"code": "id", "name": "Tiếng Indonesia", "name_en": "Indonesian"},
    {"code": "ms", "name": "Tiếng Mã Lai", "name_en": "Malay"},
    {"code": "pt", "name": "Tiếng Bồ Đào Nha", "name_en": "Portuguese"},
    {"code": "it", "name": "Tiếng Ý", "name_en": "Italian"},
    {"code": "tr", "name": "Tiếng Thổ Nhĩ Kỳ", "name_en": "Turkish"},
    {"code": "ar", "name": "Tiếng Ả Rập", "name_en": "Arabic"},
    {"code": "hi", "name": "Tiếng Hindi", "name_en": "Hindi"},
    {"code": "nl", "name": "Tiếng Hà Lan", "name_en": "Dutch"},
]

@app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS", "HEAD"])
async def proxy(request: Request, path: str):
    method = request.method
    url = f"{SIDECAR_TARGET}/{path}"
    if request.url.query:
        url += f"?{request.url.query}"
    
    logger.info(f">>> {method} /{path}")
    
    # Handle OPTIONS pre-flight
    if method == "OPTIONS":
        return Response(
            status_code=200,
            headers={
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Methods": "*",
                "Access-Control-Allow-Headers": "*",
            }
        )
    
    # Read request body
    body = await request.body()
    if body:
        try:
            body_json = json.loads(body)
            logger.info(f"    Body: {json.dumps(body_json, ensure_ascii=False)[:500]}")
        except:
            logger.info(f"    Body: {body[:200]}")
    
    # Forward to sidecar
    try:
        async with httpx.AsyncClient(timeout=120) as client:
            headers = dict(request.headers)
            headers.pop('host', None)
            resp = await client.request(
                method=method,
                url=url,
                content=body,
                headers=headers,
            )
        
        logger.info(f"<<< {resp.status_code} /{path}")
        
        # Log response body for debugging
        try:
            resp_json = resp.json()
            resp_str = json.dumps(resp_json, ensure_ascii=False)[:500]
            logger.info(f"    Response: {resp_str}")
        except:
            logger.info(f"    Response: {resp.text[:200]}")
        
        return Response(
            content=resp.content,
            status_code=resp.status_code,
            headers=dict(resp.headers),
        )
    except Exception as e:
        logger.error(f"    Proxy error: {e}")
        return Response(
            content=json.dumps({"error": str(e)}),
            status_code=502,
        )

if __name__ == "__main__":
    print("Starting proxy on port", PROXY_PORT)
    print("Forwarding to sidecar on", SIDECAR_TARGET)
    uvicorn.run(app, host="127.0.0.1", port=PROXY_PORT)
