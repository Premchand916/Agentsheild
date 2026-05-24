import uuid
import asyncio
from fastapi import APIRouter, Request, Response, status, Query
from sse_starlette.sse import EventSourceResponse
import structlog
from typing import Dict, Optional
from agentshield.mcp.protocol import JSONRPCRequest, JSONRPCResponse, JSONRPCErrorDetail

logger = structlog.get_logger()

router = APIRouter(prefix="/mcp")

# In-memory session store: session_id -> asyncio.Queue
sessions: Dict[str, asyncio.Queue] = {}

async def clean_session(session_id: str):
    if session_id in sessions:
        del sessions[session_id]
        logger.info("Session cleaned up", session_id=session_id)

@router.get("/sse")
async def mcp_sse_endpoint(request: Request):
    """
    SSE transport connection endpoint for Model Context Protocol.
    """
    session_id = str(uuid.uuid4())
    queue = asyncio.Queue()
    sessions[session_id] = queue
    logger.info("New MCP SSE connection requested", session_id=session_id)

    async def event_generator():
        # Step 1: Send the endpoint URL to the client.
        # According to the MCP specification, the client must use this path to send messages.
        yield {
            "event": "endpoint",
            "data": f"/mcp/message?session_id={session_id}"
        }

        try:
            while True:
                if await request.is_disconnected():
                    logger.info("Client disconnected from SSE", session_id=session_id)
                    break
                
                try:
                    # Retrieve the next outgoing message for the client
                    message = await asyncio.wait_for(queue.get(), timeout=5.0)
                    yield {
                        "event": "message",
                        "data": message
                    }
                    queue.task_done()
                except asyncio.TimeoutError:
                    continue
        except Exception as e:
            logger.error("Error in SSE event generator", session_id=session_id, error=str(e))
        finally:
            await clean_session(session_id)

    return EventSourceResponse(event_generator())

@router.post("/message")
async def mcp_message_endpoint(
    request: Request,
    session_id: str = Query(...)
):
    """
    HTTP POST endpoint where the client sends JSON-RPC requests.
    """
    if session_id not in sessions:
        logger.warning("Message posted to invalid session", session_id=session_id)
        return Response(status_code=status.HTTP_404_NOT_FOUND, content="Session not found")

    try:
        body = await request.json()
        logger.debug("Received MCP message", session_id=session_id, body=body)
        
        # Parse JSON-RPC request
        rpc_request = JSONRPCRequest.model_validate(body)
        
        # Handle the RPC request
        response_data = await handle_rpc_request(rpc_request)
        
        # Queue the response to be sent back via the SSE channel
        if response_data:
            await sessions[session_id].put(response_data.model_dump_json())
            
        return Response(status_code=status.HTTP_202_ACCEPTED)
        
    except Exception as e:
        logger.error("Error processing MCP message", session_id=session_id, error=str(e))
        return Response(status_code=status.HTTP_400_BAD_REQUEST, content=str(e))

async def handle_rpc_request(request: JSONRPCRequest) -> Optional[JSONRPCResponse]:
    """
    Processes a parsed JSON-RPC request and returns the appropriate JSON-RPC response.
    """
    # Handle initialize handshake
    if request.method == "initialize":
        logger.info("Handling initialize request", request_id=request.id)
        return JSONRPCResponse(
            id=request.id,
            result={
                "protocolVersion": "2024-11-05",
                "capabilities": {
                    "tools": {}
                },
                "serverInfo": {
                    "name": "agentshield",
                    "version": "0.1.0"
                }
            }
        )
    elif request.method == "notifications/initialized":
        logger.info("Client initialized notification received")
        return None
    elif request.method == "tools/list":
        logger.info("Handling tools/list request", request_id=request.id)
        # Empty tools list for Session 0. Tools will be added in subsequent sessions.
        return JSONRPCResponse(
            id=request.id,
            result={
                "tools": []
            }
        )
    else:
        logger.warning("Unhandled RPC method requested", method=request.method, request_id=request.id)
        return JSONRPCResponse(
            id=request.id,
            error=JSONRPCErrorDetail(
                code=-32601,
                message=f"Method not found: {request.method}"
            )
        )
