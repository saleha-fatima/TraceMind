from app.tools.log_tools import search_logs
from app.tools.retrieval_tools import search_historical_incidents, search_technical_docs

INVESTIGATION_TOOLS = [search_logs, search_historical_incidents, search_technical_docs]
TOOL_REGISTRY = {tool.name: tool for tool in INVESTIGATION_TOOLS}
