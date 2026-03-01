import http from 'k6/http';
import { check } from 'k6';
import { Counter } from 'k6/metrics';

const errors = new Counter('errors');

export const options = {
    vus: 500,
    duration: '30s',
    noConnectionReuse: false,  // Enable connection reuse (keepalive)
};

export default function () {
    const res = http.get('http://localhost/MPry83PUhs', { redirects: 0, timeout: '5s' });
    const passed = check(res, { 'status was 302': (r) => r.status === 302 });
    if (!passed) {
        errors.add(1);
    }
}
