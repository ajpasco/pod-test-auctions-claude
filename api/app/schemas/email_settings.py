from pydantic import BaseModel, ConfigDict


class EmailSettingsOut(BaseModel):
    """The emails a person can turn off, and whether each is on."""

    outbid: bool
    ending_soon: bool
    lost: bool
    unsold: bool
    payment_received: bool
    order_unpaid: bool


class EmailSettingsIn(EmailSettingsOut):
    """Every choice at once. A kind that is always sent is refused."""

    model_config = ConfigDict(extra="forbid")
