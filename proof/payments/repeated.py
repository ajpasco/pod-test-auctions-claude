"""Repeated payment event (REQ-17 AC4, REQ-8 AC2, AC3).

Stripe may send one event more than once. The proof sends the same signed
`checkout.session.completed` event three times, one after another, to the webhook through the load
balancer. Expected: it is stored once, the order is paid once with one email to each side, and the
5% fee and the seller's amount add up to the price to the cent, here a half cent rounded up.
"""

from _order import expected, paid_on_the_page, recorded_once, send
from stage import Proof, Stack, proof


async def repeated(proof: Proof, stack: Stack) -> None:
    want = expected("repeated")
    paid = await paid_on_the_page(proof, stack, "Repeated", want["price_cents"])

    async def one_after_another(body: bytes, signature: str) -> list[int | None]:
        return [
            await send(stack, stack.api, body, signature) for _ in range(want["copies"])
        ]

    await recorded_once(proof, stack, paid, want, one_after_another)


if __name__ == "__main__":
    proof("repeated", repeated)
