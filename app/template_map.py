# Mapping of usecase names to template file paths
import os

TEMPLATE_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "app", "analyzer_templates")

USECASE_TEMPLATE_MAP = {
    "work_instructions": os.path.join(TEMPLATE_DIR, "work_instructions_full_document.json"),
    "work_instructions_std": os.path.join(TEMPLATE_DIR, "work_instructions_full_document_standard.json"),
    "engineering_drawing": os.path.join(TEMPLATE_DIR, "engineering_drawing.json"),
    "ferrule_electrical": os.path.join(TEMPLATE_DIR, "ferrule_electrical.json"),
    "resistors": os.path.join(TEMPLATE_DIR, "resistor.json"),
    "video_plasma": os.path.join(TEMPLATE_DIR, "plasma_video.json"),
    # Add more usecase-template mappings here as needed
}
