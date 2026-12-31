import asyncio,time,jwt
from langchain.agents import create_agent
from langchain.agents.middleware import HumanInTheLoopMiddleware
from langchain.mcp import MCPAdapter
from fastmcp.client import Client
from fastmcp.client.auth import BearerAuth
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.types import Command
class M(GenericFakeChatModel):
    def bind_tools(self,t,**k): return self
def tok(): return jwt.encode({"sub":"imane","role":"utilisateur","iss":"resolvit-backend","aud":"resolvit-mcp","exp":int(time.time())+300},"x"*40,"HS256")
async def turn(inp,msgs,th):
    async with AsyncSqliteSaver.from_conn_string("c.db") as cp, MCPAdapter(Client("http://127.0.0.1:8001/mcp",auth=BearerAuth(tok()))) as a:
        tools=await a.list_tools()
        ag=create_agent(M(messages=iter(msgs)),tools,checkpointer=cp,middleware=[HumanInTheLoopMiddleware(interrupt_on={"enregistrer_ticket":{"allowed_decisions":["approve","reject"]}})])
        r=await ag.ainvoke(inp,{"configurable":{"thread_id":th}})
        print("INT",r.get("__interrupt__")); print([(m.type,str(m.content)[:90],getattr(m,"status",None)) for m in r["messages"]][-3:])
def call(op): return AIMessage(content="",tool_calls=[{"name":"enregistrer_ticket","args":{"operation":op,"titre":"VPN"},"id":"1"}])
async def main():
    for th,op,d in (("a","creer","approve"),("b","creer","reject"),("c","cloturer","approve")):
        print("==",op,d)
        await turn({"messages":[("user","go")]},[call(op)],th)
        await turn(Command(resume={"decisions":[{"type":d}]}),[AIMessage(content="fin")],th)
    try:
        async with MCPAdapter(Client("http://127.0.0.1:8001/mcp",auth=BearerAuth("faux"))) as a: await a.list_tools()
    except Exception as e: print("BADTOKEN",type(e).__name__,str(e)[:100])
asyncio.run(main())
try:
    async def dead():
        async with MCPAdapter(Client("http://127.0.0.1:8009/mcp")) as a: await a.list_tools()
    asyncio.run(dead())
except Exception as e: print("DOWN",type(e).__name__,str(e)[:100])
