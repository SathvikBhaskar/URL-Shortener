from sqlalchemy import Column, BigInteger, Integer, String, Text, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func

Base = declarative_base()

class URL(Base):
    __tablename__ = "urls"

    id = Column(BigInteger, primary_key=True)
    short_code = Column(String(10), unique=True, nullable=False, index=True)
    original_url = Column(Text, nullable=False)
    click_count = Column(BigInteger, default=0, nullable=False)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)

class ConsumerOffset(Base):
    __tablename__ = "consumer_offsets"

    topic = Column(String(50), primary_key=True)
    partition = Column(Integer, primary_key=True)
    last_offset = Column(BigInteger, nullable=False)
