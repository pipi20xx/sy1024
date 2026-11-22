"""
外观 / 壁纸管理 API（移植自 Anime-Manager backend/routers/appearance.py）

- 壁纸源管理：在线源（API 随机 / 自定义 URL）/ 本地上传 / 历史壁纸
- 壁纸代理：解决 WebGL CORS 限制，后台预取由 wallpaper_service 负责
- 壁纸按访问设备分电脑端 pc / 移动端 mobile 两套配置，
  配置持久化到 sytmdb 配置文件（configuration_service）的 wallpaper.devices.<device> 字段
"""
import os
import uuid
import asyncio

import httpx
from fastapi import APIRouter, UploadFile, File, HTTPException, Query, Request
from fastapi.responses import Response

from app.logger import logger
from app.wallpaper_service import (
    DEFAULT_WALLPAPER_CONFIG,
    DEVICE_ANY,
    DEVICE_LABELS,
    SUPPORTED_DEVICES,
    WALLPAPER_API_SOURCES,
    WALLPAPER_DIR,
    ALLOWED_EXTENSIONS,
    MAX_FILE_SIZE,
    describe_bad_image_response,
    find_latest_history_for_source,
    get_wallpaper_config,
    is_valid_image,
    list_history,
    list_uploads,
    notify_wallpaper_config_changed,
    read_local_image,
    record_history,
    remove_library_entry,
    resolve_device,
    resolve_wallpaper_target,
    save_wallpaper_config,
)

router = APIRouter(prefix="/api/appearance", tags=["appearance"])


def _clear_profile_reference(field: str, filename: str) -> bool:
    """删除图库文件后，清理所有设备配置里对它的引用。"""
    cleared = False
    for device in SUPPORTED_DEVICES:
        cfg = get_wallpaper_config(device)
        if cfg.get(field) == filename:
            cfg[field] = ""
            save_wallpaper_config(device, cfg)
            cleared = True
    return cleared


@router.get("/wallpaper/sources", summary="获取可用的壁纸 API 源列表")
async def get_wallpaper_sources(device: str = Query("", description="访问设备：pc / mobile，留空返回全部")):
    """获取可用的壁纸 API 源列表（按设备过滤：设备专属源 + 两端通用源）"""
    if device in SUPPORTED_DEVICES:
        sources = [
            source for source in WALLPAPER_API_SOURCES
            if source.get("device") in (device, DEVICE_ANY)
        ]
    else:
        sources = WALLPAPER_API_SOURCES
    return {"sources": sources}


@router.get("/wallpaper/config", summary="获取某设备的壁纸配置")
async def get_wallpaper_config_route(
    request: Request,
    device: str = Query("", description="访问设备：pc / mobile；留空时按 User-Agent 推断"),
):
    """获取某设备的壁纸配置（另一设备不受影响）"""
    target = resolve_device(device, request.headers.get("user-agent", ""))
    return get_wallpaper_config(target)


@router.put("/wallpaper/config", summary="更新某设备的壁纸配置")
async def update_wallpaper_config_route(
    request: Request,
    payload: dict,
    device: str = Query("", description="访问设备：pc / mobile；留空时按 User-Agent 推断"),
):
    """更新某设备的壁纸配置（只写该设备的档案）"""
    target = resolve_device(device, request.headers.get("user-agent", ""))
    current = get_wallpaper_config(target)
    for key in DEFAULT_WALLPAPER_CONFIG:
        if key in payload:
            current[key] = payload[key]
    # 兼容旧字段 cache_ttl → refresh_interval
    if "cache_ttl" in payload and "refresh_interval" not in payload:
        try:
            current["refresh_interval"] = int(payload["cache_ttl"])
        except (TypeError, ValueError):
            pass
    save_wallpaper_config(target, current)
    notify_wallpaper_config_changed(target)
    logger.info(f"壁纸配置已更新（{DEVICE_LABELS.get(target, target)}）: {current}")
    return {"success": True, "config": current}


@router.get("/wallpaper/uploads", summary="列出手动上传的壁纸图片")
async def list_wallpaper_uploads():
    """列出手动上传的壁纸图片（两端共用图库）"""
    return await asyncio.to_thread(list_uploads)


@router.get("/wallpaper/history", summary="列出自动收录的历史壁纸图片")
async def list_wallpaper_history(device: str = Query("", description="访问设备：pc / mobile，留空返回全部")):
    """列出自动收录的历史壁纸图片（按设备过滤，保留通用条目）"""
    wanted = device if device in SUPPORTED_DEVICES else None
    return await asyncio.to_thread(list_history, wanted)


@router.get("/wallpaper/uploads/{filename}", summary="读取本地壁纸图片（上传/历史通用）")
async def get_wallpaper_upload(filename: str):
    """读取本地壁纸图片"""
    result = await asyncio.to_thread(read_local_image, filename)
    if result is None:
        raise HTTPException(status_code=404, detail="图片不存在")
    content, ct = result
    return Response(
        content=content,
        media_type=ct,
        headers={
            "Cache-Control": "no-store",
            "Access-Control-Allow-Origin": "*",
        },
    )


@router.post("/wallpaper/upload", summary="上传壁纸图片")
async def upload_wallpaper(file: UploadFile = File(...)):
    """上传壁纸图片（写入 data/wallpaper，索引由 library 回填为 upload）"""
    await asyncio.to_thread(lambda: os.makedirs(WALLPAPER_DIR, exist_ok=True))

    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"不支持的文件格式: {ext}")

    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="文件大小超过 10MB 限制")

    filename = f"{uuid.uuid4().hex}{ext}"
    filepath = os.path.join(WALLPAPER_DIR, filename)

    def _write_file():
        with open(filepath, "wb") as f:
            f.write(content)
    await asyncio.to_thread(_write_file)

    logger.info(f"壁纸图片已上传: {filename}")
    return {"success": True, "filename": filename}


@router.delete("/wallpaper/uploads/{filename}", summary="删除已上传的壁纸图片")
async def delete_wallpaper_upload(filename: str):
    """删除已上传的壁纸图片"""
    filepath = os.path.join(WALLPAPER_DIR, filename)
    if not await asyncio.to_thread(os.path.exists, filepath):
        raise HTTPException(status_code=404, detail="图片不存在")

    await asyncio.to_thread(remove_library_entry, filename, "upload")

    # 如果有设备正在使用这张图片，清除所有设备配置里的引用
    if _clear_profile_reference("upload_filename", filename):
        notify_wallpaper_config_changed()

    logger.info(f"壁纸图片已删除: {filename}")
    return {"success": True}


@router.delete("/wallpaper/history/{filename}", summary="删除历史壁纸图片")
async def delete_wallpaper_history(filename: str):
    """删除历史壁纸图片"""
    filepath = os.path.join(WALLPAPER_DIR, filename)
    if not await asyncio.to_thread(os.path.exists, filepath):
        raise HTTPException(status_code=404, detail="图片不存在")

    await asyncio.to_thread(remove_library_entry, filename, "auto")

    if _clear_profile_reference("history_filename", filename):
        notify_wallpaper_config_changed()

    logger.info(f"历史壁纸已删除: {filename}")
    return {"success": True}


@router.get("/wallpaper_proxy", summary="代理壁纸图片（解决 WebGL CORS）")
async def proxy_wallpaper(
    request: Request,
    url: str = Query("", description="要代理的壁纸 URL，为空时使用配置中的壁纸源"),
    refresh: bool = Query(False, description="强制刷新（跳过就绪缓存）"),
    device: str = Query("", description="访问设备：pc / mobile；留空时按 User-Agent 推断"),
):
    """
    代理壁纸图片。

    - 本地图（上传/历史）：直接读 data/wallpaper 返回。
    - 在线源：按访问设备取配置，优先返回后台预取好的最新就绪图（秒开），
      只有预取尚未完成或显式传 url 时才实时下载（超时 10s）。
    """
    device = resolve_device(device, request.headers.get("user-agent", ""))
    cfg = get_wallpaper_config(device)
    explicit_url = url.strip()
    target_url = explicit_url if explicit_url else resolve_wallpaper_target(cfg, device)

    # 本地图模式
    if target_url.startswith("local:"):
        filename = target_url[6:]
        result = await asyncio.to_thread(read_local_image, filename)
        if result is None:
            raise HTTPException(status_code=404, detail="壁纸图片不存在")
        content, ct = result
        return Response(
            content=content,
            media_type=ct,
            headers={
                "Cache-Control": "no-store",
                "Access-Control-Allow-Origin": "*",
            },
        )

    if not target_url.startswith(("http://", "https://")):
        raise HTTPException(status_code=400, detail="无效的 URL")

    # 在线源：优先返回该设备后台预取好的就绪图
    if not explicit_url and not refresh:
        ready = await asyncio.to_thread(find_latest_history_for_source, cfg, device)
        if ready:
            result = await asyncio.to_thread(read_local_image, ready.get("filename"))
            if result is not None:
                content, ct = result
                return Response(
                    content=content,
                    media_type=ct,
                    headers={
                        "Cache-Control": "no-store",
                        "Access-Control-Allow-Origin": "*",
                        "X-Wallpaper-Source": "prefetched",
                        "X-Wallpaper-Device": device,
                    },
                )

    # 回退：同步下载（刚启动、预取尚未完成，或显式指定 URL）
    try:
        async with httpx.AsyncClient(timeout=10, follow_redirects=True) as client:
            resp = await client.get(target_url)
            if resp.status_code == 200 and is_valid_image(resp.content):
                content_type = resp.headers.get("content-type", "image/jpeg")
                if not explicit_url:
                    st = cfg.get("source_type", "api")
                    # 本地图缺失时 resolve_wallpaper_target 已回落在在线源
                    if st not in ("api", "url"):
                        st = "api"
                    source_id = cfg.get("api_source_id", "") if st == "api" else ""
                    source_url = target_url if st == "url" else ""
                    await asyncio.to_thread(
                        record_history, resp.content, st, source_id, source_url, content_type, device
                    )
                return Response(
                    content=resp.content,
                    media_type=content_type,
                    headers={
                        "Cache-Control": "no-store",
                        "Access-Control-Allow-Origin": "*",
                        "X-Wallpaper-Device": device,
                    },
                )
            else:
                detail = describe_bad_image_response(resp)
                logger.warning(f"[壁纸] 代理下载失败：{detail}")
                raise HTTPException(status_code=502, detail=f"壁纸源没有返回图片：{detail}")
    except httpx.RequestError as e:
        logger.warning(f"壁纸代理请求失败: {e}")
        raise HTTPException(status_code=502, detail=f"壁纸代理失败: {str(e)}")
