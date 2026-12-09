import http from 'k6/http';
import { check, sleep } from 'k6';

const TARGET = __ENV.TARGET || 'http://localhost:8000';

export const options = {
  stages: [
    { duration: '15s', target: 20 },
    { duration: '3m', target: 50 },
    { duration: '15s', target: 0 },
  ],
};

export default function () {
  const roll = Math.random();
if (roll < 0.6) {
  http.get(`${TARGET}/messages`);
} else if (roll < 0.7) {
  http.get(`${TARGET}/`);
} else {
  http.get(`${TARGET}/_chaos/error`);
}

  sleep(0.1);
}