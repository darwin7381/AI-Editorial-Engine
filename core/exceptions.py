"""
自定義異常類別
"""


class BaseEditorialException(Exception):
    """基礎編輯引擎異常"""
    def __init__(self, message: str, error_code: str = None):
        self.message = message
        self.error_code = error_code
        super().__init__(self.message)


class ConfigurationError(BaseEditorialException):
    """配置錯誤"""
    pass


class BaserowError(BaseEditorialException):
    """Baserow 整合錯誤"""
    pass


class WorkflowError(BaseEditorialException):
    """工作流程錯誤"""
    pass


class AgentError(BaseEditorialException):
    """AI 代理錯誤"""
    pass


class ContentFilterError(WorkflowError):
    """內容篩選錯誤"""
    pass


class ContentGenerationError(WorkflowError):
    """內容生成錯誤"""
    pass


class QualityControlError(WorkflowError):
    """品質控制錯誤"""
    pass


class PublishingError(BaseEditorialException):
    """發布錯誤"""
    pass


class APIError(BaseEditorialException):
    """API 錯誤"""
    pass


class ValidationError(BaseEditorialException):
    """資料驗證錯誤"""
    pass


class CrawlingError(BaseEditorialException):
    """爬取錯誤"""
    pass


class AccuracyError(BaseEditorialException):
    """準確性驗證錯誤"""
    pass