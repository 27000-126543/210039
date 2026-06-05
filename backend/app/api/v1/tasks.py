from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks, Query
from sqlalchemy.orm import Session
import logging

from app.db.session import get_db

logger = logging.getLogger(__name__)
from app.schemas import (
    TaskCreate,
    TaskUpdate,
    TaskResponse,
    TaskDetailResponse,
    SuccessResponse,
    PaginatedResponse,
    ComputationLogResponse,
    AdjustmentLogResponse,
    EnergyProfileResponse,
    FileUploadResponse,
)
from app.api.deps import get_task_service
from app.services import TaskService
from app.core.security import get_current_user
from app.models import User, TaskStatus
from app.core.exceptions import TaskNotFoundException

router = APIRouter(prefix="/tasks", tags=["任务"])


@router.get("/export/data")
async def export_tasks_data(
    enzyme_ec: Optional[str] = Query(None, description="酶EC编号，如3.4.21.1"),
    reaction_type: Optional[str] = Query(None, description="反应类型"),
    start_date: Optional[str] = Query(None, description="开始日期，格式YYYY-MM-DD"),
    end_date: Optional[str] = Query(None, description="结束日期，格式YYYY-MM-DD"),
    export_format: str = Query("json", description="导出格式: json或csv"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    from app.models import SimulationTask, EnergyProfile, ComputationLog
    from datetime import datetime
    from fastapi.responses import JSONResponse, StreamingResponse
    from sqlalchemy import or_
    import io
    import csv
    
    logger.info(f"导出数据请求: user={current_user.id}, role={current_user.role}, format={export_format}")
    
    query = db.query(SimulationTask).filter(SimulationTask.status == TaskStatus.COMPLETED)
    
    if enzyme_ec:
        query = query.filter(SimulationTask.enzyme_ec.ilike(f"%{enzyme_ec}%"))
    
    if reaction_type:
        query = query.filter(SimulationTask.reaction_type == reaction_type)
    
    if start_date:
        try:
            start_dt = datetime.strptime(start_date, "%Y-%m-%d")
            query = query.filter(SimulationTask.created_at >= start_dt)
        except ValueError:
            raise HTTPException(status_code=400, detail="开始日期格式错误，请使用YYYY-MM-DD")
    
    if end_date:
        try:
            end_dt = datetime.strptime(end_date, "%Y-%m-%d")
            end_dt = end_dt.replace(hour=23, minute=59, second=59)
            query = query.filter(SimulationTask.created_at <= end_dt)
        except ValueError:
            raise HTTPException(status_code=400, detail="结束日期格式错误，请使用YYYY-MM-DD")
    
    if current_user.role != "admin":
        filters = [SimulationTask.user_id == current_user.id]
        if current_user.group_id is not None:
            filters.append(SimulationTask.group_id == current_user.group_id)
        query = query.filter(or_(*filters))
    
    tasks = query.all()
    logger.info(f"找到 {len(tasks)} 个任务用于导出")
    
    export_data = []
    for task in tasks:
        energy_profile = db.query(EnergyProfile).filter(EnergyProfile.task_id == task.id).order_by(EnergyProfile.reaction_coordinate_value).all()
        computation_logs = db.query(ComputationLog).filter(ComputationLog.task_id == task.id).order_by(ComputationLog.created_at).all()
        
        task_data = {
            "task_id": str(task.id),
            "task_name": task.name,
            "enzyme_name": task.enzyme_name,
            "enzyme_ec": task.enzyme_ec,
            "reaction_type": task.reaction_type,
            "qm_method": task.qm_method,
            "basis_set": task.basis_set,
            "reaction_barrier": task.reaction_barrier,
            "reaction_energy": task.reaction_energy,
            "computation_time": task.computation_time,
            "active_site_residues": task.active_site_residues,
            "created_at": task.created_at.isoformat() if task.created_at else None,
            "completed_at": task.updated_at.isoformat() if task.updated_at else None,
            "energy_profile": [
                {
                    "step": idx,
                    "reaction_coordinate": ep.reaction_coordinate_value,
                    "energy": ep.energy,
                    "gradient_norm": ep.gradient,
                    "boundary_error": 0.0,
                    "scf_converged": True,
                }
                for idx, ep in enumerate(energy_profile)
            ],
            "computation_logs": [
                {
                    "step": cl.step,
                    "energy_gradient": cl.energy_gradient or 0.0,
                    "boundary_error": cl.boundary_error or 0.0,
                    "scf_converged": cl.scf_converged,
                    "scf_iterations": cl.scf_iterations,
                    "current_energy": cl.current_energy,
                    "created_at": cl.created_at.isoformat() if cl.created_at else None,
                }
                for cl in computation_logs
            ],
        }
        export_data.append(task_data)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"qmmm_export_{timestamp}"
    
    if export_format.lower() == "csv":
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow([
            "Task ID", "Task Name", "Enzyme Name", "EC Number", "Reaction Type",
            "QM Method", "Basis Set", "Reaction Barrier (kcal/mol)",
            "Reaction Energy (kcal/mol)", "Computation Time (h)",
            "Active Site Residues", "Created At", "Completed At"
        ])
        for data in export_data:
            writer.writerow([
                data["task_id"],
                data["task_name"],
                data["enzyme_name"],
                data["enzyme_ec"],
                data["reaction_type"],
                data["qm_method"],
                data["basis_set"],
                data["reaction_barrier"],
                data["reaction_energy"],
                data["computation_time"],
                ";".join(data["active_site_residues"] or []),
                data["created_at"],
                data["completed_at"],
            ])
        output.seek(0)
        return StreamingResponse(
            iter([output.getvalue()]),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f"attachment; filename={filename}.csv"}
        )
    else:
        return JSONResponse(
            content=export_data,
            media_type="application/json; charset=utf-8",
            headers={"Content-Disposition": f"attachment; filename={filename}.json"}
        )


@router.get("", response_model=SuccessResponse[PaginatedResponse[TaskResponse]])
async def get_tasks(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    task_service: TaskService = Depends(get_task_service),
):
    skip = (page - 1) * page_size
    tasks, total = task_service.get_tasks(
        user=current_user,
        skip=skip,
        limit=page_size,
        status=status,
    )
    
    return SuccessResponse(
        data=PaginatedResponse(
            items=tasks,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=(total + page_size - 1) // page_size,
        )
    )


@router.post("", response_model=SuccessResponse[TaskResponse])
async def create_task(
    task_data: TaskCreate,
    current_user: User = Depends(get_current_user),
    task_service: TaskService = Depends(get_task_service),
):
    task = task_service.create_task(task_data, current_user)
    return SuccessResponse(data=task, message="任务创建成功")


@router.get("/{task_id}", response_model=SuccessResponse[TaskDetailResponse])
async def get_task(
    task_id: UUID,
    current_user: User = Depends(get_current_user),
    task_service: TaskService = Depends(get_task_service),
):
    task = task_service.get_task(task_id)
    if not task:
        raise TaskNotFoundException(str(task_id))
    
    task_detail = TaskDetailResponse.model_validate(task)
    task_detail.username = task.owner.username if task.owner else None
    task_detail.group_name = task.group.name if task.group else None
    
    return SuccessResponse(data=task_detail)


@router.put("/{task_id}", response_model=SuccessResponse[TaskResponse])
async def update_task(
    task_id: UUID,
    task_data: TaskUpdate,
    current_user: User = Depends(get_current_user),
    task_service: TaskService = Depends(get_task_service),
):
    task = task_service.update_task(task_id, task_data)
    return SuccessResponse(data=task, message="任务更新成功")


@router.delete("/{task_id}", response_model=SuccessResponse[bool])
async def delete_task(
    task_id: UUID,
    current_user: User = Depends(get_current_user),
    task_service: TaskService = Depends(get_task_service),
):
    result = task_service.delete_task(task_id)
    return SuccessResponse(data=result, message="任务删除成功")


@router.post("/{task_id}/submit", response_model=SuccessResponse[TaskResponse])
async def submit_task(
    task_id: UUID,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    task_service: TaskService = Depends(get_task_service),
    db: Session = Depends(get_db),
):
    from app.models import FileRecord
    import os
    
    task = task_service.get_task(task_id)
    if not task:
        raise TaskNotFoundException(str(task_id))
    
    pdb_content = ""
    
    if task.pdb_file_id:
        file_record = db.query(FileRecord).filter(FileRecord.id == task.pdb_file_id).first()
        if file_record and file_record.file_path and os.path.exists(file_record.file_path):
            try:
                with open(file_record.file_path, 'r', encoding='utf-8') as f:
                    pdb_content = f.read()
                logger.info(f"使用用户上传的PDB文件: {file_record.original_filename}")
            except Exception as e:
                logger.warning(f"读取用户上传的PDB文件失败: {e}")
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"读取PDB文件失败: {e}"
                )
    
    if not pdb_content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="请先上传有效的PDB文件"
        )
    
    task = await task_service.submit_task(task_id, pdb_content)
    
    async def run_full_simulation():
        try:
            await task_service.detect_active_site(task_id, pdb_content)
            await task_service.validate_parameters(task_id)
            await task_service.run_qmmm_calculation(task_id)
            await task_service.run_reaction_scan(task_id)
            await task_service.generate_mutation_recommendations(task_id)
        except Exception as e:
            logger.error(f"模拟任务执行失败: {e}", exc_info=True)
            task = task_service.get_task(task_id)
            if task:
                task.status = TaskStatus.ERROR
                task.error_message = str(e)
                db.commit()
    
    background_tasks.add_task(run_full_simulation)
    
    return SuccessResponse(data=task, message="任务已提交，开始计算")


@router.get("/{task_id}/logs", response_model=SuccessResponse[List[ComputationLogResponse]])
async def get_task_logs(
    task_id: UUID,
    limit: int = Query(100, ge=1, le=500),
    current_user: User = Depends(get_current_user),
    task_service: TaskService = Depends(get_task_service),
):
    logs = task_service.get_task_computation_logs(task_id, limit=limit)
    data = [ComputationLogResponse.from_orm(log).model_dump() for log in logs]
    return SuccessResponse(data=data)


@router.get("/{task_id}/adjustments", response_model=SuccessResponse[List[AdjustmentLogResponse]])
async def get_task_adjustments(
    task_id: UUID,
    current_user: User = Depends(get_current_user),
    task_service: TaskService = Depends(get_task_service),
):
    logs = task_service.get_task_adjustment_logs(task_id)
    return SuccessResponse(data=logs)


@router.get("/{task_id}/energy-profile", response_model=SuccessResponse[List[EnergyProfileResponse]])
async def get_energy_profile(
    task_id: UUID,
    current_user: User = Depends(get_current_user),
    task_service: TaskService = Depends(get_task_service),
):
    profiles = task_service.get_task_energy_profile(task_id)
    data = [EnergyProfileResponse.from_orm(p).model_dump() for p in profiles]
    return SuccessResponse(data=data)


@router.get("/{task_id}/mutations", response_model=SuccessResponse[List])
async def get_mutation_recommendations(
    task_id: UUID,
    current_user: User = Depends(get_current_user),
    task_service: TaskService = Depends(get_task_service),
):
    recommendations = task_service.get_mutation_recommendations(task_id)
    return SuccessResponse(data=recommendations)


@router.post("/{task_id}/generate-mutations", response_model=SuccessResponse[List])
async def generate_mutations(
    task_id: UUID,
    current_user: User = Depends(get_current_user),
    task_service: TaskService = Depends(get_task_service),
):
    recommendations = await task_service.generate_mutation_recommendations(task_id)
    return SuccessResponse(data=recommendations, message="突变推荐已生成")
