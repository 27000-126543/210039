from typing import Optional
from uuid import UUID
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
import io
import os
import hashlib
import uuid

from app.db.session import get_db
from app.schemas import SuccessResponse, FileUploadResponse
from app.models import User, FileRecord
from app.core.security import get_current_user
from app.utils.pdb_parser import validate_pdb_file

router = APIRouter(prefix="/files", tags=["文件"])


def get_upload_dir() -> str:
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    upload_dir = os.path.join(base_dir, "uploads")
    os.makedirs(upload_dir, exist_ok=True)
    return upload_dir


@router.post("/upload", response_model=SuccessResponse[FileUploadResponse])
async def upload_file(
    file: UploadFile = File(...),
    file_type: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    content = await file.read()
    
    if file.filename.endswith('.pdb'):
        valid, message = validate_pdb_file(content.decode('utf-8', errors='ignore'))
        if not valid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"PDB文件无效: {message}",
            )
    
    md5_hash = hashlib.md5(content).hexdigest()
    
    upload_dir = get_upload_dir()
    user_dir = os.path.join(upload_dir, str(current_user.id))
    os.makedirs(user_dir, exist_ok=True)
    
    unique_filename = f"{uuid.uuid4()}_{file.filename}"
    file_path = os.path.join(user_dir, unique_filename)
    
    with open(file_path, 'wb') as f:
        f.write(content)
    
    file_record = FileRecord(
        filename=unique_filename,
        original_filename=file.filename,
        file_path=file_path,
        file_type=file_type or ("pdb" if file.filename.endswith('.pdb') else "other"),
        file_size=len(content),
        content_type=file.content_type,
        user_id=current_user.id,
        md5_hash=md5_hash,
    )
    
    db.add(file_record)
    db.commit()
    db.refresh(file_record)
    
    return SuccessResponse(
        data=FileUploadResponse.model_validate(file_record),
        message="文件上传成功"
    )


@router.get("/{file_id}")
async def get_file_info(
    file_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    file_record = db.query(FileRecord).filter(FileRecord.id == file_id).first()
    if not file_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="文件不存在",
        )
    
    if str(file_record.user_id) != str(current_user.id) and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="无权访问此文件",
        )
    
    return SuccessResponse(data=file_record)


@router.get("/{file_id}/download")
async def download_file(
    file_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    file_record = db.query(FileRecord).filter(FileRecord.id == file_id).first()
    if not file_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="文件不存在",
        )
    
    if str(file_record.user_id) != str(current_user.id) and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="无权下载此文件",
        )
    
    if not file_record.file_path or not os.path.exists(file_record.file_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="文件内容不存在",
        )
    
    with open(file_record.file_path, 'rb') as f:
        content = f.read()
    
    return StreamingResponse(
        io.BytesIO(content),
        media_type=file_record.content_type or "application/octet-stream",
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{file_record.original_filename}"
        }
    )


@router.delete("/{file_id}", response_model=SuccessResponse[bool])
async def delete_file(
    file_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    file_record = db.query(FileRecord).filter(FileRecord.id == file_id).first()
    if not file_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="文件不存在",
        )
    
    if str(file_record.user_id) != str(current_user.id) and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="无权删除此文件",
        )
    
    db.delete(file_record)
    db.commit()
    
    return SuccessResponse(data=True, message="文件删除成功")
