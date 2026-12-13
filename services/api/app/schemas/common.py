from pydantic import BaseModel


class Health(BaseModel):
    status: str
    checks: dict[str, str] | None = None
