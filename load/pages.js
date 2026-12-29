// Page speed (REQ-16 AC4): users loading the main pages through the load balancer in front of both
// front ends, each loading the next as soon as the last has come in full, as a browser asks for a
// page. proof/load/pages.py plans the pages, runs this with k6 on the proof setup's network and
// judges what it logs: one JSON line for each load.
import http from "k6/http";
import exec from "k6/execution";
import { SharedArray } from "k6/data";

const config = JSON.parse(open("/work/config.json"));
const pages = new SharedArray("pages", () =>
  JSON.parse(open("/work/pages.json")),
);

export const options = {
  scenarios: {
    pages: {
      executor: "constant-vus",
      vus: config.users,
      duration: `${config.seconds}s`,
    },
  },
  summaryTrendStats: ["med", "p(95)", "max"],
};

export default function () {
  // Each page in turn.
  const p = exec.scenario.iterationInTest % pages.length;
  const page = pages[p];
  const headers = { Host: config.web_host, Accept: "text/html" };
  if (page.cookie) headers.Cookie = page.cookie;
  // A redirect, to sign in for one, is not the page.
  const answer = http.get(`${config.web}${page.path}`, {
    headers,
    redirects: 0,
    timeout: "30s",
    tags: { name: page.name },
  });
  console.log(
    JSON.stringify({
      kind: "page",
      p,
      status: answer.status,
      ms: answer.timings.duration,
    }),
  );
}
