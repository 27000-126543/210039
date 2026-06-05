from fastapi import HTTPException, status


class QMMMException(HTTPException):
    def __init__(self, detail: str, status_code: int = 400):
        super().__init__(status_code=status_code, detail=detail)


class TaskNotFoundException(QMMMException):
    def __init__(self, task_id: str):
        super().__init__(
            detail=f"任务 {task_id} 不存在",
            status_code=status.HTTP_404_NOT_FOUND,
        )


class TaskStatusException(QMMMException):
    def __init__(self, task_id: str, current_status: str, expected_status: str):
        super().__init__(
            detail=f"任务 {task_id} 当前状态 {current_status} 不允许此操作，期望状态: {expected_status}",
            status_code=status.HTTP_400_BAD_REQUEST,
        )


class FileNotFoundException(QMMMException):
    def __init__(self, file_id: str):
        super().__init__(
            detail=f"文件 {file_id} 不存在",
            status_code=status.HTTP_404_NOT_FOUND,
        )


class InvalidPDBFileException(QMMMException):
    def __init__(self, message: str = "无效的PDB文件格式"):
        super().__init__(
            detail=message,
            status_code=status.HTTP_400_BAD_REQUEST,
        )


class GroupSuspendedException(QMMMException):
    def __init__(self, group_id: str):
        super().__init__(
            detail=f"课题组 {group_id} 已被暂停，无法提交新任务",
            status_code=status.HTTP_403_FORBIDDEN,
        )


class PermissionDeniedException(QMMMException):
    def __init__(self, message: str = "权限不足"):
        super().__init__(
            detail=message,
            status_code=status.HTTP_403_FORBIDDEN,
        )


class ComputationException(QMMMException):
    def __init__(self, message: str, detail: dict = None):
        super().__init__(
            detail=message,
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
        self.error_detail = detail
