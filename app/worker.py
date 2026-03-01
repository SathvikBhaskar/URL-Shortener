import asyncio
import json
import logging
from collections import defaultdict
from aiokafka import AIOKafkaConsumer, TopicPartition
from sqlalchemy import select, update
from app.db import SyncSessionLocal
from app.models import URL, ConsumerOffset
from app.config import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("analytics_worker")

async def run_worker():
    consumer = AIOKafkaConsumer(
        settings.KAFKA_TOPIC_ANALYTICS,
        bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
        group_id="analytics_group",
        enable_auto_commit=False,
        auto_offset_reset="earliest"
    )

    await consumer.start()
    logger.info("Worker started, waiting for messages...")

    try:
        while True:
            # Batch messages: 1000 records or 1 second timeout
            records = await consumer.getmany(timeout_ms=1000, max_records=1000)

            if not records:
                continue

            for tp, messages in records.items():
                if not messages:
                    continue

                # Aggregate counts per short_code for this partition
                aggregate = defaultdict(int)
                for msg in messages:
                    try:
                        data = json.loads(msg.value.decode("utf-8"))
                        short_code = data.get("short_code")
                        if short_code:
                            aggregate[short_code] += 1
                    except Exception as e:
                        logger.error(f"Error parsing message: {e}")

                highest_offset = messages[-1].offset
                
                # DB Transaction for this partition batch
                db = SyncSessionLocal()
                try:
                    # 1. Ensure the row exists first (Atomic UPSERT-style)
                    from sqlalchemy.dialects.postgresql import insert as pg_insert
                    
                    stmt = pg_insert(ConsumerOffset).values(
                        topic=tp.topic,
                        partition=tp.partition,
                        last_offset=-1
                    ).on_conflict_do_nothing()
                    
                    db.execute(stmt)
                    
                    # Lock the row for this partition
                    offset_row = db.execute(
                        select(ConsumerOffset).where(
                            ConsumerOffset.topic == tp.topic,
                            ConsumerOffset.partition == tp.partition
                        ).with_for_update()
                    ).scalar_one()

                    # 2. Check Idempotency
                    if highest_offset <= offset_row.last_offset:
                        logger.info(f"Skipping redundant offset {highest_offset} for partition {tp.partition}")
                        continue

                    # 3. Apply aggregated updates
                    for short_code, count in aggregate.items():
                        db.execute(
                            update(URL).where(URL.short_code == short_code)
                            .values(click_count=URL.click_count + count)
                        )

                    # 4. Update offset row
                    offset_row.last_offset = highest_offset
                    
                    db.commit()
                    
                    # 5. Manual Kafka Commit
                    await consumer.commit({tp: highest_offset + 1})
                    logger.info(f"Processed {len(messages)} messages for partition {tp.partition}, new offset: {highest_offset}")

                except Exception as e:
                    db.rollback()
                    logger.error(f"Failed to process batch for partition {tp.partition}: {e}")
                finally:
                    db.close()

    finally:
        await consumer.stop()

if __name__ == "__main__":
    asyncio.run(run_worker())
