from fastapi import FastAPI, HTTPException, UploadFile, File
from pydantic import BaseModel
from app.services.processor import process_pdf, process_video
from typing import Optional, List
from app.template_map import USECASE_TEMPLATE_MAP
from app.utils.logger import get_logger
import os
from app.utils.video_utils import split_video
from app.utils.file_utils import process_files_in_parallel
from app.utils.video_consolidation import consolidate_video_results
import shutil

app = FastAPI()
logger = get_logger()

class ExtractVideoRequest(BaseModel):
    files: List[str]
    usecase: str

@app.post("/extract_video/")
async def extract_video_data(request: ExtractVideoRequest):
    logger.info(f"Received extract_video request: usecase={request.usecase}, files={request.files}")
    template_path = USECASE_TEMPLATE_MAP.get(request.usecase)
    if not template_path or not os.path.exists(template_path):
        logger.error(f"Template for usecase '{request.usecase}' not found.")
        raise HTTPException(status_code=400, detail=f"Template for usecase '{request.usecase}' not found.")

    processed_files = []
    for file_path in request.files:
        abs_path = os.path.abspath(file_path)
        if not os.path.exists(abs_path):
            logger.error(f"Input file '{file_path}' not found.")
            continue
        
        if not file_path.lower().endswith(".mp4"):
            logger.error(f"Only .mp4 files are supported for video extraction. Skipping {file_path}")
            continue

        # If video is large, split it
        if os.path.getsize(abs_path) > 1 * 1024 * 1024 * 1024: # 1GB
             processed_files.extend(split_video(abs_path))
        else:
            processed_files.append(abs_path)

    if not processed_files:
        raise HTTPException(status_code=400, detail="No valid video files to process.")

    results = process_files_in_parallel(processed_files, process_video, template_path=template_path, usecase=request.usecase)

    # Use the new consolidation function to create a proper knowledge base structure
    #consolidated_result = consolidate_video_results(results)
    
    #return consolidated_result
    return {"results": results}

class ExtractRequest(BaseModel):
    files: List[str]
    usecase: str
    mode: Optional[str] = "page"
    pages: Optional[str] = None

@app.post("/extract/")
async def extract_data(request: ExtractRequest):
    logger.info(f"Received extract request: usecase={request.usecase}, mode={request.mode}, pages={request.pages}, files={request.files}")
    template_path = USECASE_TEMPLATE_MAP.get(request.usecase)
    if not template_path or not os.path.exists(template_path):
        logger.error(f"Template for usecase '{request.usecase}' not found.")
        raise HTTPException(status_code=400, detail=f"Template for usecase '{request.usecase}' not found.")

    valid_files = [f for f in request.files if os.path.exists(f)]
    if not valid_files:
        raise HTTPException(status_code=400, detail="No valid files found.")

    mode = (request.mode or "page").lower()
    max_pages = 150 if mode == "document" else 1

    page_numbers = None
    if request.pages:
        try:
            page_numbers = parse_pages(request.pages)
        except Exception as e:
            raise HTTPException(status_code=400, detail={"error": f"Invalid pages format: {request.pages}", "details": str(e)})

    results = process_files_in_parallel(
        valid_files, 
        process_pdf, 
        template_path=template_path, 
        usecase=request.usecase, 
        max_pages=max_pages, 
        page_numbers=page_numbers
    )
    
    return {"results": results}

def parse_pages(pages_str):
    pages = set()
    for part in pages_str.split(","):
        part = part.strip()
        if "-" in part:
            start, end = part.split("-")
            pages.update(range(int(start), int(end) + 1))
        elif part:
            pages.add(int(part))
    return sorted(pages)