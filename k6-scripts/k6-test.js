import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate } from 'k6/metrics';

export const options = {
  stages: [
    { duration: '30s', target: 100 },
    { duration: '5m', target: 100 },
    { duration: '15s', target: 0 },
  ],
  thresholds: {
    http_req_duration: ['p(95)<2000'],
    http_req_failed: ['rate<0.05'],
  },
};

const BASE_URL = __ENV.BASE_URL || 'http://localhost:80';
const STAGE = __ENV.STAGE || 'unknown';

const errorRate = new Rate('error_rate');

const validUsers = [
  { name: 'Alice', email: 'alice@test.com', age: 28 },
  { name: 'Bob', email: 'bob@test.com', age: 34 },
  { name: 'Charlie', email: 'charlie@test.com', age: 25 },
];
const loginPayloads = [
  { username: 'testuser', password: 'securepass123' },
  { username: 'adminuser', password: 'adminpass456' },
];

export default function () {
  const rand = Math.random();
  let res;

  if (rand < 0.35) {
    res = http.get(`${BASE_URL}/api/users`);
    check(res, {
      'GET /api/users → 200': (r) => r.status === 200,
      'response has data': (r) => r.json('count') > 0,
    });
  } else if (rand < 0.60) {
    const page = Math.floor(Math.random() * 5) + 1;
    res = http.get(`${BASE_URL}/api/products?page=${page}&limit=20`);
    check(res, { 'GET /api/products → 200': (r) => r.status === 200 });
  } else if (rand < 0.85) {
    const payload = loginPayloads[Math.floor(Math.random() * loginPayloads.length)];
    res = http.post(
      `${BASE_URL}/api/auth/login`,
      JSON.stringify(payload),
      { headers: { 'Content-Type': 'application/json' } }
    );
    check(res, {
      'POST /login → 200': (r) => r.status === 200,
      'has token': (r) => r.json('token') !== undefined,
    });
  } else {
    const user = validUsers[Math.floor(Math.random() * validUsers.length)];
    res = http.post(
      `${BASE_URL}/api/users`,
      JSON.stringify(user),
      { headers: { 'Content-Type': 'application/json' } }
    );
    check(res, { 'POST /api/users → 201': (r) => r.status === 201 });
  }

  errorRate.add(res.status >= 400);
  sleep(Math.random() * 0.1);
}

export function handleSummary(data) {
  const v = data.metrics['http_req_duration'].values;

  const p50 = Math.round(v['med'] || 0);
  const p95 = Math.round(v['p(95)'] || 0);
  const p99 = Math.round((v['p(99)'] || v['max'] * 0.98) || 0);
  const avg = Math.round(v['avg'] || 0);
  const min = Math.round(v['min'] || 0);
  const max = Math.round(v['max'] || 0);

  const reqs = data.metrics['http_reqs'].values;
  const failed = data.metrics['http_req_failed'].values;
  const rps = Math.round((reqs.rate || 0) * 100) / 100;
  const total = reqs.count || 0;
  const errPct = Math.round((failed.rate || 0) * 10000) / 100;

  const summary = {
    stage: STAGE,
    timestamp: new Date().toISOString(),
    p50_latency_ms: p50,
    p95_latency_ms: p95,
    p99_latency_ms: p99,
    rps,
    total_requests: total,
    error_rate_pct: errPct,
    avg_latency_ms: avg,
    min_latency_ms: min,
    max_latency_ms: max,
  };

  console.log('\n============================================================');
  console.log(`  ЭТАП: ${STAGE.toUpperCase()}`);
  console.log('============================================================');
  console.log(`  P50 latency : ${p50} мс`);
  console.log(`  P95 latency : ${p95} мс`);
  console.log(`  P99 latency : ${p99} мс  (max×0.98 если p99 не поддерживается)`);
  console.log(`  RPS         : ${rps}`);
  console.log(`  Ошибки      : ${errPct}%`);
  console.log(`  Всего запр. : ${total}`);
  console.log('============================================================\n');

  return {
    stdout: JSON.stringify(summary, null, 2),
    [`./results/summary_${STAGE}.json`]: JSON.stringify(summary, null, 2),
  };
}
