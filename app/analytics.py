import json
import time
import asyncio
from aiokafka import AIOKafkaProducer
from app.config import settings


class AnalyticsProducer:
    """Batched analytics producer.
    
    Events are pushed to an in-memory asyncio.Queue instantly (non-blocking).
    A background drain loop flushes the queue to Kafka every 100ms in batches.
    This decouples the redirect hot path from Kafka broker latency entirely.
    """

    def __init__(self):
        self.producer = None
        self._queue = asyncio.Queue(maxsize=10000)
        self._drain_task = None

    async def start(self):
        self.producer = AIOKafkaProducer(
            bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
            acks=1,
            retry_backoff_ms=500,
            request_timeout_ms=2000,
            linger_ms=50,       # Kafka-level batching: wait up to 50ms to accumulate
        )
        await self.producer.start()
        self._drain_task = asyncio.create_task(self._drain_loop())

    async def stop(self):
        if self._drain_task:
            self._drain_task.cancel()
            try:
                await self._drain_task
            except asyncio.CancelledError:
                pass
        # Flush remaining events
        await self._flush()
        if self.producer:
            await self.producer.stop()

    async def log_click(self, short_code: str, original_url: str):
        """Non-blocking enqueue. If queue is full, drop silently (analytics are best-effort)."""
        event = {
            "short_code": short_code,
            "original_url": original_url,
            "timestamp": int(time.time()),
        }
        try:
            self._queue.put_nowait(event)
        except asyncio.QueueFull:
            pass  # Drop under extreme pressure — analytics are best-effort

    async def _drain_loop(self):
        """Drain queue to Kafka every 100ms."""
        while True:
            await asyncio.sleep(0.1)
            await self._flush()

    async def _flush(self):
        """Flush all queued events to Kafka as a batch."""
        if not self.producer or self._queue.empty():
            return

        batch = []
        while not self._queue.empty() and len(batch) < 1000:
            try:
                batch.append(self._queue.get_nowait())
            except asyncio.QueueEmpty:
                break

        for event in batch:
            try:
                # send() is non-blocking — it queues internally in aiokafka
                await self.producer.send(
                    settings.KAFKA_TOPIC_ANALYTICS,
                    json.dumps(event).encode("utf-8"),
                )
            except Exception:
                pass  # Best-effort analytics


analytics_producer = AnalyticsProducer()
