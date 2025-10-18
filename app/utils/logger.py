import os
import logging
from opencensus.ext.azure.log_exporter import AzureLogHandler
from dotenv import load_dotenv

# Load environment variables from .env if present
load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))

APP_INSIGHTS_CONN_STR = os.getenv("APPLICATIONINSIGHTS_CONNECTION_STRING")
APP_NAME = os.getenv("APP_NAME", "content-understanding-app")

logger = logging.getLogger(APP_NAME)
logger.setLevel(logging.INFO)

if APP_INSIGHTS_CONN_STR:
    handler = AzureLogHandler(connection_string=APP_INSIGHTS_CONN_STR)
    logger.addHandler(handler)
else:
    handler = logging.StreamHandler()
    logger.addHandler(handler)

# Add a formatter for local debugging
formatter = logging.Formatter('[%(asctime)s] %(levelname)s %(name)s: %(message)s')
handler.setFormatter(formatter)

def get_logger():
    return logger
