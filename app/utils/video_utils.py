from moviepy import VideoFileClip
import os
from app.utils.logger import get_logger
import multiprocessing

logger = get_logger()

def split_segment(args):
    input_file_path, start, end, segment_path = args
    try:
        with VideoFileClip(input_file_path) as clip:
            sub_clip = clip.subclipped(start, end)
            sub_clip.write_videofile(segment_path, codec="libx264")
        return segment_path
    except Exception as e:
        logger.error(f"Error splitting segment {start}-{end}: {e}")
        return None

def split_video(input_file_path, max_duration=3600, max_size=1 * 1024 * 1024 * 1024):
    """Split video into smaller segments based on duration and size using multiprocessing."""
    try:
        with VideoFileClip(input_file_path) as clip:
            duration = int(clip.duration)
        
        splits = []
        tasks = []

        if duration > max_duration or os.path.getsize(input_file_path) > max_size:
            segment_duration = int(min(max_duration, duration // (duration // max_duration + 1)))
            for start in range(0, duration, segment_duration):
                end = min(start + segment_duration, duration)
                segment_path = f"{os.path.splitext(input_file_path)[0]}_part_{int(start)}_{int(end)}.mp4"
                tasks.append((input_file_path, start, end, segment_path))
            
            with multiprocessing.Pool(processes=min(4, len(tasks))) as pool:
                results = pool.map(split_segment, tasks)
            splits = [r for r in results if r]
        else:
            splits.append(input_file_path)
        
        return splits
    except Exception as e:
        logger.error(f"Error in split_video: {e}")
        raise
