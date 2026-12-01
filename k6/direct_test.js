import http from 'k6/http';
import { check } from 'k6';
import { Counter } from 'k6/metrics';

const errors = new Counter('errors');

export const options = {
    vus: 500,
    duration: '30s',
};

export default function () {
    // Direct to API — bypass Nginx
    const res = http.get('http://localhost:8000/MPry83PUhs', { redirects: 0, timeout: '5s' });
    const passed = check(res, { 'status was 302': (r) => r.status === 302 });
    if (!passed) {
        errors.add(1);
    }
}
