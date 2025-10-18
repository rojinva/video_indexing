import logging
import json
import os
import sys
from pathlib import Path
from dotenv import find_dotenv, load_dotenv
from azure.identity import DefaultAzureCredential, get_bearer_token_provider
import json
import uuid

env_path = find_dotenv()
if not env_path or not os.path.exists(env_path):
    # fallback to app/.env if not found in parent dirs
    env_path = os.path.join(os.path.dirname(__file__), "..", ".env")
    env_path = os.path.abspath(env_path)
print(f"[DEBUG] Loading .env from: {env_path}")
load_dotenv(env_path)
logging.basicConfig(level=logging.INFO)

# For authentication, you can use either token-based auth or subscription key, and only one of them is required
AZURE_AI_ENDPOINT = os.getenv("AZURE_AI_ENDPOINT")

# IMPORTANT: Replace with your actual subscription key or set up in ".env" file if not using token auth
AZURE_AI_API_KEY = os.getenv("AZURE_AI_API_KEY")

AZURE_AI_API_VERSION = os.getenv("AZURE_AI_API_VERSION", "2025-05-01-preview")

# Add the parent directory to the path to use shared modules 
parent_dir = Path(Path.cwd()).parent
sys.path.append(str(parent_dir))
from app.utils.content_understanding_client import AzureContentUnderstandingClient

# credential = DefaultAzureCredential()
# token_provider = get_bearer_token_provider(credential, "https://cognitiveservices.azure.com/.default")

def get_azure_content_understanding_client():
    """
    Creates and returns an instance of AzureContentUnderstandingClient.
    """
    print(f"AZURE_AI_API_VERSION: {AZURE_AI_API_VERSION}")
    print(f"AZURE_AI_API_KEY: {AZURE_AI_API_KEY}")
    print(f"AZURE_AI_ENDPOINT: {AZURE_AI_ENDPOINT}")
    client = AzureContentUnderstandingClient(
        endpoint=AZURE_AI_ENDPOINT,
        api_version=AZURE_AI_API_VERSION,
        # IMPORTANT: Comment out token_provider if using subscription key
        #token_provider=token_provider,
        # IMPORTANT: Uncomment this if using subscription key
        subscription_key=AZURE_AI_API_KEY,
        x_ms_useragent="azure-ai-content-understanding-python/analyzer_management", # This header is used for sample usage telemetry, please comment out this line if you want to opt out.
    )
    print("[DEBUG] AzureContentUnderstandingClient created successfully.")
    return client




def create_analyzer(template_path, usecase=None):
    print("Creating analyzer...")
    try:
        cu_client = get_azure_content_understanding_client()
    except Exception as e:
        print(f"[ERROR] Failed to create AzureContentUnderstandingClient: {e}")
        raise
    CUSTOM_ANALYZER_ID = f"field-extraction-{usecase}-" + str(uuid.uuid4())
    # Normalize template_path to use forward slashes
    template_path = template_path.replace("\\", "/")
    print("Template path:", template_path)
    try:
        analyzer = cu_client.begin_create_analyzer(
            CUSTOM_ANALYZER_ID,
            analyzer_template_path=template_path
        )
    except Exception as e:
        print(f"[ERROR] Failed to begin_create_analyzer: {e}")
        raise
    try:
        result = cu_client.poll_result(analyzer)
        print(json.dumps(result, indent=2))
    except Exception as e:
        print(f"[ERROR] Failed to poll_result: {e}")
        if hasattr(e, 'response') and hasattr(e.response, 'text'):
            print(f"[ERROR] Response text: {e.response.text}")
        raise
    return cu_client, analyzer, CUSTOM_ANALYZER_ID

def delete_analyzer(client, analyzer):
    """
    Deletes the specified analyzer.
    """
    try:
        print(f"Deleting analyzer: {analyzer}")
        client.delete_analyzer(analyzer)
        print(f"Analyzer {analyzer} deleted successfully.")
    except Exception as e:
        print(f"[ERROR] Failed to delete analyzer {analyzer}: {e}")
        raise