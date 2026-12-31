from typing import Literal
from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from fastmcp.server.auth.providers.jwt import JWTVerifier
from fastmcp.server.dependencies import get_access_token
S="x"*40
mcp=FastMCP("r",auth=JWTVerifier(public_key=S,algorithm="HS256",issuer="resolvit-backend",audience="resolvit-mcp"))
@mcp.tool(annotations={"readOnlyHint":False})
def enregistrer_ticket(operation:Literal["creer","cloturer"],titre:str="")->dict:
    "ecrit un ticket"
    t=get_access_token(); print("EXEC",operation,t.claims["sub"],t.claims["role"],flush=True)
    if operation=="cloturer": raise ToolError("TICKET_DEJA_CLOTURE: deja clos")
    return {"numero":"INC-1046","demandeur":t.claims["sub"]}
if __name__=="__main__": mcp.run(transport="http",host="127.0.0.1",port=8001)
