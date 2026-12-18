"""Domain errors. Services raise these; app/api/errors.py is the ONLY place that maps them to HTTP."""


class AppError(Exception):
    code = "app_error"

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class UnsupportedFileType(AppError):
    code = "unsupported_file_type"


class FileTooLarge(AppError):
    code = "file_too_large"


class FileContentMismatch(AppError):
    code = "file_content_mismatch"


class EmptyDocument(AppError):
    code = "empty_document"


class LLMUnavailable(AppError):
    code = "llm_unavailable"
