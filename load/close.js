// Load at the close (REQ-17 AC7): watchers on one auction's live connection, and bids sent at a
// steady rate in the 60 seconds before its end. proof/load/close.py plans it, runs it with k6 on
// the proof setup's network, and judges what this logs: one JSON line for each bid's answer and one
// for each watcher, with every message it got. Times are this machine's clock, in milliseconds,
// which the containers share with the database. Each watcher is a signed-in bidder's lot page with
// its bid form, so it reads the lot again whenever a message changes the price, bid count or
// status, as that page does (STR-81).
import http from "k6/http";
import ws from "k6/ws";
import exec from "k6/execution";
import { sleep } from "k6";
import { SharedArray } from "k6/data";

const config = JSON.parse(open("/work/config.json"));
const bids = new SharedArray("bids", () => JSON.parse(open("/work/bids.json")));
// Each sender has 300 × the gap between bids, 6 seconds at 50 a second, before its next is due.
const SENDERS = 300;

export const options = {
  scenarios: {
    watchers: {
      executor: "per-vu-iterations",
      exec: "watch",
      vus: config.watchers,
      iterations: 1,
      maxDuration: "20m",
    },
    bids: {
      executor: "per-vu-iterations",
      exec: "bid",
      vus: SENDERS,
      iterations: Math.ceil(bids.length / SENDERS),
      maxDuration: "20m",
    },
  },
  summaryTrendStats: ["med", "p(95)", "max"],
};

function sleepUntil(ms) {
  const left = ms - Date.now();
  if (left > 0) sleep(left / 1000);
}

// A client token as the bid form makes one, unique to this run and bid.
function token(n) {
  return `${config.run}-0000-4000-8000-${n.toString(16).padStart(12, "0")}`;
}

// Milliseconds since 1970 for an ISO time, whatever its fraction of a second.
function msOf(iso) {
  return Date.parse(String(iso).replace(/(\.\d{3})\d+/, "$1"));
}

export function bid() {
  // Each bid number once, taken as the last one's answer frees the sender.
  const n = exec.scenario.iterationInTest;
  if (n >= bids.length) return;
  const planned = bids[n];
  sleepUntil(config.bids_from_ms + n * config.gap_ms);
  const sent = Date.now();
  const answer = http.post(
    `${config.api}/api/auctions/${config.auction_id}/bids`,
    JSON.stringify({
      maximum_cents: planned.maximum_cents,
      client_token: token(n),
    }),
    {
      headers: { ...planned.headers, "Content-Type": "application/json" },
      timeout: "30s",
      tags: { name: "bid" },
    },
  );
  let body = {};
  try {
    body = answer.json() || {};
  } catch {
    body = {};
  }
  console.log(
    JSON.stringify({
      kind: "bid",
      n,
      sent,
      answered: Date.now(),
      ms: answer.timings.duration,
      status: answer.status,
      code: body.code ?? null,
      bid_number: body.bid_number ?? null,
      bid_count: body.bid_count ?? null,
      extended: body.extended ?? null,
    }),
  );
}

export function watch() {
  const w = exec.scenario.iterationInTest;
  const seen = {
    kind: "watcher",
    w,
    connects: 0,
    on: null,
    dropped: false,
    messages: [],
    last: null,
    reads: 0,
  };
  // The page's own session: one of the bidders' accounts.
  const headers = bids[w % bids.length].headers;
  // Spread over the time given, as people open the page one by one.
  sleepUntil(
    config.watch_from_ms + (w * config.watch_spread_ms) / config.watchers,
  );
  const drops = w < config.drops;
  const dropAt = config.drop_at_ms + w * 500;
  let ended = false;
  while (!ended && Date.now() < config.watch_until_ms) {
    ws.connect(config.ws, { headers: { Origin: config.origin } }, (socket) => {
      socket.on("open", () => {
        seen.connects += 1;
        if (seen.on === null) seen.on = Date.now();
        socket.send(JSON.stringify({ lots: [config.lot_number] }));
        if (drops && !seen.dropped) {
          // The connection drops in the rush, as a phone's might.
          socket.setTimeout(
            () => {
              seen.dropped = true;
              socket.close();
            },
            Math.max(0, dropAt - Date.now()),
          );
        }
        socket.setTimeout(
          () => socket.close(),
          Math.max(0, config.watch_until_ms - Date.now()),
        );
      });
      socket.on("message", (data) => {
        const at = Date.now();
        let lot;
        try {
          lot = JSON.parse(data);
        } catch {
          return;
        }
        if (lot.lot_number !== config.lot_number) return;
        const ends = msOf(lot.ends_at);
        const before = seen.last;
        if (
          before !== null &&
          (before[0] !== lot.status ||
            before[1] !== lot.price_cents ||
            before[2] !== lot.bid_count)
        ) {
          // Sent at once, as the page's fetch is, without holding up the next message. Its answer
          // shows in k6's summary under the name "lot read".
          http.asyncRequest(
            "GET",
            `${config.api}/api/lots/${config.lot_number}`,
            null,
            { headers, timeout: "30s", tags: { name: "lot read" } },
          );
          seen.reads += 1;
        }
        seen.messages.push([
          at,
          lot.bid_count,
          lot.price_cents,
          ends,
          lot.status,
        ]);
        seen.last = [lot.status, lot.price_cents, lot.bid_count, ends];
        if (lot.status !== "live" && lot.status !== "scheduled" && !ended) {
          ended = true;
          socket.setTimeout(() => socket.close(), 1000);
        }
      });
    });
    // A dropped page waits, then reconnects and catches up, as the lot page does (REQ-5 AC2).
    if (!ended)
      sleep(
        seen.dropped && seen.connects === 1 ? config.drop_for_ms / 1000 : 1,
      );
  }
  console.log(JSON.stringify(seen));
}
