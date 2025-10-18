from concurrent.futures import ThreadPoolExecutor, as_completed
from app.services.processor import process_pdf, process_video
from app.utils.logger import get_logger

logger = get_logger()

def process_files_in_parallel(files, process_function, **kwargs):
    results = []
    with ThreadPoolExecutor(max_workers=5) as executor:
        future_to_file = {executor.submit(process_function, file, **kwargs): file for file in files}
        for future in as_completed(future_to_file):
            try:
                results.append(future.result())
            except Exception as e:
                logger.error(f"Error processing file: {future_to_file[future]}: {e}")
                results.append({"error": str(e), "file": future_to_file[future]})
    return results
