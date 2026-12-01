import http from 'k6/http';
import { check } from 'k6';
import { Counter } from 'k6/metrics';

const errors = new Counter('errors');

// Target and short code are configurable so the script can run against
// a fresh stack: k6 run -e BASE_URL=... -e CODE=...
const BASE_URL = __ENV.BASE_URL || 'http://localhost';
const CODE = __ENV.CODE || 'Ab3xY9zQ1';

export const options = {
    vus: 500,
    duration: '30s',
    noConnectionReuse: false,  // Enable connection reuse (keepalive)
};

export default function () {
    const res = http.get(`${BASE_URL}/${CODE}`, { redirects: 0, timeout: '5s' });
    const passed = check(res, { 'status was 302': (r) => r.status === 302 });
    if (!passed) {
        errors.add(1);
    }
}
