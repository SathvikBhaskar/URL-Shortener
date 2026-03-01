import json
from aiokafka import AIOKafkaProducer
from typing import Optional
from app.core.config import settings

class KafkaManager:
    def __init__(self):
        self.producer: Optional[AIOKafkaProducer] = None

    async def start(self):
        self.producer = AIOKafkaProducer(
            bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
            value_serializer=lambda v: json.dumps(v).encode('utf-8')
        )
        await self.producer.start()

    async def stop(self):
        if self.producer:
            await self.producer.stop()

    async def publish_click(self, short_code: str, ip: str, ua: str):
        if not self.producer:
            return
        
        event = {
            "short_code": short_code,
            "timestamp": str(datetime.now()),
            "ip_address": ip,
            "user_agent": ua
        }
        
        try:
            # FR-9: Non-blocking publish
            await self.producer.send(settings.KAFKA_TOPIC, event)
        except Exception:
            # Do not block redirection on kafka failure
            pass

from datetime import datetime
kafka_manager = KafkaManager()
