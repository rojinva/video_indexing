import re
from typing import Set
from app.utils.pdf_utils import split_pdf, cleanup_split_files
from app.utils.cu_utils import create_analyzer, delete_analyzer
from app.utils.logger import get_logger
import json
import os
from concurrent.futures import ThreadPoolExecutor, as_completed

logger = get_logger()


def process_pdf(input_file_path: str, template_path: str = None, usecase: str = None, max_pages: int = 1, page_numbers: list = None):
    logger.info(f"Starting process_pdf: file={input_file_path}, usecase={usecase}, max_pages={max_pages}, page_numbers={page_numbers}")
    client, analyzer, analyzer_id = create_analyzer(template_path, usecase)
    logger.info(f"Created analyzer with Name & ID: {analyzer} & {analyzer_id}")
    results = []
    output_dir = os.path.join(os.path.dirname(input_file_path), "output_json")
    os.makedirs(output_dir, exist_ok=True)

    # Helper to split PDF for a list of pages or by max_pages
    def get_splits():
        from app.utils.pdf_utils import PdfReader, PdfWriter
        import tempfile
        splits = []
        invalid_pages = []
        if page_numbers:
            reader = PdfReader(input_file_path)
            total = len(reader.pages)
            for page_num in page_numbers:
                if 1 <= page_num <= total:
                    writer = PdfWriter()
                    writer.add_page(reader.pages[page_num - 1])
                    fd, out_path = tempfile.mkstemp(suffix=f"_part_{page_num}.pdf")
                    os.close(fd)
                    with open(out_path, "wb") as o:
                        writer.write(o)
                    splits.append(out_path)
                else:
                    invalid_pages.append(page_num)
            if not splits:
                logger.error(f"None of the requested pages exist in the document. Invalid pages: {invalid_pages}")
                raise ValueError(f"None of the requested pages exist in the document. Invalid pages: {invalid_pages}")
            if invalid_pages:
                logger.warning(f"Some requested pages are out of range (1-{total}): {invalid_pages}")
        else:
            splits.extend(split_pdf(input_file_path, max_pages=max_pages))
        logger.info(f"PDF split into {len(splits)} part(s)")
        return splits

    splits = get_splits()

    def process_single_page(split_file):
        try:
            logger.info(f"Processing split file: {split_file}")
            result = client.begin_analyze(analyzer_id, file_location=split_file)
            result_json = client.poll_result(result,timeout_seconds=50000)
            # Save result to output folder
            page_num = os.path.splitext(os.path.basename(split_file))[0].split('_part_')[-1]
            out_path = os.path.join(output_dir, f"page_{page_num}.json")
            with open(out_path, "w", encoding="utf-8") as f:
                json.dump(result_json, f, indent=2)
            logger.info(f"Result saved to {out_path}")
            return result_json
        except Exception as e:
            logger.error(f"[ERROR] Processing {split_file}: {e}")
            return {"error": str(e), "file": split_file}

    try:
        with ThreadPoolExecutor(max_workers=5) as executor:
            future_to_file = {executor.submit(process_single_page, split_file): split_file for split_file in splits}
            for future in as_completed(future_to_file):
                result = future.result()
                results.append(result)
    finally:
        logger.info("[DEBUG] Cleaning up split files and analyzer.")
        cleanup_split_files(splits)
        logger.info("[DEBUG] Deleting analyzer.")
        delete_analyzer(client, analyzer)
    logger.info(f"process_pdf complete for file: {input_file_path}")
    return results

def save_image(client, keyframe_id: str, response, output_dir: str):
    """Save a keyframe image using the client response object."""
    # This function assumes the client has a method to get keyframe image bytes by id
    # You may need to adapt this to your actual client implementation
    try:
        image_bytes = client.get_image_from_analyze_operation(response, keyframe_id)
        if image_bytes:
            image_path = os.path.join(output_dir, f"{keyframe_id}.jpg")
            with open(image_path, "wb") as img_file:
                img_file.write(image_bytes)
            logger.info(f"Saved keyframe image: {image_path}")
        else:
            logger.warning(f"Could not retrieve image for keyframe {keyframe_id}")
    except Exception as e:
        logger.error(f"Failed to save keyframe {keyframe_id}: {e}")

def process_video(input_file_path: str, template_path: str = None, usecase: str = None):
    """
    Process a video file (.mp4) using the analyzer template and extract keyframes.
    """
    logger.info(f"Starting process_video: file={input_file_path}, usecase={usecase}")
    client, analyzer, analyzer_id = create_analyzer(template_path, usecase)
    logger.info(f"Created analyzer with Name & ID: {analyzer} & {analyzer_id}")
    output_dir = os.path.join(os.path.dirname(input_file_path), "output_json_video")
    os.makedirs(output_dir, exist_ok=True)
    try:
        response = client.begin_analyze(analyzer_id, file_location=input_file_path)
        result_json = client.poll_result(response)

        # Print result JSON (for debug/trace)
        print(json.dumps(result_json, indent=2))

        # Save result JSON
        out_path = os.path.join(output_dir, f"{os.path.splitext(os.path.basename(input_file_path))[0]}_video_result.json")
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(result_json, f, indent=2)
        logger.info(f"Video analysis result saved to {out_path}")

        # Save keyframes (optional)
        keyframe_ids = set()
        result_data = result_json.get("result", {})
        contents = result_data.get("contents", [])
        for content in contents:
            markdown_content = content.get("markdown", "")
            if isinstance(markdown_content, str):
                keyframe_ids.update(re.findall(r"(keyFrame\.\d+)\.jpg", markdown_content))

        # Output the results
        print("Unique Keyframe IDs:", keyframe_ids)
        logger.info(f"Unique Keyframe IDs: {keyframe_ids}")


        # Save all keyframe images in parallel for speed
        with ThreadPoolExecutor(max_workers=16) as executor:
            future_to_keyframe = {
                executor.submit(save_image, client, keyframe_id, response, output_dir): keyframe_id
                for keyframe_id in keyframe_ids
            }
            for future in as_completed(future_to_keyframe):
                keyframe_id_for_future = future_to_keyframe[future]
                try:
                    future.result()
                except Exception as e:
                    logger.error(f"Error saving keyframe {keyframe_id_for_future}: {e}")

        logger.info(f"process_video complete for file: {input_file_path}")
        return {"result": result_json, "keyframes": list(keyframe_ids)}
    except Exception as e:
        logger.error(f"Error in process_video: {e}")
        return {"error": str(e)}
    finally:
        logger.info("[DEBUG] Deleting analyzer.")
        delete_analyzer(client, analyzer)