import re
from typing import Dict, List, Any
from app.utils.logger import get_logger
import datetime

logger = get_logger()

def consolidate_video_results(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Consolidates multiple video analysis results into a single, well-structured JSON knowledge base.
    This function processes raw JSON outputs to extract, sort, and structure segments,
    transcripts, and keyframes into a coherent timeline.
    """
    all_transcript_phrases = []
    all_summary_segments = []
    all_keyframes = set()

    # Step 1: Extract all data from the individual result files
    for result_chunk in results:
        if "error" in result_chunk:
            logger.warning(f"Skipping result chunk with error: {result_chunk['error']}")
            continue

        # The actual result is nested
        result_data = result_chunk.get("result", {})
        if not isinstance(result_data, dict):
            continue
            
        contents = result_data.get("contents", [])
        for content_item in contents:
            if not isinstance(content_item, dict):
                continue

            # Extract transcript phrases
            phrases = content_item.get("transcriptPhrases", [])
            for phrase in phrases:
                if isinstance(phrase, dict) and "text" in phrase:
                    all_transcript_phrases.append(phrase)

            # Extract summary segments
            segments = content_item.get("segments", [])
            for segment in segments:
                if isinstance(segment, dict) and "description" in segment:
                    all_summary_segments.append(segment)

            # Extract keyframes from markdown
            markdown = content_item.get("markdown", "")
            if isinstance(markdown, str):
                keyframe_matches = re.findall(r"(keyFrame\.\d+)", markdown)
                all_keyframes.update(keyframe_matches)

    # Step 2: Sort everything by start time
    all_transcript_phrases.sort(key=lambda x: x.get("startTimeMs", 0))
    all_summary_segments.sort(key=lambda x: x.get("startTimeMs", 0))
    sorted_keyframes = sorted(list(all_keyframes), key=lambda x: int(re.search(r'\d+', x).group()))

    # Step 3: Build the structured timeline
    timeline = []
    for summary_segment in all_summary_segments:
        start_ms = summary_segment.get("startTimeMs", 0)
        end_ms = summary_segment.get("endTimeMs", 0)

        # Find all transcript phrases that fall within this summary segment's timeframe
        segment_transcript = [
            phrase for phrase in all_transcript_phrases
            if start_ms <= phrase.get("startTimeMs", 0) < end_ms
        ]

        # Find all keyframes that fall within this summary segment's timeframe
        segment_keyframes = []
        for keyframe in sorted_keyframes:
            keyframe_time_ms_str = re.search(r'\d+', keyframe)
            if keyframe_time_ms_str:
                keyframe_time_ms = int(keyframe_time_ms_str.group())
                if start_ms <= keyframe_time_ms < end_ms:
                    segment_keyframes.append(f"{keyframe}.jpg")

        timeline.append({
            "segment_id": summary_segment.get("segmentId"),
            "start_time_ms": start_ms,
            "end_time_ms": end_ms,
            "duration_seconds": round((end_ms - start_ms) / 1000, 2),
            "summary": summary_segment.get("description", ""),
            "transcript": segment_transcript,
            "keyframes": segment_keyframes
        })

    # Step 4: Create the final consolidated JSON
    total_duration_ms = timeline[-1]["end_time_ms"] if timeline else 0
    
    consolidated_result = {
        "knowledge_base_summary": {
            "title": "Consolidated Video Analysis",
            "total_duration_seconds": round(total_duration_ms / 1000, 2),
            "total_segments": len(timeline),
            "total_keyframes": len(all_keyframes),
            "generated_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat()
        },
        "timeline": timeline
    }

    return consolidated_result
