from pydantic import BaseModel


class MCPServerOut(BaseModel):
    name: str
    connected: bool
    tools: list[str]
