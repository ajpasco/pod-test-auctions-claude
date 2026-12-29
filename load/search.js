// Search at scale (REQ-17 AC8): users searching the catalog through the load balancer, each sending
// the next search as soon as the last is answered. proof/load/search.py seeds the catalog, plans
// the searches, runs this with k6 on the proof setup's network and judges what it logs: one JSON
// line for each answer.
import http from "k6/http";
import exec from "k6/execution";
import { SharedArray } from "k6/data";

const config = JSON.parse(open("/work/config.json"));
const queries = new SharedArray("queries", () =>
  JSON.parse(open("/work/queries.json")),
);

export const options = {
  scenarios: {
    search: {
      executor: "constant-vus",
      vus: config.users,
      duration: `${config.seconds}s`,
    },
  },
  summaryTrendStats: ["med", "p(95)", "max"],
};

export default function () {
  // Each kind of search in turn.
  const q = exec.scenario.iterationInTest % queries.length;
  const asked = queries[q];
  const answer = http.get(`${config.api}${asked.path}`, {
    headers: { Origin: config.origin },
    timeout: "30s",
    tags: { name: "search" },
  });
  let total = null;
  let hasLot = null;
  try {
    const found = answer.json();
    total = found.total;
    if (asked.lot !== null)
      hasLot = found.lots.some((lot) => lot.lot_number === asked.lot);
  } catch {
    // Judged by its status.
  }
  console.log(
    JSON.stringify({
      kind: "search",
      q,
      status: answer.status,
      ms: answer.timings.duration,
      total,
      has_lot: hasLot,
    }),
  );
}
