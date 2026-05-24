from typing import Any, Dict, List, Literal, Optional, Union
from pydantic import BaseModel, Field

class JSONRPCErrorDetail(BaseModel):
    code: int
    message: str
    data: Optional[Any] = None

class JSONRPCRequest(BaseModel):
    jsonrpc: Literal["2.0"] = "2.0"
    id: Union[int, str]
    method: str
    params: Optional[Dict[str, Any]] = None

class JSONRPCResponse(BaseModel):
    jsonrpc: Literal["2.0"] = "2.0"
    id: Union[int, str]
    result: Optional[Any] = None
    error: Optional[JSONRPCErrorDetail] = None

class JSONRPCNotification(BaseModel):
    jsonrpc: Literal["2.0"] = "2.0"
    method: str
    params: Optional[Dict[str, Any]] = None

# MCP-specific model representation
class MCPTool(BaseModel):
    name: str
    description: str
    inputSchema: Dict[str, Any]

class MCPToolListResult(BaseModel):
    tools: List[MCPTool]

class MCPToolCallResponse(BaseModel):
    content: List[Dict[str, Any]]
    isError: Optional[bool] = False
