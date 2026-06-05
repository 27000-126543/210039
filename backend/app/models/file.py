from sqlalchemy import Column, String, UUID, ForeignKey, Integer, BigInteger
from sqlalchemy.orm import relationship
import uuid

from app.db.base import Base, TimestampMixin


class FileRecord(Base, TimestampMixin):
    __tablename__ = "files"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    filename = Column(String(255), nullable=False)
    original_filename = Column(String(255))
    file_path = Column(String(500))
    file_type = Column(String(50))
    file_size = Column(BigInteger)
    content_type = Column(String(100))
    storage_type = Column(String(20), default="minio")
    
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    task_id = Column(UUID(as_uuid=True), ForeignKey("simulation_tasks.id"), nullable=True)
    
    md5_hash = Column(String(32))
    status = Column(String(20), default="uploaded")
