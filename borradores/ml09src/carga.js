// Carga con k6: 50 requests por segundo durante un minuto contra el presupuesto de 200 ms.
import http from 'k6/http';
import { check } from 'k6';
import { Counter } from 'k6/metrics';

const API = __ENV.API || 'http://127.0.0.1:8000';
const degradadas = new Counter('feed_degradadas');

export const options = {
  scenarios: {
    feed: { executor: 'constant-arrival-rate', rate: 50, timeUnit: '1s', duration: '60s', preAllocatedVUs: 50, maxVUs: 200 },
  },
  thresholds: {
    'http_req_duration': ['p(99)<200'],
    'checks': ['rate>0.999'],
  },
  summaryTrendStats: ['avg', 'p(50)', 'p(95)', 'p(99)', 'max'],
};

export default function () {
  // Pocas personas concentran casi todo el tráfico.
  const user = 1 + Math.floor(Math.pow(Math.random(), 3) * 610);
  const res = http.get(`${API}/v1/feed?user_id=${user}`, { tags: { name: 'feed' } });
  check(res, { 'responde 200': (r) => r.status === 200 });
  if (res.status === 200 && res.json('degradadas').length > 0) degradadas.add(1);
}
