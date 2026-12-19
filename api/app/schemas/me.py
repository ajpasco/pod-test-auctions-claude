from pydantic import BaseModel, ConfigDict


class MeOut(BaseModel):
    """The signed-in account, as its owner sees it."""

    model_config = ConfigDict(from_attributes=True)

    display_name: str
