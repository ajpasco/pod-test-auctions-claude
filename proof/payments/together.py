"""Three copies of a payment event at the same moment (REQ-17 AC4, REQ-8 AC2, AC3).

The same signed event is sent three times at once: to each API copy past the load balancer and
through it, so two servers store it at the same time. Expected: it is stored once, the order is
paid once with one email to each side, and the fee and the seller's amount add up to the price.
"""

import asyncio

from _order import expected, paid_on_the_page, recorded_once, send
from stage import Proof, Stack, proof


async def together(proof: Proof, stack: Stack) -> None:
    want = expected("together")
    paid = await paid_on_the_page(proof, stack, "Together", want["price_cents"])
    addresses = [*stack.api_copies, stack.api][: want["copies"]]

    async def at_once(body: bytes, signature: str) -> list[int | None]:
        return list(
            await asyncio.gather(
                *(send(stack, address, body, signature) for address in addresses)
            )
        )

    await recorded_once(proof, stack, paid, want, at_once)


if __name__ == "__main__":
    proof("together", together)
